"""Knowledge Base - Cơ sở tri thức cho tư vấn e-commerce."""

import json
import logging
import os
from collections import defaultdict

logger = logging.getLogger(__name__)

DEFAULT_PRODUCTS = [
    {"id": "P0001", "name": "iPhone 15 Pro Max", "category": "electronics", "price": 34990000, "description": "Điện thoại Apple cao cấp, chip A17 Pro, camera 48MP", "features": ["5G", "USB-C", "Titanium"]},
    {"id": "P0002", "name": "Samsung Galaxy S24 Ultra", "category": "electronics", "price": 31990000, "description": "Điện thoại Samsung flagship, S Pen, AI features", "features": ["Galaxy AI", "S Pen", "200MP camera"]},
    {"id": "P0003", "name": "MacBook Air M3", "category": "electronics", "price": 27990000, "description": "Laptop Apple siêu mỏng nhẹ, chip M3", "features": ["M3 chip", "18h pin", "Fanless"]},
    {"id": "P0004", "name": "AirPods Pro 2", "category": "electronics", "price": 5990000, "description": "Tai nghe không dây Apple, chống ồn chủ động", "features": ["ANC", "Spatial Audio", "USB-C"]},
    {"id": "P0005", "name": "Áo thun Polo nam", "category": "clothing", "price": 350000, "description": "Áo polo cotton cao cấp, thoáng mát", "features": ["Cotton 100%", "Nhiều màu"]},
    {"id": "P0006", "name": "Quần jeans slim fit", "category": "clothing", "price": 590000, "description": "Quần jeans co giãn, form slim fit", "features": ["Stretch", "Slim fit"]},
    {"id": "P0007", "name": "Giày Nike Air Max", "category": "sports", "price": 3200000, "description": "Giày thể thao Nike, đệm Air Max", "features": ["Air Max", "Breathable"]},
    {"id": "P0008", "name": "Sách Clean Code", "category": "books", "price": 280000, "description": "Sách lập trình kinh điển của Robert C. Martin", "features": ["Programming", "Best practices"]},
    {"id": "P0009", "name": "Nồi chiên không dầu", "category": "home", "price": 1890000, "description": "Nồi chiên không dầu 5.5L, điều khiển cảm ứng", "features": ["5.5L", "Digital", "8 chế độ"]},
    {"id": "P0010", "name": "Kem chống nắng SPF50", "category": "beauty", "price": 320000, "description": "Kem chống nắng phổ rộng, không nhờn", "features": ["SPF50+", "PA++++", "Lightweight"]},
    {"id": "P0011", "name": "Bộ LEGO City", "category": "toys", "price": 890000, "description": "Bộ xếp hình LEGO City 500+ mảnh", "features": ["500+ pieces", "Ages 6+"]},
    {"id": "P0012", "name": "Thực phẩm hữu cơ combo", "category": "food", "price": 450000, "description": "Combo rau củ hữu cơ tươi ngon", "features": ["Organic", "Fresh"]},
    {"id": "P0013", "name": "Bộ dụng cụ làm vườn", "category": "garden", "price": 650000, "description": "Bộ 10 dụng cụ làm vườn chuyên nghiệp", "features": ["10 pieces", "Stainless steel"]},
    {"id": "P0014", "name": "Phụ kiện ô tô đa năng", "category": "automotive", "price": 890000, "description": "Bộ phụ kiện nội thất ô tô cao cấp", "features": ["Universal fit", "Premium"]},
    {"id": "P0015", "name": "Đồng hồ thông minh", "category": "electronics", "price": 4500000, "description": "Smartwatch theo dõi sức khỏe, GPS", "features": ["GPS", "Heart rate", "SpO2"]},
    {"id": "P0016", "name": "Váy đầm nữ", "category": "clothing", "price": 480000, "description": "Váy đầm công sở thanh lịch", "features": ["Polyester", "Elegant"]},
    {"id": "P0017", "name": "Bóng rổ Spalding", "category": "sports", "price": 750000, "description": "Bóng rổ da PU chính hãng Spalding", "features": ["Official size", "PU leather"]},
    {"id": "P0018", "name": "Sách Thinking Fast and Slow", "category": "books", "price": 195000, "description": "Sách tâm lý học của Daniel Kahneman", "features": ["Psychology", "Bestseller"]},
    {"id": "P0019", "name": "Robot hút bụi", "category": "home", "price": 7990000, "description": "Robot hút bụi lau nhà thông minh", "features": ["Auto mapping", "App control"]},
    {"id": "P0020", "name": "Serum Vitamin C", "category": "beauty", "price": 450000, "description": "Serum dưỡng sáng da Vitamin C 20%", "features": ["Vitamin C 20%", "Brightening"]},
]

