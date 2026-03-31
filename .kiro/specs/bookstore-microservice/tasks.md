# Implementation Plan: BookStore Microservice System

## Overview

Build 12 Django REST Framework microservices with independent SQLite databases, inter-service REST communication, a shared resilience module, JWT authentication at the API Gateway, and Docker Compose deployment. Each task builds incrementally, wiring services together as they are created.

## Tasks

- [x] 1. Set up project structure and shared resilience module
  - [x] 1.1 Create root project directory and scaffold all 12 Django service projects
    - Create `bookstore-microservice/` root with subdirectories: `customer-service`, `staff-service`, `manager-service`, `catalog-service`, `book-service`, `cart-service`, `order-service`, `pay-service`, `ship-service`, `comment-rate-service`, `recommender-ai-service`, `api-gateway`
    - Each service gets a Django project with an `app` application, `settings.py` with `rest_framework` and `app` in `INSTALLED_APPS`, and its own `db.sqlite3`
    - Add `requirements.txt` per service with `django`, `djangorestframework`, and `requests` (where needed)
    - _Requirements: 10.1–10.11_

  - [x] 1.2 Implement the shared resilience module (`resilience.py`)
    - Create `resilience.py` with `CircuitBreaker` class (failure_threshold=3, cooldown_seconds=30)
    - Implement `resilient_request(method, url, **kwargs)` with 5-second timeout, 2 retries with exponential backoff (1s, 2s), and circuit breaker integration
    - Raise `ServiceUnavailableError` on timeout or circuit open
    - Copy `resilience.py` into each service that makes outgoing REST calls: `customer-service`, `cart-service`, `order-service`, `api-gateway`
    - _Requirements: 13.1, 13.2, 13.3_

  - [x] 1.3 Write property test for timeout enforcement
    - **Property 20: Timeout on inter-service calls**
    - Mock a slow downstream service, verify `resilient_request` raises after ≤5 seconds
    - **Validates: Requirements 13.1**

  - [x] 1.4 Write property test for retry behavior
    - **Property 21: Retry on failure**
    - Mock a failing service, verify exactly 3 total attempts (1 original + 2 retries) before error
    - **Validates: Requirements 13.2**

  - [x] 1.5 Write property test for circuit breaker
    - **Property 22: Circuit breaker opens after threshold**
    - Mock consecutive failures beyond threshold (3), verify circuit opens and fallback is returned without further calls during cooldown
    - **Validates: Requirements 13.3**

- [x] 2. Checkpoint - Ensure resilience module tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 3. Implement Identity services (customer, staff, manager)
  - [x] 3.1 Implement customer-service models, serializers, views, and urls
    - Create `Customer` model (name, email unique, created_at)
    - Create `CustomerSerializer` with all fields
    - Implement `CustomerListCreate` view (GET list, POST create with cart creation call via `resilient_request` to Cart_Service)
    - Implement `CustomerDetail` view (GET, PUT, DELETE by id)
    - Wire urls at `/customers/` and `/customers/{id}/`
    - On POST, call `resilient_request('POST', CART_SERVICE_URL + '/carts/', json={'customer_id': customer.id})`; if cart creation fails, log error but still return customer
    - _Requirements: 1.1, 1.2, 1.4, 1.5_

  - [x] 3.2 Implement staff-service models, serializers, views, and urls
    - Create `Staff` model (name, email unique, role)
    - Create `StaffSerializer` with all fields
    - Implement full CRUD views at `/staff/` and `/staff/{id}/`
    - _Requirements: 3.1, 3.3, 3.4_

  - [x] 3.3 Implement manager-service models, serializers, views, and urls
    - Create `Manager` model (name, email unique, role)
    - Create `ManagerSerializer` with all fields
    - Implement full CRUD views at `/managers/` and `/managers/{id}/`
    - _Requirements: 3.2, 3.4_

  - [x] 3.4 Write property test for customer registration round-trip
    - **Property 1: Customer registration round-trip**
    - Generate random valid customer data, create via API, retrieve, verify name/email match and cart creation call was triggered
    - **Validates: Requirements 1.1, 1.2**

  - [x] 3.5 Write property test for duplicate email rejection
    - **Property 3: Duplicate email rejection**
    - For Customer_Service, Staff_Service, and Manager_Service: create a record, attempt duplicate email, verify validation error and no duplicate created
    - **Validates: Requirements 1.5, 3.4**

  - [x] 3.6 Write property test for staff and manager CRUD round-trip
    - **Property 6: Staff and Manager CRUD round-trip**
    - Generate random staff/manager data, exercise full CRUD cycle, verify data at each step and 404 after deletion
    - **Validates: Requirements 3.1, 3.2, 3.3**

