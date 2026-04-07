"""Download dataset từ Kaggle bằng kagglehub."""

import glob
import os
import shutil


def download_kaggle_data(target_dir: str | None = None) -> str:
    """Download e-commerce dataset và trả về path tới data.csv."""
    import kagglehub

    path = kagglehub.dataset_download("salahuddinahmedshuvo/ecommerce-consumer-behavior-analysis-data")
    print(f"Downloaded to: {path}")

    # Tìm file CSV trong thư mục download
    csv_files = glob.glob(os.path.join(path, "**", "*.csv"), recursive=True)
    if not csv_files:
        raise FileNotFoundError(f"No CSV found in {path}")

    src = csv_files[0]

    # Copy về target_dir nếu chỉ định
    if target_dir:
        os.makedirs(target_dir, exist_ok=True)
        dst = os.path.join(target_dir, "data.csv")
        shutil.copy2(src, dst)
        print(f"Copied to: {dst}")
        return dst

    return src


def main():
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    csv_path = download_kaggle_data(target_dir=data_dir)
    print(f"\nDone! CSV path: {csv_path}")
    print("Bây giờ chạy: train-model")


if __name__ == "__main__":
    main()