DEFAULT_POLICIES = [
    {"id": "POL01", "title": "Chính sách đổi trả", "content": "Đổi trả miễn phí trong 30 ngày kể từ ngày nhận hàng. Sản phẩm phải còn nguyên tem, nhãn mác và chưa qua sử dụng."},
    {"id": "POL02", "title": "Chính sách vận chuyển", "content": "Miễn phí vận chuyển cho đơn hàng từ 500.000đ. Giao hàng trong 2-5 ngày làm việc. Giao hàng nhanh trong 24h với phụ phí 30.000đ."},
    {"id": "POL03", "title": "Chính sách bảo hành", "content": "Bảo hành chính hãng 12 tháng cho sản phẩm điện tử. Bảo hành 6 tháng cho phụ kiện. Không bảo hành với hư hỏng do người dùng."},
    {"id": "POL04", "title": "Chính sách thanh toán", "content": "Hỗ trợ thanh toán COD, chuyển khoản, thẻ tín dụng/ghi nợ, ví điện tử (MoMo, ZaloPay, VNPay). Trả góp 0% qua thẻ tín dụng."},
    {"id": "POL05", "title": "Chương trình khách hàng thân thiết", "content": "Tích điểm 1% giá trị đơn hàng. 1000 điểm = 10.000đ giảm giá. Thành viên VIP được giảm thêm 5% và ưu tiên giao hàng."},
]

DEFAULT_FAQS = [
    {"id": "FAQ01", "question": "Làm sao để theo dõi đơn hàng?", "answer": "Vào Tài khoản > Đơn hàng của tôi để xem trạng thái. Bạn cũng nhận thông báo qua email và SMS."},
    {"id": "FAQ02", "question": "Tôi có thể hủy đơn hàng không?", "answer": "Có thể hủy đơn hàng trước khi đơn được giao cho đơn vị vận chuyển. Vào Đơn hàng > Hủy đơn."},
    {"id": "FAQ03", "question": "Phương thức thanh toán nào được hỗ trợ?", "answer": "COD, chuyển khoản ngân hàng, thẻ Visa/Mastercard, MoMo, ZaloPay, VNPay. Trả góp 0% qua thẻ tín dụng."},
    {"id": "FAQ04", "question": "Thời gian giao hàng bao lâu?", "answer": "Nội thành: 1-2 ngày. Ngoại thành: 3-5 ngày. Giao nhanh 24h với phụ phí 30.000đ."},
    {"id": "FAQ05", "question": "Sản phẩm có bảo hành không?", "answer": "Điện tử bảo hành 12 tháng chính hãng. Phụ kiện bảo hành 6 tháng. Xem chi tiết tại trang sản phẩm."},
    {"id": "FAQ06", "question": "Làm sao để đổi trả hàng?", "answer": "Liên hệ hotline hoặc vào Đơn hàng > Yêu cầu đổi trả trong 30 ngày. Sản phẩm phải còn nguyên trạng."},
    {"id": "FAQ07", "question": "Có chương trình giảm giá không?", "answer": "Flash sale hàng ngày lúc 12h và 20h. Giảm giá đặc biệt vào các dịp lễ. Theo dõi trang chủ để cập nhật."},
    {"id": "FAQ08", "question": "Tôi quên mật khẩu, phải làm sao?", "answer": "Nhấn 'Quên mật khẩu' tại trang đăng nhập, nhập email đã đăng ký để nhận link đặt lại mật khẩu."},
    {"id": "FAQ09", "question": "Có hỗ trợ mua sỉ không?", "answer": "Có. Liên hệ bộ phận kinh doanh qua email hoặc hotline để được báo giá sỉ và chính sách đại lý."},
    {"id": "FAQ10", "question": "Sản phẩm có phải hàng chính hãng không?", "answer": "100% sản phẩm chính hãng, có tem chống hàng giả. Cam kết hoàn tiền 200% nếu phát hiện hàng giả."},
]


