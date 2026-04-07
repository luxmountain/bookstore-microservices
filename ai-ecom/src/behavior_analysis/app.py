"""Web application - FastAPI + Gradio cho hệ thống tư vấn e-commerce."""

from __future__ import annotations

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import gradio as gr
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from behavior_analysis.data_loader import EcommerceDataLoader
from behavior_analysis.knowledge_base import KnowledgeBase
from behavior_analysis.model_behavior import BehaviorModel, BehaviorTrainer
from behavior_analysis.rag_engine import RAGEngine

# --- Khởi tạo hệ thống ---

app = FastAPI(title="Customer Behavior Advisor", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Load dataset từ Kaggle CSV
_csv_path = os.environ.get("ECOMMERCE_CSV", "")
if not _csv_path:
    _default_csv = os.path.join(os.path.dirname(__file__), "data", "data.csv")
    if os.path.exists(_default_csv):
        _csv_path = _default_csv

if not _csv_path or not os.path.exists(_csv_path):
    raise FileNotFoundError(
        "Không tìm thấy data.csv! Tải từ: https://www.kaggle.com/datasets/salahuddinahmedshuvo/ecommerce-consumer-behavior-analysis-data "
        "và đặt vào src/behavior_analysis/data/data.csv hoặc set ECOMMERCE_CSV=/path/to/data.csv"
    )

_loader = EcommerceDataLoader(_csv_path)
EVENTS = _loader.to_behavior_events(max_events=20000)
kb = KnowledgeBase()
kb.products = _loader.to_kb_products(top_n=200)

# Model (load nếu có, không thì dùng untrained)
model = BehaviorModel()
MODEL_PATH = os.path.join(os.path.dirname(__file__), "model_weights.pth")
if os.path.exists(MODEL_PATH):
    trainer = BehaviorTrainer(model)
    trainer.load_model(MODEL_PATH)

# RAG Engine — hỗ trợ DeepSeek / OpenAI
api_key = os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("OPENAI_API_KEY")
base_url = None
llm_model = "gpt-3.5-turbo"
temperature = 0.7
max_tokens = 500

if os.environ.get("DEEPSEEK_API_KEY"):
    base_url = "https://api.deepseek.com"
    llm_model = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
    temperature = float(os.environ.get("DEEPSEEK_TEMPERATURE", "0.8"))
    max_tokens = int(os.environ.get("DEEPSEEK_MAX_TOKENS", "8192"))

rag = RAGEngine(
    knowledge_base=kb, model=model, api_key=api_key,
    base_url=base_url, llm_model=llm_model,
    temperature=temperature, max_tokens=max_tokens,
)

# Danh sách customer IDs từ dataset
CUSTOMER_IDS = sorted({e["customer_id"] for e in EVENTS})[:20]


# --- FastAPI endpoints ---

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/customers")
def list_customers():
    return {"customers": CUSTOMER_IDS}


@app.get("/api/customer/{customer_id}/profile")
def customer_profile(customer_id: str):
    profile = kb.get_customer_profile(customer_id, EVENTS)
    return profile


@app.post("/api/chat")
def chat_endpoint(payload: dict):
    customer_id = payload.get("customer_id", "C0001")
    query = payload.get("query", "")
    response = rag.chat(customer_id, query, EVENTS)
    return {"response": response}


@app.get("/api/products")
def list_products(category: str | None = None):
    if category:
        return {"products": kb.get_products_by_category(category)}
    return {"products": kb.products}


@app.get("/api/search")
def search_kb(q: str, top_k: int = 5):
    return {"results": kb.search(q, top_k)}


# --- Gradio UI ---

def chat_fn(customer_id: str, message: str, history: list) -> tuple[list, str]:
    """Xử lý tin nhắn chat."""
    if not message.strip():
        return history, ""
    response = rag.chat(customer_id, message, EVENTS)
    history = history + [[message, response]]
    return history, ""


def get_profile_fn(customer_id: str) -> str:
    """Lấy thông tin hồ sơ khách hàng."""
    profile = kb.get_customer_profile(customer_id, EVENTS)
    lines = [
        f"👤 Khách hàng: {profile['customer_id']}",
        f"🎂 Tuổi: {profile.get('age', 'N/A')} | Giới tính: {profile.get('gender', 'N/A')}",
        f"💼 Thu nhập: {profile.get('income_level', 'N/A')}",
        f"❤️ Danh mục yêu thích: {', '.join(profile['favorite_categories'])}",
        f"💰 Tổng chi tiêu: ${profile['total_spent']:,.0f}",
        f"⭐ Hài lòng TB: {profile.get('avg_satisfaction', 0)}/10",
        f"🏷️ Trung thành: {profile.get('avg_brand_loyalty', 0)}/5",
    ]
    if profile.get("discount_sensitive"):
        lines.append("💸 Nhạy cảm với giảm giá")
    if profile.get("loyalty_member"):
        lines.append("🏆 Thành viên loyalty")
    return "\n".join(lines)


with gr.Blocks(title="Customer Behavior Advisor", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# 🛍️ Hệ thống Tư vấn Khách hàng E-commerce")
    gr.Markdown("Phân tích hành vi khách hàng bằng AI để tư vấn sản phẩm cá nhân hóa")

    with gr.Row():
        with gr.Column(scale=1):
            customer_dd = gr.Dropdown(choices=CUSTOMER_IDS, value=CUSTOMER_IDS[0], label="Chọn khách hàng")
            profile_btn = gr.Button("📋 Xem hồ sơ")
            profile_output = gr.Textbox(label="Hồ sơ khách hàng", lines=6, interactive=False)
            profile_btn.click(get_profile_fn, inputs=customer_dd, outputs=profile_output)

        with gr.Column(scale=2):
            chatbot = gr.Chatbot(label="Chat Tư vấn", height=400)
            msg_input = gr.Textbox(label="Nhập câu hỏi", placeholder="VD: Tôi muốn mua điện thoại...")
            send_btn = gr.Button("Gửi", variant="primary")

            send_btn.click(chat_fn, inputs=[customer_dd, msg_input, chatbot], outputs=[chatbot, msg_input])
            msg_input.submit(chat_fn, inputs=[customer_dd, msg_input, chatbot], outputs=[chatbot, msg_input])

    gr.Markdown("---")
    gr.Markdown("💡 *Hệ thống sử dụng RAG (Retrieval-Augmented Generation) kết hợp Knowledge Base và mô hình Deep Learning*")

# Mount Gradio vào FastAPI
app = gr.mount_gradio_app(app, demo, path="/")


def main():
    """Entry point để chạy ứng dụng."""
    import uvicorn
    port = int(os.environ.get("PORT", 7860))
    uvicorn.run(app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
