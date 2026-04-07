# Customer Behavior Advisor

Hệ thống phân tích hành vi khách hàng để tư vấn dịch vụ trên nền tảng thương mại điện tử (e-commerce). Sử dụng AI/Deep Learning để phân tích hành vi mua sắm và cung cấp tư vấn cá nhân hóa thông qua RAG (Retrieval-Augmented Generation).

## Dataset

Sử dụng dataset [E-commerce Consumer Behavior Analysis Data](https://www.kaggle.com/datasets/salahuddinahmedshuvo/ecommerce-consumer-behavior-analysis-data) từ Kaggle.

28 cột bao gồm: demographics (Age, Gender, Income_Level), purchase behavior (Purchase_Category, Purchase_Amount, Frequency_of_Purchase), engagement (Brand_Loyalty, Product_Rating, Customer_Satisfaction), và decision patterns (Purchase_Intent, Time_to_Decision, Discount_Sensitivity).

```bash
# Tải dataset và đặt vào:
# src/behavior_analysis/data/data.csv
# Hoặc dùng kagglehub:
pip install kagglehub
python -c "import kagglehub; print(kagglehub.dataset_download('salahuddinahmedshuvo/ecommerce-consumer-behavior-analysis-data'))"
```

## Kiến trúc tổng thể

```
┌─────────────────────────────────────────────────────────────────┐
│                        Web App (Gradio + FastAPI)                │
│                              ↕                                   │
│  ┌──────────────┐    ┌──────────────┐    ┌───────────────────┐  │
│  │ RAG Engine   │◄───│ Knowledge    │    │ Data Loader       │  │
│  │ (Chat Tư vấn)│    │ Base (KB)    │    │ (Kaggle CSV →     │  │
│  └──────┬───────┘    └──────────────┘    │  behavior events) │  │
│         │                                 └────────┬──────────┘  │
│         ▼                                          ▼             │
│  ┌──────────────┐                         ┌──────────────┐      │
│  │ OpenAI LLM   │                         │ Model        │      │
│  │ (optional)   │                         │ Behavior     │      │
│  └──────────────┘                         │ (Deep Learn) │      │
│                                           └──────────────┘      │
└─────────────────────────────────────────────────────────────────┘
```

## Modules

| Module | Mô tả |
|---|---|
| `data_loader` | Load & chuyển đổi dataset Kaggle CSV → behavior events |
| `dataset` | Chuẩn bị training data (feature engineering, tensors) |
| `model_behavior` | `BehaviorModel` — mạng neural dự đoán Purchase Intent (PyTorch) |
| `knowledge_base` | Cơ sở tri thức: sản phẩm, chính sách, FAQ, hồ sơ khách hàng |
| `rag_engine` | RAG pipeline: context building → prompt → LLM/fallback response |
| `app` | Web application (FastAPI + Gradio) |
| `train` | Script huấn luyện mô hình |
| `models` | Data classes: `BehaviorEvent`, `BehaviorRecord`, `ProcessedRecord`, `BatchResult`, `BatchReport` |
| `event_collector` | Thu thập sự kiện hành vi, ẩn danh hóa PII, retry queue |
| `event_store` | Lưu trữ sự kiện in-memory (OrderedDict) |
| `data_preprocessor` | Xác thực, loại bỏ trùng lặp, One-Hot Encoding, Min-Max Scaling |
| `pipeline` | `BehaviorPipeline` — orchestrator collector → store → preprocessor |

## Cài đặt

```bash
# Cài đặt project
pip install -e .

# Cài đặt dev dependencies (pytest, hypothesis)
pip install -e ".[dev]"

# Cài đặt OpenAI (tùy chọn, cho LLM-powered chat)
pip install -e ".[llm]"
```

Yêu cầu: Python >= 3.10

## Chạy ứng dụng

### 1. Huấn luyện mô hình

```bash
train-model
# hoặc
python -m behavior_analysis.train
```

Output: load dataset Kaggle, huấn luyện model dự đoán Purchase Intent, lưu weights vào `model_weights.pth`.

### 2. Khởi chạy web app

```bash
serve
# hoặc
python -m behavior_analysis.app
```

Mở trình duyệt tại `http://localhost:7860` để sử dụng giao diện chat tư vấn.

### 3. Sử dụng với LLM (tùy chọn)

```bash
# DeepSeek (khuyên dùng)
export DEEPSEEK_API_KEY="your-api-key"
export DEEPSEEK_MODEL="deepseek-chat"
serve

# Hoặc OpenAI
export OPENAI_API_KEY="your-api-key"
serve

# Hoặc tạo file .env với các biến trên
pip install -e ".[llm]"
serve
```

Nếu không có API key, hệ thống tự động dùng template-based response.

### 4. API endpoints

| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/customers` | Danh sách khách hàng |
| GET | `/api/customer/{id}/profile` | Hồ sơ khách hàng |
| POST | `/api/chat` | Chat tư vấn (`{customer_id, query}`) |
| GET | `/api/products?category=` | Danh sách sản phẩm |
| GET | `/api/search?q=` | Tìm kiếm Knowledge Base |

## Sử dụng bằng code

```python
from behavior_analysis import (
    BehaviorModel, BehaviorTrainer, KnowledgeBase, RAGEngine,
    prepare_training_data,
)
from behavior_analysis.data_loader import EcommerceDataLoader

# Load dữ liệu Kaggle & huấn luyện
loader = EcommerceDataLoader("src/behavior_analysis/data/data.csv")
events = loader.to_behavior_events()
X, y = prepare_training_data(events)
model = BehaviorModel()
trainer = BehaviorTrainer(model)
trainer.train(X, y, epochs=50)

# Tư vấn
kb = KnowledgeBase()
rag = RAGEngine(knowledge_base=kb, model=model)
response = rag.chat("37-611-6911", "Tôi muốn mua đồ thể thao", events)
print(response)
```

## Chạy Tests

```bash
pytest
```

Test suite sử dụng [Hypothesis](https://hypothesis.readthedocs.io/) cho property-based testing.

## Cấu trúc thư mục

```
src/
  behavior_analysis/
    data_loader.py         # Load Kaggle CSV dataset
    dataset.py             # Feature engineering & training data
    model_behavior.py      # Deep Learning model (PyTorch)
    knowledge_base.py      # Knowledge Base
    rag_engine.py          # RAG engine cho chat tư vấn
    app.py                 # Web app (FastAPI + Gradio)
    train.py               # Script huấn luyện
    models.py              # Data models
    event_collector.py     # Thu thập & ẩn danh hóa sự kiện
    event_store.py         # Lưu trữ in-memory
    data_preprocessor.py   # Tiền xử lý dữ liệu
    pipeline.py            # Pipeline tích hợp
    data/
      data.csv             # Dataset Kaggle (cần tải về)
tests/
    test_models.py
    test_event_collector.py
    test_event_store.py
    test_data_preprocessor.py
    test_pipeline.py
    strategies.py          # Hypothesis strategies
```
