# Requirements Document

## Introduction

The BookStore Microservice system decomposes a monolithic bookstore application into 12 independent microservices using Django REST Framework. Each service owns a single business capability, maintains its own database, and communicates with other services via REST APIs. The system is containerized using Docker Compose. The bounded contexts follow Domain-Driven Design: Identity, Catalog, Ordering, Payment, Shipping, Review, and Recommendation.

## Glossary

- **Customer_Service**: The microservice responsible for customer registration and profile management.
- **Staff_Service**: The microservice responsible for staff account management and authentication.
- **Manager_Service**: The microservice responsible for manager account management and elevated administrative operations.
- **Catalog_Service**: The microservice responsible for organizing and categorizing books into collections.
- **Book_Service**: The microservice responsible for storing and managing book records (title, author, price, stock).
- **Cart_Service**: The microservice responsible for managing shopping carts and cart items for customers.
- **Order_Service**: The microservice responsible for creating and tracking customer orders.
- **Pay_Service**: The microservice responsible for processing payments for orders.
- **Ship_Service**: The microservice responsible for managing shipping and delivery of orders.
- **Comment_Rate_Service**: The microservice responsible for managing customer reviews and ratings on books.
- **Recommender_AI_Service**: The microservice responsible for generating book recommendations for customers.
- **API_Gateway**: The web interface and routing layer that proxies requests to backend microservices.
- **Cart**: A shopping cart associated with a single customer, containing zero or more cart items.
- **Cart_Item**: A line item in a cart referencing a book and a quantity.
- **Order**: A record representing a customer's purchase, including payment and shipping selections.
- **JWT_Token**: A JSON Web Token used for stateless authentication across services.

## Requirements

### Requirement 1: Customer Registration with Automatic Cart Creation

**User Story:** As a customer, I want to register an account so that a shopping cart is automatically created for me and I can start browsing and purchasing books.

#### Acceptance Criteria

1. WHEN a customer submits valid registration data, THE Customer_Service SHALL create a new customer record and return the customer details.
2. WHEN the Customer_Service successfully creates a customer record, THE Customer_Service SHALL send a REST request to the Cart_Service to create a cart for the new customer.
3. WHEN the Cart_Service receives a cart creation request with a valid customer_id, THE Cart_Service SHALL create a new empty cart associated with that customer_id.
4. IF the Cart_Service is unreachable during customer registration, THEN THE Customer_Service SHALL still complete the customer creation and log the cart creation failure.
5. IF a customer submits registration data with a duplicate email, THEN THE Customer_Service SHALL return a validation error indicating the email is already registered.

### Requirement 2: Staff Book Management

**User Story:** As a staff member, I want to manage books in the catalog so that customers can browse and purchase available books.

#### Acceptance Criteria

1. WHEN a staff member submits a new book with title, author, price, and stock, THE Book_Service SHALL create the book record and return the book details.
2. WHEN a staff member requests the list of all books, THE Book_Service SHALL return all book records.
3. WHEN a staff member submits an update for an existing book, THE Book_Service SHALL update the book record with the provided fields.
4. WHEN a staff member requests deletion of a book by book_id, THE Book_Service SHALL remove the book record.
5. IF a staff member submits a book with missing required fields, THEN THE Book_Service SHALL return a validation error listing the missing fields.

### Requirement 3: Staff and Manager Account Management

**User Story:** As an administrator, I want to manage staff and manager accounts so that authorized personnel can operate the bookstore system.

#### Acceptance Criteria

1. THE Staff_Service SHALL provide CRUD operations for staff accounts with fields: name, email, and role.
2. THE Manager_Service SHALL provide CRUD operations for manager accounts with fields: name, email, and role.
3. WHEN a staff account is created with a valid email and name, THE Staff_Service SHALL persist the record and return the staff details.
4. IF a staff or manager account is created with a duplicate email, THEN THE Staff_Service or Manager_Service SHALL return a validation error.

### Requirement 4: Catalog Management

**User Story:** As a staff member, I want to organize books into catalogs so that customers can browse books by category.

#### Acceptance Criteria

1. THE Catalog_Service SHALL provide CRUD operations for catalog categories with fields: name and description.
2. WHEN a catalog category is created with a valid name, THE Catalog_Service SHALL persist the record and return the catalog details.
3. WHEN a client requests all catalogs, THE Catalog_Service SHALL return the list of all catalog categories.

### Requirement 5: Cart Operations

**User Story:** As a customer, I want to add books to my cart, view my cart, and update cart items so that I can prepare my order before checkout.

#### Acceptance Criteria

1. WHEN a customer adds a book to the cart with a book_id and quantity, THE Cart_Service SHALL verify the book exists by calling the Book_Service.
2. WHEN the Book_Service confirms the book exists, THE Cart_Service SHALL create a new cart item in the customer's cart.
3. IF the Book_Service indicates the book does not exist, THEN THE Cart_Service SHALL return an error stating the book was not found.
4. WHEN a customer requests to view the cart by customer_id, THE Cart_Service SHALL return all cart items associated with that customer's cart.
5. WHEN a customer updates the quantity of a cart item, THE Cart_Service SHALL update the cart item record with the new quantity.
6. WHEN a customer removes a cart item by cart_item_id, THE Cart_Service SHALL delete the cart item from the cart.

### Requirement 6: Order Creation with Payment and Shipping