class KnowledgeBase:
    """Cơ sở tri thức cho hệ thống tư vấn e-commerce."""

    def __init__(self, data_dir: str | None = None) -> None:
        self.products: list[dict] = []
        self.policies: list[dict] = []
        self.faqs: list[dict] = []

        if data_dir and os.path.isdir(data_dir):
            self.load_from_dir(data_dir)
        else:
            self.products = list(DEFAULT_PRODUCTS)
            self.policies = list(DEFAULT_POLICIES)
            self.faqs = list(DEFAULT_FAQS)

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """Tìm kiếm trong KB bằng keyword matching."""
        query_words = set(query.lower().split())
        if not query_words:
            return []

        scored: list[dict] = []

        for p in self.products:
            text = f"{p['name']} {p['category']} {p['description']} {' '.join(p.get('features', []))}".lower()
            score = sum(1 for w in query_words if w in text) / max(len(text.split()), 1)
            if score > 0:
                scored.append({"type": "product", "content": p, "score": score})

        for pol in self.policies:
            text = f"{pol['title']} {pol['content']}".lower()
            score = sum(1 for w in query_words if w in text) / max(len(text.split()), 1)
            if score > 0:
                scored.append({"type": "policy", "content": pol, "score": score})

        for faq in self.faqs:
            text = f"{faq['question']} {faq['answer']}".lower()
            score = sum(1 for w in query_words if w in text) / max(len(text.split()), 1)
            if score > 0:
                scored.append({"type": "faq", "content": faq, "score": score})

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]

    def get_products_by_category(self, category: str) -> list[dict]:
        return [p for p in self.products if p["category"] == category]

    def get_product(self, product_id: str) -> dict | None:
        for p in self.products:
            if p["id"] == product_id:
                return p
        return None

    def get_customer_profile(self, customer_id: str, events: list[dict]) -> dict:
        """Xây dựng hồ sơ khách hàng từ dữ liệu hành vi."""
        customer_events = [e for e in events if e.get("customer_id") == customer_id]
        if not customer_events:
            return {
                "customer_id": customer_id,
                "total_events": 0,
                "favorite_categories": [],
                "total_spent": 0.0,
                "avg_satisfaction": 0.0,
                "avg_brand_loyalty": 0.0,
                "purchase_intent": "",
                "discount_sensitive": False,
                "loyalty_member": False,
            }

        category_counts: dict[str, int] = defaultdict(int)
        total_spent = 0.0
        total_satisfaction = 0.0
        total_loyalty = 0.0

        for e in customer_events:
            category_counts[e.get("purchase_category", "unknown")] += 1
            total_spent += e.get("purchase_amount", 0.0)
            total_satisfaction += e.get("satisfaction", 0.0)
            total_loyalty += e.get("brand_loyalty", 0.0)

        n = len(customer_events)
        last = customer_events[-1]
        favorite_categories = sorted(category_counts, key=category_counts.get, reverse=True)[:3]  # type: ignore[arg-type]

        return {
            "customer_id": customer_id,
            "total_events": n,
            "age": last.get("age", 0),
            "gender": last.get("gender", ""),
            "income_level": last.get("income_level", ""),
            "favorite_categories": favorite_categories,
            "total_spent": total_spent,
            "avg_satisfaction": round(total_satisfaction / n, 1),
            "avg_brand_loyalty": round(total_loyalty / n, 1),
            "purchase_intent": last.get("purchase_intent", ""),
            "discount_sensitive": last.get("discount_sensitivity", "") == "Very Sensitive",
            "loyalty_member": last.get("loyalty_member", False),
            "purchase_channel": last.get("purchase_channel", ""),
        }

    def load_from_csv(self, csv_path: str, top_n: int = 200) -> None:
        """Load sản phẩm từ Kaggle e-commerce CSV."""
        from behavior_analysis.data_loader import EcommerceDataLoader
        loader = EcommerceDataLoader(csv_path)
        self.products = loader.to_kb_products(top_n=top_n)
        logger.info("Loaded %d products from %s", len(self.products), csv_path)

    def load_from_dir(self, data_dir: str) -> None:
        for name in ("products", "policies", "faqs"):
            path = os.path.join(data_dir, f"{name}.json")
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    setattr(self, name, json.load(f))

    def save_to_dir(self, data_dir: str) -> None:
        os.makedirs(data_dir, exist_ok=True)
        for name in ("products", "policies", "faqs"):
            path = os.path.join(data_dir, f"{name}.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(getattr(self, name), f, ensure_ascii=False, indent=2)
