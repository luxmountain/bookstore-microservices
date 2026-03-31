# BookStore Microservice System

Hệ thống BookStore được phân tách thành 12 microservices độc lập sử dụng Django REST Framework, giao tiếp qua REST API, mỗi service có database riêng (SQLite), và được triển khai bằng Docker Compose.

## Kiến trúc hệ thống

```
                        ┌─────────────────┐
                        │   Browser/Client │
                        └────────┬────────┘
                                 │
                        ┌────────▼────────┐
                        │  API Gateway    │
                        │  (Port 8000)    │
                        │  JWT Auth       │
                        └────────┬────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        │                        │                        │
   ┌────▼─────┐           ┌─────▼─────┐           ┌──────▼──────┐
   │ Identity │           │  Catalog  │           │  Ordering   │
   │ Context  │           │  Context  │           │  Context    │
   ├──────────┤           ├───────────┤           ├─────────────┤
   │customer  │           │catalog    │           │cart-service │
   │:8001     │           │:8006      │           │:8003        │
   │staff     │           │book       │           │order-service│
   │:8004     │           │:8002      │           │:8007        │
   │manager   │           └───────────┘           └─────────────┘
   │:8005     │
   └──────────┘
        ┌──────────┐    ┌──────────┐    ┌──────────────┐    ┌──────────────┐
        │ Payment  │    │ Shipping │    │   Review     │    │Recommendation│
        │pay-service│   │ship-svc  │    │comment-rate  │    │recommender-ai│
        │:8008     │    │:8009     │    │:8010         │    │:8011         │
        └──────────┘    └──────────┘    └──────────────┘    └──────────────┘
```

## Danh sách Services

| Service | Port | Mô tả |
|---|---|---|
| api-gateway | 8000 | Web interface, proxy routing, JWT authentication |
| customer-service | 8001 | Quản lý khách hàng, tự động tạo cart khi đăng ký |
| book-service | 8002 | CRUD sách |
| cart-service | 8003 | Quản lý giỏ hàng, validate book tồn tại |
| staff-service | 8004 | Quản lý nhân viên |
| manager-service | 8005 | Quản lý quản lý viên |
| catalog-service | 8006 | Quản lý danh mục sách |
| order-service | 8007 | Tạo đơn hàng, gọi pay-service và ship-service |
| pay-service | 8008 | Xử lý thanh toán |
| ship-service | 8009 | Xử lý vận chuyển |
| comment-rate-service | 8010 | Đánh giá và bình luận sách (rating 1-5) |
| recommender-ai-service | 8011 | Gợi ý sách cho khách hàng |

## Cấu trúc thư mục

```
bookstore-microservice/
├── api-gateway/
├── book-service/
├── cart-service/
├── catalog-service/
├── comment-rate-service/
├── customer-service/
├── manager-service/
├── order-service/
├── pay-service/
├── recommender-ai-service/
├── ship-service/
├── staff-service/
├── docker-compose.yml
└── tests/                          # Docker Compose validation tests
```

Mỗi service có cấu trúc:
```
<service-name>/
├── app/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   └── resilience.py              # (services có gọi REST)
├── service/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── tests/
│   └── test_property_*.py         # Property-based tests
├── Dockerfile
├── manage.py
└── requirements.txt
```

## Yêu cầu hệ thống

- Python 3.11+
- pip
- Docker & Docker Compose (cho deployment)

## Cài đặt & Chạy

### Chạy bằng Docker Compose

```bash
cd bookstore-microservice
docker-compose up --build
```

Tất cả 12 services sẽ khởi động trên các port 8000-8011.

### Chạy từng service riêng lẻ (development)

```bash
cd bookstore-microservice/<service-name>
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

## API Endpoints

### Customer Service (8001)
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/customers/` | Danh sách khách hàng |
| POST | `/customers/` | Đăng ký khách hàng (tự động tạo cart) |
| GET | `/customers/{id}/` | Chi tiết khách hàng |
| PUT | `/customers/{id}/` | Cập nhật khách hàng |
| DELETE | `/customers/{id}/` | Xóa khách hàng |

### Book Service (8002)
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/books/` | Danh sách sách |
| POST | `/books/` | Thêm sách |
| GET | `/books/{id}/` | Chi tiết sách |
| PUT | `/books/{id}/` | Cập nhật sách |
| DELETE | `/books/{id}/` | Xóa sách |

### Cart Service (8003)
| Method | Endpoint | Mô tả |
|---|---|---|
| POST | `/carts/` | Tạo giỏ hàng |
| GET | `/carts/{customer_id}/` | Xem giỏ hàng |
| POST | `/cart-items/` | Thêm sản phẩm vào giỏ |
| PUT | `/cart-items/{id}/` | Cập nhật số lượng |
| DELETE | `/cart-items/{id}/` | Xóa sản phẩm khỏi giỏ |

### Order Service (8007)
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/orders/` | Danh sách đơn hàng |
| POST | `/orders/` | Tạo đơn hàng (gọi pay + ship) |
| GET | `/orders/{id}/` | Chi tiết đơn hàng |