- [x] 4. Implement Catalog and Book services
  - [x] 4.1 Implement catalog-service models, serializers, views, and urls
    - Create `Catalog` model (name, description)
    - Create `CatalogSerializer` with all fields
    - Implement full CRUD views at `/catalogs/` and `/catalogs/{id}/`
    - _Requirements: 4.1, 4.2, 4.3_

  - [x] 4.2 Implement book-service models, serializers, views, and urls
    - Create `Book` model (title, author, price, stock, catalog_id nullable)
    - Create `BookSerializer` with all fields and validation for required fields (title, author, price, stock)
    - Implement full CRUD views at `/books/` and `/books/{id}/`
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_

  - [x] 4.3 Write property test for catalog CRUD round-trip
    - **Property 7: Catalog CRUD round-trip**
    - Generate random catalog data, exercise full CRUD cycle, verify listing includes all created catalogs
    - **Validates: Requirements 4.1, 4.2, 4.3**

  - [x] 4.4 Write property test for book CRUD round-trip
    - **Property 4: Book CRUD round-trip**
    - Generate random book data, create/retrieve/update/retrieve/delete, verify data at each step and 404 after deletion
    - **Validates: Requirements 2.1, 2.2, 2.3, 2.4**

  - [x] 4.5 Write property test for book validation rejects incomplete data
    - **Property 5: Book validation rejects incomplete data**
    - Generate random subsets of required book fields with at least one missing, verify 400 error listing missing fields
    - **Validates: Requirements 2.5**

- [x] 5. Checkpoint - Ensure identity and catalog service tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 6. Implement Cart service
  - [x] 6.1 Implement cart-service models, serializers, views, and urls
    - Create `Cart` model (customer_id unique, created_at) and `CartItem` model (cart FK, book_id, quantity positive)
    - Create `CartSerializer` and `CartItemSerializer`
    - Implement `CartCreate` view (POST `/carts/`)
    - Implement `ViewCart` view (GET `/carts/{customer_id}/`) returning all cart items
    - Implement `AddCartItem` view (POST `/cart-items/`) that validates book exists via `resilient_request('GET', BOOK_SERVICE_URL + '/books/{book_id}/')` before creating item
    - Implement `UpdateCartItem` view (PUT `/cart-items/{id}/`) and `DeleteCartItem` view (DELETE `/cart-items/{id}/`)
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 1.3_

  - [x] 6.2 Write property test for cart creation round-trip
    - **Property 2: Cart creation round-trip**
    - Generate random customer_ids, create carts, retrieve by customer_id, verify empty cart
    - **Validates: Requirements 1.3**

  - [x] 6.3 Write property test for cart item lifecycle
    - **Property 8: Cart item lifecycle round-trip**
    - Generate random cart items with valid books (mock Book_Service), exercise add/view/update/view/remove lifecycle
    - **Validates: Requirements 5.1, 5.2, 5.4, 5.5, 5.6**

  - [x] 6.4 Write property test for cart rejects non-existent books
    - **Property 9: Cart rejects non-existent books**
    - Generate random non-existent book_ids (mock Book_Service 404), verify error returned and cart unchanged
    - **Validates: Requirements 5.3**

- [x] 7. Implement Order, Payment, and Shipping services
  - [x] 7.1 Implement pay-service models, serializers, views, and urls
    - Create `Payment` model (order_id, amount, status with choices, created_at)
    - Create `PaymentSerializer` with all fields
    - Implement POST `/payments/` and GET `/payments/{id}/`
    - _Requirements: 6.4_

  - [x] 7.2 Implement ship-service models, serializers, views, and urls
    - Create `Shipment` model (order_id, shipping_method, status with choices, created_at)
    - Create `ShipmentSerializer` with all fields
    - Implement POST `/shipments/` and GET `/shipments/{id}/`
    - _Requirements: 6.5_

  - [x] 7.3 Implement order-service models, serializers, views, and urls
    - Create `Order` model (customer_id, payment_method, shipping_method, status with choices, total_amount, created_at)
    - Create `OrderSerializer` with all fields
    - Implement POST `/orders/` that creates order with status "Pending", then calls Pay_Service and Ship_Service via `resilient_request`
    - If Pay_Service or Ship_Service is unreachable, set order status to "Failed"
    - Implement GET `/orders/` and GET `/orders/{id}/`
    - _Requirements: 6.1, 6.2, 6.3, 6.6_

  - [x] 7.4 Write property test for order creation sets Pending status
    - **Property 10: Order creation sets Pending status**
    - Generate random order data, create order (mock Pay/Ship services), verify status is "Pending"
    - **Validates: Requirements 6.1**

  - [x] 7.5 Write property test for order triggers payment and shipping
    - **Property 11: Order creation triggers payment and shipping**
    - Generate random orders, verify REST calls to Pay_Service and Ship_Service are made with correct data
    - **Validates: Requirements 6.2, 6.3**

  - [x] 7.6 Write property test for payment and shipment round-trip
    - **Property 12: Payment and shipment creation round-trip**
    - Generate random payment/shipment data, create and retrieve, verify data matches
    - **Validates: Requirements 6.4, 6.5**

