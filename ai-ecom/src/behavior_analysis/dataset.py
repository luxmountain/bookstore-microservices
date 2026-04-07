"""Chuẩn bị dữ liệu hành vi khách hàng cho huấn luyện mô hình."""

import json
from collections import defaultdict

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

# Model dự đoán Purchase_Intent (4 classes)
NUM_CLASSES = len(PURCHASE_INTENTS)

# Feature dimensions (calculated dynamically):
# age(1) + income_level(2) + purchase_category(23) + purchase_amount(1)
# + frequency(1) + purchase_channel(3) + brand_loyalty(1) + product_rating(1)
# + research_hours(1) + social_media(4) + discount_sensitivity(3)
# + return_rate(1) + satisfaction(1) + engagement(4) + discount_used(1)
# + loyalty_member(1) + time_to_decision(1) = 50
INPUT_DIM = (
    1  # age
    + len(INCOME_LEVELS)  # 2
    + len(PURCHASE_CATEGORIES)  # 24
    + 1  # purchase_amount
    + 1  # frequency
    + len(PURCHASE_CHANNELS)  # 3
    + 1  # brand_loyalty
    + 1  # product_rating
    + 1  # research_hours
    + len(SOCIAL_MEDIA_LEVELS)  # 4
    + len(DISCOUNT_SENSITIVITY_LEVELS)  # 3
    + 1  # return_rate
    + 1  # satisfaction
    + len(ENGAGEMENT_LEVELS)  # 4
    + 1  # discount_used
    + 1  # loyalty_member
    + 1  # time_to_decision
)  # = 51


def _one_hot(value: str, categories: list[str]) -> list[float]:
    vec = [0.0] * len(categories)
    if value in categories:
        vec[categories.index(value)] = 1.0
    return vec


def prepare_training_data(
    events: list[dict],
) -> tuple[torch.FloatTensor, torch.LongTensor]:
    """Chuyển đổi events thành tensors cho huấn luyện.

    Label: Purchase_Intent index (classification).
    """
    # Tính min/max cho normalization
    amounts = [e["purchase_amount"] for e in events]
    freqs = [e["frequency"] for e in events]
    ages = [e["age"] for e in events]
    decisions = [e["time_to_decision"] for e in events]

    def _range(vals: list[float]) -> tuple[float, float, float]:
        lo, hi = min(vals), max(vals)
        return lo, hi, (hi - lo) if hi != lo else 1.0

    a_min, _, a_rng = _range(ages)
    amt_min, _, amt_rng = _range(amounts)
    f_min, _, f_rng = _range(freqs)
    d_min, _, d_rng = _range(decisions)

    X_list: list[list[float]] = []
    y_list: list[int] = []

    for e in events:
        intent = e.get("purchase_intent", "")
        if intent not in PURCHASE_INTENTS:
            continue

        features = (
            [(e["age"] - a_min) / a_rng]
            + _one_hot(e.get("income_level", ""), INCOME_LEVELS)
            + _one_hot(e.get("purchase_category", ""), PURCHASE_CATEGORIES)
            + [(e["purchase_amount"] - amt_min) / amt_rng]
            + [(e["frequency"] - f_min) / f_rng]
            + _one_hot(e.get("purchase_channel", ""), PURCHASE_CHANNELS)
            + [e["brand_loyalty"] / 5.0]
            + [e["product_rating"] / 5.0]
            + [e["research_hours"] / 2.0]
            + _one_hot(e.get("social_media_influence", ""), SOCIAL_MEDIA_LEVELS)
            + _one_hot(e.get("discount_sensitivity", ""), DISCOUNT_SENSITIVITY_LEVELS)
            + [e["return_rate"] / 2.0]
            + [e["satisfaction"] / 10.0]
            + _one_hot(e.get("engagement_with_ads", ""), ENGAGEMENT_LEVELS)
            + [1.0 if e.get("discount_used") else 0.0]
            + [1.0 if e.get("loyalty_member") else 0.0]
            + [(e["time_to_decision"] - d_min) / d_rng]
        )

        X_list.append(features)
        y_list.append(PURCHASE_INTENTS.index(intent))

    return torch.FloatTensor(X_list), torch.LongTensor(y_list)


def save_dataset(events: list[dict], path: str) -> None:
    """Lưu dataset ra file JSON."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(events, f, ensure_ascii=False, indent=2)


def load_dataset(path: str) -> list[dict]:
    """Đọc dataset từ file JSON."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)
