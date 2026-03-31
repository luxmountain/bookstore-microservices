# Design Document: BookStore Microservice System

## Overview

This design describes a BookStore system decomposed into 12 independent Django REST Framework microservices, each owning a single business capability. Services communicate via synchronous REST calls, use independent SQLite databases, and are deployed via Docker Compose. An API Gateway provides a unified web interface and handles JWT authentication. Resilience patterns (timeout, retry, circuit breaker) protect inter-service communication.

The system follows Domain-Driven Design with seven bounded contexts:
- **Identity**: customer-service, staff-service, manager-service
- **Catalog**: catalog-service, book-service
- **Ordering**: cart-service, order-service
- **Payment**: pay-service
- **Shipping**: ship-service
- **Review**: comment-rate-service
- **Recommendation**: recommender-ai-service

## Architecture

### High-Level Architecture

```mermaid
graph TB
    Client[Browser / Client]
    GW[API Gateway :8000]
    
    Client --> GW
    
    subgraph Identity
        CS[customer-service :8001]
        SS[staff-service :8004]
        MS[manager-service :8005]
    end
    
    subgraph Catalog
        CAT[catalog-service :8006]
        BS[book-service :8002]
    end
    
    subgraph Ordering
        CART[cart-service :8003]
        OS[order-service :8007]
    end
    
    subgraph Payment
        PS[pay-service :8008]
    end
    
    subgraph Shipping
        SHS[ship-service :8009]
    end
    
    subgraph Review
        CRS[comment-rate-service :8010]
    end
    
    subgraph Recommendation
        REC[recommender-ai-service :8011]
    end
    
    GW --> CS
    GW --> SS
    GW --> MS
    GW --> CAT
    GW --> BS
    GW --> CART
    GW --> OS
    GW --> PS
    GW --> SHS
    GW --> CRS
    GW --> REC
    
    CS -->|POST /carts/| CART
    CART -->|GET /books/| BS
    OS -->|POST /payments/| PS
    OS -->|POST /shipments/| SHS
```

### Inter-Service Communication Flow

```mermaid
sequenceDiagram
    participant C as Client
    participant GW as API Gateway
    participant CS as Customer Service
    participant CART as Cart Service
    participant BS as Book Service
    participant OS as Order Service
    participant PS as Pay Service
    participant SHS as Ship Service

    Note over C,SHS: Customer Registration Flow
    C->>GW: POST /customers/
    GW->>CS: POST /customers/
    CS->>CART: POST /carts/ {customer_id}
    CART-->>CS: Cart created
    CS-->>GW: Customer created
    GW-->>C: 201 Created

    Note over C,SHS: Add to Cart Flow
    C->>GW: POST /cart-items/
    GW->>CART: POST /cart-items/
    CART->>BS: GET /books/{book_id}/
    BS-->>CART: Book details
    CART-->>GW: Item added
    GW-->>C: 201 Created

    Note over C,SHS: Order Creation Flow
    C->>GW: POST /orders/
    GW->>OS: POST /orders/
    OS->>PS: POST /payments/ {order_id, amount}
    PS-->>OS: Payment status
    OS->>SHS: POST /shipments/ {order_id, method}
    SHS-->>OS: Shipping status
    OS-->>GW: Order created
    GW-->>C: 201 Created
```

### Design Decisions

1. **Synchronous REST over async messaging**: The assignment scope uses direct REST calls between services. This simplifies implementation while the resilience layer (timeout, retry, circuit breaker) mitigates the downsides of synchronous coupling.

2. **SQLite per service**: Each service uses its own SQLite database file. This satisfies the database-per-service principle with zero infrastructure overhead. SQLite is sufficient for the academic scope.

3. **API Gateway as Django app**: The gateway is a Django project that uses `requests` to proxy calls to backend services and renders HTML templates. It also handles JWT validation.