- [x] 8. Checkpoint - Ensure ordering service tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 9. Implement Review and Recommendation services
  - [x] 9.1 Implement comment-rate-service models, serializers, views, and urls
    - Create `Review` model (book_id, customer_id, rating integer, comment text, created_at)
    - Create `ReviewSerializer` with validation: rating must be integer 1-5
    - Implement POST `/reviews/` and GET `/reviews/?book_id={id}`
    - _Requirements: 7.1, 7.2, 7.3, 7.4_

  - [x] 9.2 Implement recommender-ai-service models, serializers, views, and urls
    - Create `Recommendation` model (customer_id, book_ids JSONField, generated_at)
    - Implement GET `/recommendations/{customer_id}/` that returns recommended book_ids (return defaults if no data)
    - _Requirements: 8.1, 8.2, 8.3_

  - [x] 9.3 Write property test for review creation and retrieval round-trip
    - **Property 13: Review creation and retrieval round-trip**
    - Generate random valid review data (rating 1-5), create review, query by book_id, verify all fields present
    - **Validates: Requirements 7.1, 7.2, 7.4**

  - [x] 9.4 Write property test for invalid rating rejection
    - **Property 14: Invalid rating rejection**
    - Generate random integers outside 1-5, submit review, verify 400 error and no record created
    - **Validates: Requirements 7.3**

  - [x] 9.5 Write property test for recommendations return a list
    - **Property 15: Recommendations return a list**
    - Generate random customer_ids, request recommendations, verify response is a list of book_ids
    - **Validates: Requirements 8.1**

- [x] 10. Implement API Gateway with JWT authentication
  - [x] 10.1 Implement API Gateway routing and proxy views
    - Create Django project for api-gateway on port 8000
    - Implement proxy view that routes `/api/*` requests to correct backend service based on URL path prefix using `resilient_request`
    - Implement `book_list` view (GET `/books/`) that fetches from Book_Service and renders `books.html`
    - Implement `view_cart` view (GET `/cart/{customer_id}/`) that fetches from Cart_Service and renders `cart.html`
    - Create HTML templates: `books.html` and `cart.html`
    - Return error page if backend service is unreachable
    - _Requirements: 9.1, 9.2, 9.3, 9.4_

  - [x] 10.2 Implement JWT authentication middleware in API Gateway
    - Create JWT validation middleware that checks `Authorization` header on incoming requests
    - On valid JWT: extract user identity, attach to request, forward to backend service
    - On invalid/expired JWT: return 401 Unauthorized without forwarding
    - Use `PyJWT` library for token validation
    - _Requirements: 12.1, 12.2, 12.3_

  - [x] 10.3 Write property test for API Gateway routes to correct service
    - **Property 16: API Gateway routes to correct service**
    - Generate random URL paths from routing config, verify each is forwarded to the correct backend service
    - **Validates: Requirements 9.1**

  - [x] 10.4 Write property test for valid JWT forwarding
    - **Property 18: Valid JWT forwarding**
    - Generate random valid JWTs, verify request is forwarded with user identity extracted from token
    - **Validates: Requirements 12.1, 12.2**

  - [x] 10.5 Write property test for invalid JWT returns 401
    - **Property 19: Invalid JWT returns 401**
    - Generate random invalid/expired JWTs, verify 401 response and no forwarding to backend
    - **Validates: Requirements 12.3**

- [x] 11. Checkpoint - Ensure gateway and auth tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 12. Create Docker Compose configuration and wire everything together
  - [x] 12.1 Create Dockerfiles for each service
    - Create a `Dockerfile` in each service directory: Python base image, install dependencies, run migrations, start Django dev server on port 8000
    - _Requirements: 11.2_

  - [x] 12.2 Create `docker-compose.yml` with all 12 services
    - Define all 12 services with unique host port mappings: api-gateway:8000, customer-service:8001, book-service:8002, cart-service:8003, staff-service:8004, manager-service:8005, catalog-service:8006, order-service:8007, pay-service:8008, ship-service:8009, comment-rate-service:8010, recommender-ai-service:8011
    - Configure service names to match inter-service REST call hostnames
    - _Requirements: 11.1, 11.3, 11.4_

  - [x] 12.3 Write property test for Docker Compose unique ports
    - **Property 17: Docker Compose unique ports**
    - Parse `docker-compose.yml`, extract all host port mappings, verify all are distinct
    - **Validates: Requirements 11.3**

- [x] 13. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Property-based tests use the `hypothesis` library for Python/Django
- Checkpoints ensure incremental validation at logical boundaries
- The resilience module is implemented first since multiple services depend on it
- All services use SQLite (Django default) for database-per-service isolation