### Pay Service (8008)
| Method | Endpoint | Mô tả |
|---|---|---|
| POST | `/payments/` | Tạo thanh toán |
| GET | `/payments/{id}/` | Trạng thái thanh toán |

### Ship Service (8009)
| Method | Endpoint | Mô tả |
|---|---|---|
| POST | `/shipments/` | Tạo vận chuyển |
| GET | `/shipments/{id}/` | Trạng thái vận chuyển |

### Comment Rate Service (8010)
| Method | Endpoint | Mô tả |
|---|---|---|
| POST | `/reviews/` | Gửi đánh giá (rating 1-5) |
| GET | `/reviews/?book_id={id}` | Đánh giá theo sách |

### Recommender AI Service (8011)
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/recommendations/{customer_id}/` | Gợi ý sách |

### API Gateway (8000)
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/books/` | Trang danh sách sách (HTML) |
| GET | `/cart/{customer_id}/` | Trang giỏ hàng (HTML) |
| ALL | `/api/*` | Proxy tới backend services |

## Giao tiếp giữa các Services

```
Customer Registration:
  Client → API Gateway → Customer Service → Cart Service (tạo cart)

Add to Cart:
  Client → API Gateway → Cart Service → Book Service (validate book)

Place Order:
  Client → API Gateway → Order Service → Pay Service (thanh toán)
                                       → Ship Service (vận chuyển)
```

## Resilience Patterns

Các service có gọi REST tới service khác đều sử dụng module `resilience.py`:

- **Timeout**: 5 giây cho mỗi request
- **Retry**: Tối đa 2 lần retry với exponential backoff (1s, 2s)
- **Circuit Breaker**: Mở sau 3 lần thất bại liên tiếp, cooldown 30 giây

## JWT Authentication

API Gateway sử dụng JWT middleware cho các endpoint `/api/*`:

- Các path công khai (`/books/`, `/cart/`) không yêu cầu JWT
- Các path `/api/*` yêu cầu header `Authorization: Bearer <token>`
- Token được decode bằng PyJWT với thuật toán HS256
- Token hết hạn hoặc không hợp lệ trả về 401 Unauthorized

## Chạy Tests

### Chạy tất cả tests

```bash
# Từng service
cd bookstore-microservice/<service-name>
python -m pytest tests/ --no-header -q

# API Gateway (có thêm unit tests)
cd bookstore-microservice/api-gateway
python -m pytest app/tests.py app/test_middleware.py tests/ --no-header -q

# Docker Compose validation
python -m pytest tests/ --no-header -q -p no:django
```

### Danh sách Property-Based Tests

| Property | Service | Mô tả |
|---|---|---|
| P1 | customer-service | Customer registration round-trip |
| P2 | cart-service | Cart creation round-trip |
| P3 | customer/staff/manager | Duplicate email rejection |
| P4 | book-service | Book CRUD round-trip |
| P5 | book-service | Book validation rejects incomplete data |
| P6 | staff/manager-service | Staff and Manager CRUD round-trip |
| P7 | catalog-service | Catalog CRUD round-trip |
| P8 | cart-service | Cart item lifecycle round-trip |
| P9 | cart-service | Cart rejects non-existent books |
| P10 | order-service | Order creation sets Pending status |
| P11 | order-service | Order triggers payment and shipping |
| P12 | pay/ship-service | Payment and shipment round-trip |
| P13 | comment-rate-service | Review creation and retrieval round-trip |
| P14 | comment-rate-service | Invalid rating rejection |
| P15 | recommender-ai-service | Recommendations return a list |
| P16 | api-gateway | API Gateway routes to correct service |
| P17 | docker-compose | Docker Compose unique ports |
| P18 | api-gateway | Valid JWT forwarding |
| P19 | api-gateway | Invalid JWT returns 401 |
| P20 | resilience | Timeout enforcement |
| P21 | resilience | Retry behavior |
| P22 | resilience | Circuit breaker opens after threshold |

Tất cả property tests sử dụng thư viện [Hypothesis](https://hypothesis.readthedocs.io/) với 100 examples mỗi test.

## Công nghệ sử dụng

- **Framework**: Django REST Framework
- **Database**: SQLite (mỗi service riêng)
- **Authentication**: PyJWT (HS256)
- **Testing**: pytest + Hypothesis (property-based testing)
- **Containerization**: Docker + Docker Compose
- **Inter-service Communication**: REST (synchronous) với resilience patterns
