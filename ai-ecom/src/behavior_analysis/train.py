"""Script huấn luyện mô hình BehaviorModel."""

import os
import sys

from behavior_analysis.dataset import prepare_training_data, save_dataset
from behavior_analysis.model_behavior import BehaviorModel, BehaviorTrainer


def main():
    print("=" * 50)
    print("  HUẤN LUYỆN MÔ HÌNH BEHAVIOR MODEL")
    print("=" * 50)

    # 1. Load dataset từ Kaggle CSV
    csv_path = os.environ.get("ECOMMERCE_CSV", "")
    if not csv_path:
        default_csv = os.path.join(os.path.dirname(__file__), "data", "data.csv")
        if os.path.exists(default_csv):
            csv_path = default_csv

    if not csv_path or not os.path.exists(csv_path):
        print("\n  ✗ Không tìm thấy data.csv!")
        print("  Tải từ: https://www.kaggle.com/datasets/salahuddinahmedshuvo/ecommerce-consumer-behavior-analysis-data")
        print("  Đặt vào: src/behavior_analysis/data/data.csv")
        print("  Hoặc: ECOMMERCE_CSV=/path/to/data.csv train-model")
        sys.exit(1)

    print(f"\n[1/4] Load dataset từ Kaggle CSV: {csv_path}")
    from behavior_analysis.data_loader import EcommerceDataLoader
    loader = EcommerceDataLoader(csv_path)
    stats = loader.get_stats()
    print(f"  → {stats['total_rows']} rows, {stats['unique_customers']} customers")
    print(f"  → Categories: {stats['category_distribution']}")
    events = loader.to_behavior_events()
    print(f"  → {len(events)} behavior events")

    data_path = os.path.join(os.path.dirname(__file__), "data", "events.json")
    os.makedirs(os.path.dirname(data_path), exist_ok=True)
    save_dataset(events, data_path)
    print(f"  → Saved: {data_path}")

    # 2. Chuẩn bị dữ liệu
    print("\n[2/4] Chuẩn bị training data...")
    X, y = prepare_training_data(events)
    print(f"  → X: {X.shape}, y: {y.shape}")

    if len(X) == 0:
        print("  ✗ Không đủ dữ liệu để train.")
        sys.exit(1)

    # 3. Huấn luyện
    print("\n[3/4] Huấn luyện mô hình...")
    model = BehaviorModel()
    trainer = BehaviorTrainer(model, lr=0.001)
    history = trainer.train(X, y, epochs=50, batch_size=64)

    print(f"  → Train Loss: {history['train_loss'][-1]:.4f}")
    print(f"  → Train Acc:  {history['train_acc'][-1]:.4f}")
    print(f"  → Val Loss:   {history['val_loss'][-1]:.4f}")
    print(f"  → Val Acc:    {history['val_acc'][-1]:.4f}")

    # 4. Lưu model
    model_path = os.path.join(os.path.dirname(__file__), "model_weights.pth")
    trainer.save_model(model_path)
    print(f"\n[4/4] Model saved → {model_path}")

    # Evaluate
    print("\n" + "=" * 50)
    metrics = trainer.evaluate(X, y)
    print(f"  Overall Accuracy: {metrics['accuracy']:.4f}")
    print("=" * 50)


if __name__ == "__main__":
    main()
