"""Loader cho dataset e-commerce consumer behavior từ Kaggle.

Dataset: https://www.kaggle.com/datasets/salahuddinahmedshuvo/ecommerce-consumer-behavior-analysis-data

28 cột: Customer_ID, Age, Gender, Income_Level, Marital_Status, Education_Level,
Occupation, Location, Purchase_Category, Purchase_Amount, Frequency_of_Purchase,
Purchase_Channel, Brand_Loyalty, Product_Rating, Time_Spent_on_Product_Research(hours),
Social_Media_Influence, Discount_Sensitivity, Return_Rate, Customer_Satisfaction,
Engagement_with_Ads, Device_Used_for_Shopping, Payment_Method, Time_of_Purchase,
Discount_Used, Customer_Loyalty_Program_Member, Purchase_Intent, Shipping_Preference,
Time_to_Decision
"""

import csv
import logging
import re
from collections import Counter
from datetime import datetime

logger = logging.getLogger(__name__)

# Các giá trị categorical chuẩn hóa
PURCHASE_CATEGORIES = [
    "Animal Feed", "Arts & Crafts", "Baby Products", "Beauty & Personal Care",
    "Books", "Clothing", "Electronics", "Food & Beverages",
    "Furniture", "Gardening & Outdoors", "Groceries", "Health Care",
    "Health Supplements", "Home Appliances", "Hotels",
    "Jewelry & Accessories", "Luxury Goods", "Mobile Accessories",
    "Office Supplies", "Software & Apps",
    "Sports & Outdoors", "Toys & Games", "Travel & Leisure",
]  # 23 categories

INCOME_LEVELS = ["Middle", "High"]
PURCHASE_CHANNELS = ["In-Store", "Mixed", "Online"]
SOCIAL_MEDIA_LEVELS = ["None", "Low", "Medium", "High"]
DISCOUNT_SENSITIVITY_LEVELS = ["Not Sensitive", "Somewhat Sensitive", "Very Sensitive"]
ENGAGEMENT_LEVELS = ["None", "Low", "Medium", "High"]
PURCHASE_INTENTS = ["Impulsive", "Need-based", "Planned", "Wants-based"]
GENDERS = ["Female", "Male"]  # chỉ dùng 2 nhóm chính cho model


class EcommerceDataLoader:
    """Đọc và chuyển đổi dataset Kaggle consumer behavior."""

    def __init__(self, csv_path: str, encoding: str = "utf-8") -> None:
        self.csv_path = csv_path
        self.encoding = encoding
        self._rows: list[dict] = []
        self._load()

    def _load(self) -> None:
        with open(self.csv_path, encoding=self.encoding) as f:
            reader = csv.DictReader(f)
            for row in reader:
                if not row.get("Customer_ID"):
                    continue
                try:
                    row["_age"] = int(row.get("Age", "0"))
                    amt = re.sub(r"[^\d.]", "", row.get("Purchase_Amount", "0"))
                    row["_amount"] = float(amt) if amt else 0.0
                    row["_frequency"] = int(row.get("Frequency_of_Purchase", "0"))
                    row["_brand_loyalty"] = float(row.get("Brand_Loyalty", "0"))
                    row["_product_rating"] = float(row.get("Product_Rating", "0"))
                    row["_research_hours"] = float(row.get("Time_Spent_on_Product_Research(hours)", "0"))
                    row["_return_rate"] = float(row.get("Return_Rate", "0"))
                    row["_satisfaction"] = float(row.get("Customer_Satisfaction", "0"))
                    row["_time_to_decision"] = float(row.get("Time_to_Decision", "0"))
                    row["_date"] = self._parse_date(row.get("Time_of_Purchase", ""))
                except (ValueError, TypeError):
                    continue
                self._rows.append(row)
        logger.info("Loaded %d valid rows from %s", len(self._rows), self.csv_path)

    @staticmethod
    def _parse_date(date_str: str) -> datetime:
        for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y %H:%M"):
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue
        return datetime(2024, 1, 1)

    @property
    def row_count(self) -> int:
        return len(self._rows)

    def to_behavior_events(self, max_events: int | None = None) -> list[dict]:
        """Chuyển đổi thành danh sách behavior events cho training & app."""
        events: list[dict] = []
        for row in self._rows:
            if max_events and len(events) >= max_events:
                break
            gender = row.get("Gender", "")
            if gender not in GENDERS:
                gender = "Other"
            events.append({
                "customer_id": row["Customer_ID"],
                "age": row["_age"],
                "gender": gender,
                "income_level": row.get("Income_Level", ""),
                "purchase_category": row.get("Purchase_Category", ""),
                "purchase_amount": row["_amount"],
                "frequency": row["_frequency"],
                "purchase_channel": row.get("Purchase_Channel", ""),
                "brand_loyalty": row["_brand_loyalty"],
                "product_rating": row["_product_rating"],
                "research_hours": row["_research_hours"],
                "social_media_influence": row.get("Social_Media_Influence", ""),
                "discount_sensitivity": row.get("Discount_Sensitivity", ""),
                "return_rate": row["_return_rate"],
                "satisfaction": row["_satisfaction"],
                "engagement_with_ads": row.get("Engagement_with_Ads", ""),
                "discount_used": row.get("Discount_Used", "").strip().lower() == "true",
                "loyalty_member": row.get("Customer_Loyalty_Program_Member", "").strip().lower() == "true",
                "purchase_intent": row.get("Purchase_Intent", ""),
                "time_to_decision": row["_time_to_decision"],
                "timestamp": row["_date"].isoformat(),
                "device": row.get("Device_Used_for_Shopping", ""),
                "payment_method": row.get("Payment_Method", ""),
                "shipping_preference": row.get("Shipping_Preference", ""),
            })
        return events

    def to_kb_products(self, top_n: int = 200) -> list[dict]:
        """Trích xuất sản phẩm theo category cho Knowledge Base."""
        cat_stats: dict[str, dict] = {}
        for row in self._rows:
            cat = row.get("Purchase_Category", "")
            if cat not in cat_stats:
                cat_stats[cat] = {"total_amount": 0.0, "count": 0, "avg_rating": 0.0}
            cat_stats[cat]["total_amount"] += row["_amount"]
            cat_stats[cat]["count"] += 1
            cat_stats[cat]["avg_rating"] += row["_product_rating"]

        products = []
        for cat, stats in cat_stats.items():
            avg_price = stats["total_amount"] / stats["count"] if stats["count"] else 0
            avg_rating = stats["avg_rating"] / stats["count"] if stats["count"] else 0
            products.append({
                "id": cat.replace(" ", "_").replace("&", "and"),
                "name": cat,
                "category": cat,
                "price": round(avg_price, 2),
                "description": f"Danh mục {cat} - {stats['count']} lượt mua, đánh giá TB: {avg_rating:.1f}/5",
                "features": [f"{stats['count']} purchases", f"Avg rating: {avg_rating:.1f}"],
            })
        return products[:top_n]

    def get_stats(self) -> dict:
        """Thống kê tổng quan dataset."""
        customers = {row["Customer_ID"] for row in self._rows}
        categories = Counter(row.get("Purchase_Category", "") for row in self._rows)
        channels = Counter(row.get("Purchase_Channel", "") for row in self._rows)
        return {
            "total_rows": len(self._rows),
            "unique_customers": len(customers),
            "category_distribution": dict(categories.most_common()),
            "channel_distribution": dict(channels.most_common()),
        }