4. **ID-based cross-service references**: Services store foreign IDs (e.g., `customer_id` in Cart, `book_id` in CartItem) as plain integers rather than foreign keys, since the referenced entities live in different databases.

## Components and Interfaces

### 1. customer-service (Port 8001)

| Endpoint | Method | Description |
|---|---|---|
| `/customers/` | GET | List all customers |
| `/customers/` | POST | Register a new customer (triggers cart creation) |
| `/customers/{id}/` | GET | Get customer by ID |
| `/customers/{id}/` | PUT | Update customer |
| `/customers/{id}/` | DELETE | Delete customer |

### 2. staff-service (Port 8004)

| Endpoint | Method | Description |
|---|---|---|
| `/staff/` | GET | List all staff |
| `/staff/` | POST | Create staff account |
| `/staff/{id}/` | GET/PUT/DELETE | CRUD on staff account |

### 3. manager-service (Port 8005)

| Endpoint | Method | Description |
|---|---|---|
| `/managers/` | GET | List all managers |
| `/managers/` | POST | Create manager account |
| `/managers/{id}/` | GET/PUT/DELETE | CRUD on manager account |

### 4. catalog-service (Port 8006)

| Endpoint | Method | Description |
|---|---|---|
| `/catalogs/` | GET | List all catalog categories |
| `/catalogs/` | POST | Create catalog category |
| `/catalogs/{id}/` | GET/PUT/DELETE | CRUD on catalog category |

### 5. book-service (Port 8002)

| Endpoint | Method | Description |
|---|---|---|
| `/books/` | GET | List all books |
| `/books/` | POST | Create a book |
| `/books/{id}/` | GET | Get book by ID |
| `/books/{id}/` | PUT | Update book |
| `/books/{id}/` | DELETE | Delete book |

### 6. cart-service (Port 8003)

| Endpoint | Method | Description |
|---|---|---|
| `/carts/` | POST | Create a cart for a customer |
| `/carts/{customer_id}/` | GET | View cart items for a customer |
| `/cart-items/` | POST | Add item to cart (validates book via book-service) |
| `/cart-items/{id}/` | PUT | Update cart item quantity |
| `/cart-items/{id}/` | DELETE | Remove cart item |

### 7. order-service (Port 8007)

| Endpoint | Method | Description |
|---|---|---|
| `/orders/` | POST | Create order (triggers payment + shipping) |
| `/orders/` | GET | List all orders |
| `/orders/{id}/` | GET | Get order by ID |

### 8. pay-service (Port 8008)

| Endpoint | Method | Description |
|---|---|---|
| `/payments/` | POST | Create payment record |
| `/payments/{id}/` | GET | Get payment status |

### 9. ship-service (Port 8009)

| Endpoint | Method | Description |
|---|---|---|
| `/shipments/` | POST | Create shipment record |
| `/shipments/{id}/` | GET | Get shipment status |

### 10. comment-rate-service (Port 8010)

| Endpoint | Method | Description |
|---|---|---|
| `/reviews/` | POST | Submit a review (rating 1-5 + comment) |
| `/reviews/?book_id={id}` | GET | Get reviews for a book |

### 11. recommender-ai-service (Port 8011)

| Endpoint | Method | Description |
|---|---|---|
| `/recommendations/{customer_id}/` | GET | Get recommendations for a customer |

### 12. api-gateway (Port 8000)

| Endpoint | Method | Description |
|---|---|---|
| `/books/` | GET | Render book list HTML page |
| `/cart/{customer_id}/` | GET | Render cart HTML page |
| `/api/*` | ALL | Proxy to backend services |

### Resilience Module (shared utility)

Each service that makes outgoing REST calls uses a shared resilience wrapper:

```python
# resilience.py - shared across calling services
class CircuitBreaker:
    def __init__(self, failure_threshold=3, cooldown_seconds=30):
        ...

def resilient_request(method, url, **kwargs):
    """Makes HTTP request with timeout (5s), retry (2 retries), and circuit breaker."""
    ...
```

