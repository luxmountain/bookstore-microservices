"""RAG Engine - Retrieval-Augmented Generation cho chat tư vấn."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from behavior_analysis.knowledge_base import KnowledgeBase
    from behavior_analysis.model_behavior import BehaviorModel

logger = logging.getLogger(__name__)

INTENT_LABELS_VI = {
    "Impulsive": "mua sắm bốc đồng",
    "Need-based": "mua theo nhu cầu",
    "Planned": "mua có kế hoạch",
    "Wants-based": "mua theo mong muốn",
}

SYSTEM_PROMPT = """Bạn là trợ lý tư vấn mua sắm thông minh của cửa hàng e-commerce.
Hãy tư vấn bằng tiếng Việt, thân thiện và chuyên nghiệp.
Dựa trên thông tin ngữ cảnh được cung cấp để đưa ra gợi ý cá nhân hóa.
Nếu không có đủ thông tin, hãy hỏi thêm khách hàng.

NGỮ CẢNH:
{context}
"""


class RAGEngine:
    """RAG engine kết hợp Knowledge Base + Model để tư vấn."""

    def __init__(
        self,
        knowledge_base: KnowledgeBase,
        model: BehaviorModel | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        llm_model: str = "gpt-3.5-turbo",
        temperature: float = 0.7,
        max_tokens: int = 500,
    ) -> None:
        self.kb = knowledge_base
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        self.llm_model = llm_model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def build_context(
        self, customer_id: str, query: str, events: list[dict] | None = None,
    ) -> str:
        """Xây dựng ngữ cảnh từ KB, profile khách hàng và model predictions."""
        parts: list[str] = []

        if events:
            profile = self.kb.get_customer_profile(customer_id, events)
            parts.append(f"[Hồ sơ khách hàng {customer_id}]")
            if profile.get("age"):
                parts.append(f"- Tuổi: {profile['age']}, Giới tính: {profile.get('gender', 'N/A')}")
            parts.append(f"- Thu nhập: {profile.get('income_level', 'N/A')}")
            parts.append(f"- Danh mục yêu thích: {', '.join(profile['favorite_categories'])}")
            parts.append(f"- Tổng chi tiêu: ${profile['total_spent']:,.0f}")
            parts.append(f"- Hài lòng TB: {profile.get('avg_satisfaction', 0)}/10")
            parts.append(f"- Trung thành thương hiệu: {profile.get('avg_brand_loyalty', 0)}/5")
            if profile.get("discount_sensitive"):
                parts.append("- ⚡ Nhạy cảm với giảm giá")
            if profile.get("loyalty_member"):
                parts.append("- 🏆 Thành viên chương trình khách hàng thân thiết")

            # Model prediction
            if self.model is not None:
                try:
                    import torch
                    from behavior_analysis.data_loader import (
                        DISCOUNT_SENSITIVITY_LEVELS,
                        ENGAGEMENT_LEVELS,
                        INCOME_LEVELS,
                        PURCHASE_CATEGORIES,
                        PURCHASE_CHANNELS,
                        PURCHASE_INTENTS,
                        SOCIAL_MEDIA_LEVELS,
                    )
                    from behavior_analysis.dataset import _one_hot

                    customer_events = [e for e in events if e.get("customer_id") == customer_id]
                    if customer_events:
                        e = customer_events[-1]
                        features = (
                            [e.get("age", 30) / 50.0]
                            + _one_hot(e.get("income_level", ""), INCOME_LEVELS)
                            + _one_hot(e.get("purchase_category", ""), PURCHASE_CATEGORIES)
                            + [e.get("purchase_amount", 0) / 500.0]
                            + [e.get("frequency", 0) / 12.0]
                            + _one_hot(e.get("purchase_channel", ""), PURCHASE_CHANNELS)
                            + [e.get("brand_loyalty", 0) / 5.0]
                            + [e.get("product_rating", 0) / 5.0]
                            + [e.get("research_hours", 0) / 2.0]
                            + _one_hot(e.get("social_media_influence", ""), SOCIAL_MEDIA_LEVELS)
                            + _one_hot(e.get("discount_sensitivity", ""), DISCOUNT_SENSITIVITY_LEVELS)
                            + [e.get("return_rate", 0) / 2.0]
                            + [e.get("satisfaction", 0) / 10.0]
                            + _one_hot(e.get("engagement_with_ads", ""), ENGAGEMENT_LEVELS)
                            + [1.0 if e.get("discount_used") else 0.0]
                            + [1.0 if e.get("loyalty_member") else 0.0]
                            + [e.get("time_to_decision", 0) / 14.0]
                        )
                        X = torch.FloatTensor([features])
                        pred = self.model(X).argmax(1).item()
                        predicted_intent = PURCHASE_INTENTS[pred]
                        parts.append(f"- Dự đoán xu hướng mua: {INTENT_LABELS_VI.get(predicted_intent, predicted_intent)}")
                except Exception as exc:
                    logger.warning("Model prediction failed: %s", exc)

        # KB search results
        results = self.kb.search(query, top_k=5)
        if results:
            parts.append("\n[Thông tin liên quan]")
            for r in results:
                if r["type"] == "product":
                    p = r["content"]
                    parts.append(f"- Sản phẩm: {p['name']} - ${p['price']:,.0f} ({p['category']}): {p['description']}")
                elif r["type"] == "policy":
                    parts.append(f"- Chính sách: {r['content']['title']}: {r['content']['content']}")
                elif r["type"] == "faq":
                    parts.append(f"- FAQ: {r['content']['question']} → {r['content']['answer']}")

        return "\n".join(parts)

    def build_prompt(self, context: str, query: str) -> str:
        """Tạo prompt cho LLM."""
        system = SYSTEM_PROMPT.format(context=context)
        return f"{system}\n\nKhách hàng hỏi: {query}\n\nTrả lời:"

    def chat(
        self, customer_id: str, query: str, events: list[dict] | None = None,
    ) -> str:
        """Pipeline RAG hoàn chỉnh: context → prompt → response."""
        context = self.build_context(customer_id, query, events)
        prompt = self.build_prompt(context, query)

        if self.api_key:
            try:
                return self._call_openai(prompt, query)
            except Exception as e:
                logger.warning("OpenAI call failed, using fallback: %s", e)

        return self._fallback_response(customer_id, query, events)

    def _call_openai(self, prompt: str, query: str) -> str:
        """Gọi LLM API (OpenAI-compatible: OpenAI, DeepSeek, etc.)."""
        try:
            from openai import OpenAI
        except ImportError:
            raise RuntimeError("openai package not installed. Run: pip install openai")

        client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        response = client.chat.completions.create(
            model=self.llm_model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": query},
            ],
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        return response.choices[0].message.content or ""

    def _fallback_response(
        self, customer_id: str, query: str, events: list[dict] | None = None,
    ) -> str:
        """Tạo response template khi không có LLM API."""
        results = self.kb.search(query, top_k=3)

        lines = ["Xin chào! Cảm ơn bạn đã liên hệ. Dưới đây là thông tin liên quan đến câu hỏi của bạn:\n"]

        if events:
            profile = self.kb.get_customer_profile(customer_id, events)
            if profile["favorite_categories"]:
                lines.append(f"Dựa trên lịch sử mua sắm, bạn quan tâm đến: {', '.join(profile['favorite_categories'])}.")
            if profile.get("discount_sensitive"):
                lines.append("💰 Chúng tôi có nhiều ưu đãi giảm giá phù hợp với bạn!")
            lines.append("")

        products_found = []
        for r in results:
            if r["type"] == "product":
                products_found.append(r["content"])
            elif r["type"] == "policy":
                lines.append(f"📋 {r['content']['title']}: {r['content']['content']}\n")
            elif r["type"] == "faq":
                lines.append(f"❓ {r['content']['question']}\n💡 {r['content']['answer']}\n")

        if products_found:
            lines.append("🛍️ Sản phẩm gợi ý cho bạn:")
            for p in products_found:
                lines.append(f"  • {p['name']} - ${p['price']:,.0f}")
                lines.append(f"    {p['description']}")

        if not results:
            lines.append("Hiện tại tôi chưa tìm thấy thông tin phù hợp. Bạn có thể mô tả chi tiết hơn không?")

        lines.append("\nBạn cần tư vấn thêm gì không? 😊")
        return "\n".join(lines)