**User Story:** As a customer, I want to place an order from my cart and select payment and shipping methods so that my purchase is processed and delivered.

#### Acceptance Criteria

1. WHEN a customer submits an order with customer_id, payment_method, and shipping_method, THE Order_Service SHALL create a new order record with status "Pending".
2. WHEN the Order_Service creates an order, THE Order_Service SHALL send a REST request to the Pay_Service to initiate payment for the order.
3. WHEN the Order_Service creates an order, THE Order_Service SHALL send a REST request to the Ship_Service to initiate shipping for the order.
4. WHEN the Pay_Service receives a payment request with order_id and amount, THE Pay_Service SHALL create a payment record and return the payment status.
5. WHEN the Ship_Service receives a shipping request with order_id and shipping_method, THE Ship_Service SHALL create a shipping record and return the shipping status.
6. IF the Pay_Service or Ship_Service is unreachable, THEN THE Order_Service SHALL set the order status to "Failed" and return an error.

### Requirement 7: Book Rating and Comments

**User Story:** As a customer, I want to rate and comment on books I have purchased so that other customers can make informed decisions.

#### Acceptance Criteria

1. WHEN a customer submits a rating with book_id, customer_id, rating (1-5), and comment text, THE Comment_Rate_Service SHALL create a review record.
2. WHEN a client requests reviews for a specific book_id, THE Comment_Rate_Service SHALL return all reviews associated with that book.
3. IF a customer submits a rating outside the range 1-5, THEN THE Comment_Rate_Service SHALL return a validation error.
4. THE Comment_Rate_Service SHALL store each review with book_id, customer_id, rating, comment, and created_at timestamp.

### Requirement 8: Book Recommendations

**User Story:** As a customer, I want to receive book recommendations so that I can discover new books that match my interests.

#### Acceptance Criteria

1. WHEN a customer requests recommendations by customer_id, THE Recommender_AI_Service SHALL return a list of recommended book_ids.
2. THE Recommender_AI_Service SHALL generate recommendations based on available customer data (purchase history or ratings).
3. IF no customer data is available for generating recommendations, THEN THE Recommender_AI_Service SHALL return a list of popular or default book_ids.

### Requirement 9: API Gateway Routing and Web Interface

**User Story:** As a user, I want a single entry point to access all bookstore functionality through a web interface so that I do not need to know individual service addresses.

#### Acceptance Criteria

1. THE API_Gateway SHALL route incoming HTTP requests to the appropriate backend microservice based on the URL path.
2. WHEN a user requests the book list page, THE API_Gateway SHALL fetch book data from the Book_Service and render an HTML page.
3. WHEN a user requests the cart page for a customer, THE API_Gateway SHALL fetch cart data from the Cart_Service and render an HTML page.
4. IF a backend microservice is unreachable, THEN THE API_Gateway SHALL return an error page with a descriptive message.

### Requirement 10: Independent Databases per Service

**User Story:** As a system architect, I want each microservice to have its own independent database so that services are decoupled at the data layer.

#### Acceptance Criteria

1. THE Customer_Service SHALL use its own dedicated database instance.
2. THE Book_Service SHALL use its own dedicated database instance.
3. THE Cart_Service SHALL use its own dedicated database instance.
4. THE Order_Service SHALL use its own dedicated database instance.
5. THE Pay_Service SHALL use its own dedicated database instance.
6. THE Ship_Service SHALL use its own dedicated database instance.
7. THE Comment_Rate_Service SHALL use its own dedicated database instance.
8. THE Recommender_AI_Service SHALL use its own dedicated database instance.
9. THE Staff_Service SHALL use its own dedicated database instance.
10. THE Manager_Service SHALL use its own dedicated database instance.
11. THE Catalog_Service SHALL use its own dedicated database instance.

### Requirement 11: Docker Compose Deployment

**User Story:** As a developer, I want to deploy all microservices using Docker Compose so that the entire system can be started with a single command.

#### Acceptance Criteria

1. THE system SHALL provide a docker-compose.yml file that defines all 12 services.
2. WHEN a developer runs `docker-compose up --build`, THE system SHALL build and start all microservices.
3. THE docker-compose.yml SHALL assign unique host ports to each service to avoid port conflicts.
4. THE docker-compose.yml SHALL configure service names that match the inter-service REST call hostnames (e.g., customer-service, book-service, cart-service).

### Requirement 12: Stateless Authentication

**User Story:** As a system architect, I want services to use stateless JWT-based authentication so that no session state is stored on the server.

#### Acceptance Criteria

1. THE API_Gateway SHALL validate JWT_Token on incoming requests before routing to backend services.
2. WHEN a valid JWT_Token is provided, THE API_Gateway SHALL forward the request to the target service with user identity information.
3. IF an invalid or expired JWT_Token is provided, THEN THE API_Gateway SHALL return a 401 Unauthorized response.

### Requirement 13: Service Resilience

**User Story:** As a system architect, I want inter-service communication to be resilient so that temporary failures do not cascade across the system.

#### Acceptance Criteria

1. WHEN a service makes a REST call to another service, THE calling service SHALL apply a timeout of no more than 5 seconds.
2. IF a REST call to another service fails, THEN THE calling service SHALL retry the request up to 2 additional times before returning an error.
3. WHEN a downstream service has failed consecutively beyond a configured threshold, THE calling service SHALL open a circuit breaker and return a fallback response without making further calls for a cooldown period.