## Data Models

### customer-service

```python
class Customer(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
```

### staff-service

```python
class Staff(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=100)
```

### manager-service

```python
class Manager(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=100)
```

### catalog-service

```python
class Catalog(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
```

### book-service

```python
class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField()
    catalog_id = models.IntegerField(null=True, blank=True)
```

### cart-service

```python
class Cart(models.Model):
    customer_id = models.IntegerField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    book_id = models.IntegerField()
    quantity = models.PositiveIntegerField()
```

### order-service

```python
class Order(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Failed', 'Failed'),
    ]
    customer_id = models.IntegerField()
    payment_method = models.CharField(max_length=100)
    shipping_method = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
```

### pay-service

```python
class Payment(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Completed', 'Completed'),
        ('Failed', 'Failed'),
    ]
    order_id = models.IntegerField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
```

### ship-service

```python
class Shipment(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Shipped', 'Shipped'),
        ('Delivered', 'Delivered'),
    ]
    order_id = models.IntegerField()
    shipping_method = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
```

### comment-rate-service

```python
class Review(models.Model):
    book_id = models.IntegerField()
    customer_id = models.IntegerField()
    rating = models.IntegerField()  # validated 1-5
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
```

### recommender-ai-service

```python
class Recommendation(models.Model):
    customer_id = models.IntegerField()
    book_ids = models.JSONField(default=list)
    generated_at = models.DateTimeField(auto_now_add=True)
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Customer registration round-trip

*For any* valid customer data (non-empty name, unique email), creating a customer via the Customer_Service and then retrieving it should return the same name and email, and the Customer_Service should have triggered a cart creation call to the Cart_Service with the new customer's ID.

**Validates: Requirements 1.1, 1.2**

### Property 2: Cart creation round-trip

*For any* valid customer_id, creating a cart via the Cart_Service and then retrieving the cart by customer_id should return an empty cart associated with that customer_id.

**Validates: Requirements 1.3**

### Property 3: Duplicate email rejection

*For any* service with a unique email constraint (Customer_Service, Staff_Service, Manager_Service), if a record with a given email already exists, attempting to create another record with the same email should return a validation error and not create a duplicate.

**Validates: Requirements 1.5, 3.4**

### Property 4: Book CRUD round-trip

*For any* valid book data (title, author, price, stock), creating a book, retrieving it, updating it with new values, retrieving again, and then deleting it should: return the original data on first retrieval, return the updated data on second retrieval, and result in the book not being found after deletion.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

### Property 5: Book validation rejects incomplete data

*For any* subset of required book fields (title, author, price, stock) that is missing at least one field, submitting to the Book_Service should return a validation error listing the missing fields.

**Validates: Requirements 2.5**

### Property 6: Staff and Manager CRUD round-trip

*For any* valid staff or manager data (name, unique email, role), the full CRUD cycle (create, read, update, delete) on the Staff_Service or Manager_Service should persist and return correct data at each step, and the record should not be found after deletion.

**Validates: Requirements 3.1, 3.2, 3.3**

### Property 7: Catalog CRUD round-trip

*For any* valid catalog data (name, description), the full CRUD cycle on the Catalog_Service should persist and return correct data at each step, and listing all catalogs should include every created catalog.

**Validates: Requirements 4.1, 4.2, 4.3**

### Property 8: Cart item lifecycle round-trip

*For any* customer with a cart and any valid book (confirmed by Book_Service), adding a cart item, viewing the cart, updating the item quantity, viewing again, and then removing the item should: show the item after adding, reflect the updated quantity after update, and not include the item after removal.

**Validates: Requirements 5.1, 5.2, 5.4, 5.5, 5.6**

### Property 9: Cart rejects non-existent books

*For any* book_id that does not exist in the Book_Service, attempting to add it to a cart should return an error indicating the book was not found, and the cart should remain unchanged.

**Validates: Requirements 5.3**

### Property 10: Order creation sets Pending status

*For any* valid order data (customer_id, payment_method, shipping_method), creating an order should result in a record with status "Pending".

**Validates: Requirements 6.1**

### Property 11: Order creation triggers payment and shipping

*For any* created order, the Order_Service should send a REST request to the Pay_Service with the order_id and amount, and a REST request to the Ship_Service with the order_id and shipping_method.

**Validates: Requirements 6.2, 6.3**

### Property 12: Payment and shipment creation round-trip

*For any* valid payment data (order_id, amount) or shipment data (order_id, shipping_method), creating a record via the Pay_Service or Ship_Service and then retrieving it should return the same data with a valid status.

**Validates: Requirements 6.4, 6.5**

### Property 13: Review creation and retrieval round-trip

*For any* valid review data (book_id, customer_id, rating 1-5, comment), creating a review and then querying reviews by book_id should include the created review with all fields (book_id, customer_id, rating, comment, created_at).

**Validates: Requirements 7.1, 7.2, 7.4**

### Property 14: Invalid rating rejection

*For any* integer rating outside the range 1-5, submitting a review to the Comment_Rate_Service should return a validation error and not create a review record.

**Validates: Requirements 7.3**

### Property 15: Recommendations return a list

*For any* customer_id, requesting recommendations from the Recommender_AI_Service should return a list of book_ids (possibly empty only if no data and no defaults exist, but per requirements, defaults should be returned).

**Validates: Requirements 8.1**

### Property 16: API Gateway routes to correct service

*For any* URL path defined in the gateway routing configuration, the API_Gateway should forward the request to the correct backend microservice based on the path prefix.

**Validates: Requirements 9.1**

### Property 17: Docker Compose unique ports

*For any* pair of services defined in docker-compose.yml, their assigned host ports should be distinct.

**Validates: Requirements 11.3**

### Property 18: Valid JWT forwarding

*For any* request with a valid JWT_Token, the API_Gateway should validate the token and forward the request to the target service with user identity information extracted from the token.

**Validates: Requirements 12.1, 12.2**

### Property 19: Invalid JWT returns 401

*For any* request with an invalid or expired JWT_Token, the API_Gateway should return a 401 Unauthorized response without forwarding to any backend service.

**Validates: Requirements 12.3**

### Property 20: Timeout on inter-service calls

*For any* inter-service REST call, the calling service should apply a timeout of no more than 5 seconds.

**Validates: Requirements 13.1**

### Property 21: Retry on failure

*For any* failed inter-service REST call, the calling service should retry the request up to 2 additional times before returning an error, resulting in a maximum of 3 total attempts.

**Validates: Requirements 13.2**

### Property 22: Circuit breaker opens after threshold

*For any* downstream service that has failed consecutively beyond the configured threshold, the calling service should open the circuit breaker and return a fallback response without making further calls for the cooldown period.

**Validates: Requirements 13.3**

## Error Handling

### Service-Level Error Handling

Each service implements consistent error responses using DRF's exception handling:

| Error Type | HTTP Status | Response Format |
|---|---|---|
| Validation error (missing/invalid fields) | 400 Bad Request | `{"field_name": ["error message"]}` |
| Resource not found | 404 Not Found | `{"detail": "Not found."}` |
| Duplicate unique constraint | 400 Bad Request | `{"email": ["This field must be unique."]}` |
| Unauthorized (invalid/missing JWT) | 401 Unauthorized | `{"detail": "Authentication credentials were not provided."}` |
| Downstream service unreachable | 503 Service Unavailable | `{"error": "Service temporarily unavailable"}` |

### Inter-Service Error Handling

1. **Timeout**: All outgoing REST calls use a 5-second timeout. On timeout, the resilience module raises a `ServiceUnavailableError`.
2. **Retry**: Failed calls are retried up to 2 times with exponential backoff (1s, 2s).
3. **Circuit Breaker**: After 3 consecutive failures to a service, the circuit opens for 30 seconds. During this period, calls return a fallback error immediately without attempting the request.
4. **Graceful Degradation**:
   - Customer registration succeeds even if cart creation fails (logs the error).
   - Order creation sets status to "Failed" if payment or shipping service is unreachable.
   - API Gateway returns an error page if a backend service is down.

### Validation Rules

| Service | Validation |
|---|---|
| Customer_Service | email: required, unique, valid format; name: required, non-empty |
| Book_Service | title, author: required, non-empty; price: required, positive decimal; stock: required, non-negative integer |
| Comment_Rate_Service | rating: required, integer 1-5; book_id, customer_id: required |
| Cart_Service | book_id: must exist in Book_Service; quantity: positive integer |
| Order_Service | customer_id, payment_method, shipping_method: required |

## Testing Strategy

### Dual Testing Approach

The system uses both unit tests and property-based tests for comprehensive coverage.

### Unit Tests

Unit tests cover specific examples, edge cases, and integration points:

- **Edge cases**: Cart_Service unreachable during registration (Req 1.4), Pay/Ship_Service unreachable during order creation (Req 6.6), backend unreachable from API Gateway (Req 9.4), no customer data for recommendations (Req 8.3).
- **Examples**: API Gateway renders book list HTML (Req 9.2), API Gateway renders cart HTML (Req 9.3), docker-compose.yml contains all 12 services (Req 11.1), service names match hostnames (Req 11.4).
- **Error conditions**: Invalid JWT returns 401, missing required fields return validation errors.

### Property-Based Tests

Property-based tests verify universal properties across randomly generated inputs. Each property test:
- Runs a minimum of 100 iterations
- References the design document property it validates
- Uses `hypothesis` (Python PBT library) for generating test data

**Library**: [Hypothesis](https://hypothesis.readthedocs.io/) for Python/Django.

**Tag format**: Each test is tagged with a comment:
```python
# Feature: bookstore-microservice, Property {number}: {property_text}
```

**Property test mapping**:

| Property | Test Description |
|---|---|
| Property 1 | Generate random valid customer data, create, retrieve, verify round-trip and cart call |
| Property 2 | Generate random customer_ids, create carts, verify empty cart retrieval |
| Property 3 | Generate random emails, create record, attempt duplicate, verify rejection |
| Property 4 | Generate random book data, exercise full CRUD cycle |
| Property 5 | Generate random subsets of required fields with at least one missing, verify rejection |
| Property 6 | Generate random staff/manager data, exercise full CRUD cycle |
| Property 7 | Generate random catalog data, exercise full CRUD cycle |
| Property 8 | Generate random cart items, exercise add/view/update/remove lifecycle |
| Property 9 | Generate random non-existent book_ids, verify cart rejection |
| Property 10 | Generate random order data, verify Pending status |
| Property 11 | Generate random orders, verify payment and shipping calls are made |
| Property 12 | Generate random payment/shipment data, verify creation round-trip |
| Property 13 | Generate random review data with valid ratings, verify creation and retrieval by book_id |
| Property 14 | Generate random integers outside 1-5, verify review rejection |
| Property 15 | Generate random customer_ids, verify recommendations return a list |
| Property 16 | Generate random URL paths from routing config, verify correct service routing |
| Property 17 | Parse docker-compose.yml, verify all host port pairs are distinct |
| Property 18 | Generate random valid JWTs, verify forwarding with identity |
| Property 19 | Generate random invalid/expired JWTs, verify 401 response |
| Property 20 | Mock slow services, verify timeout is applied at ≤5 seconds |
| Property 21 | Mock failing services, verify exactly 3 total attempts (1 + 2 retries) |
| Property 22 | Mock consecutive failures beyond threshold, verify circuit opens and fallback is returned |

Each correctness property is implemented by a single property-based test. Unit tests complement these by covering the edge cases and specific examples listed above.
