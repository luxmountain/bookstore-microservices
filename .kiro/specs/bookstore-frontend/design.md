# Tài liệu Thiết kế: BookStore Frontend

## Tổng quan

Hệ thống BookStore Frontend gồm 2 ứng dụng Next.js độc lập:

- **Buyer App** (`bookstore-frontend/buyer-app`): Giao diện khách hàng — duyệt sách, giỏ hàng, đặt hàng, đánh giá, gợi ý sách.
- **Admin App** (`bookstore-frontend/admin-app`): Giao diện quản trị — CRUD sách/danh mục/nhân viên/quản lý, xem khách hàng, quản lý đơn hàng, kiểm duyệt đánh giá.

Cả hai ứng dụng sử dụng chung tech stack: Next.js 14 App Router, TypeScript, Tailwind CSS, shadcn/ui, Lucide React. Giao tiếp với backend thông qua API Gateway tại `http://localhost:8000` với xác thực JWT (HS256).

### Quyết định thiết kế chính

1. **2 ứng dụng riêng biệt thay vì monorepo**: Buyer App và Admin App có đối tượng người dùng, layout, và luồng điều hướng hoàn toàn khác nhau. Tách riêng giúp deploy độc lập và giảm bundle size.
2. **API Client dùng chung**: Cả hai app dùng module `api-client` với cùng logic gắn JWT token, xử lý lỗi, và retry. Module này được đặt trong mỗi app tại `lib/api-client.ts`.
3. **Client-side state cho auth**: JWT token được lưu trong `localStorage` và gắn vào header `Authorization: Bearer <token>` cho mọi request `/api/*`.
4. **shadcn/ui cho UI components**: Sử dụng shadcn/ui (dựa trên Radix UI) để có component accessible, customizable qua Tailwind CSS.
5. **Server Components + Client Components**: Sử dụng Next.js App Router với Server Components cho layout tĩnh và Client Components (`"use client"`) cho các trang có tương tác (form, state).

## Kiến trúc

### Kiến trúc tổng thể

```mermaid
graph TB
    subgraph "Buyer App :3000"
        BA_Layout[Layout: Header + Footer]
        BA_Home[Trang chủ]
        BA_Books[Book List Page]
        BA_Detail[Book Detail Page]
        BA_Cart[Cart Page]
        BA_Checkout[Checkout Page]
        BA_Orders[Order History Page]
        BA_Auth[Login / Register]
    end

    subgraph "Admin App :3001"
        AA_Layout[Layout: Sidebar]
        AA_Dashboard[Dashboard Page]
        AA_Books[Quản lý Sách]
        AA_Catalogs[Quản lý Danh mục]
        AA_Staff[Quản lý Nhân viên]
        AA_Managers[Quản lý Quản lý]
        AA_Customers[Xem Khách hàng]
        AA_Orders[Quản lý Đơn hàng]
        AA_Reviews[Kiểm duyệt Đánh giá]
        AA_Auth[Login]
    end

    subgraph "API Gateway :8000"
        GW["/api/* Proxy + JWT Auth"]
    end

    BA_Layout --> GW
    AA_Layout --> GW
    GW --> Services["12 Microservices (8001-8011)"]
```

### Cấu trúc thư mục Buyer App

```
bookstore-frontend/buyer-app/
├── app/
│   ├── layout.tsx              # Root layout: Header + Footer
│   ├── page.tsx                # Trang chủ
│   ├── books/
│   │   ├── page.tsx            # Book List Page
│   │   └── [id]/
│   │       └── page.tsx        # Book Detail Page
│   ├── cart/
│   │   └── page.tsx            # Cart Page
│   ├── checkout/
│   │   └── page.tsx            # Checkout Page
│   ├── orders/
│   │   ├── page.tsx            # Order History Page
│   │   └── [id]/
│   │       └── page.tsx        # Order Detail Page
│   ├── login/
│   │   └── page.tsx            # Login Page
│   └── register/
│       └── page.tsx            # Register Page
├── components/
│   ├── ui/                     # shadcn/ui components
│   ├── header.tsx
│   ├── footer.tsx
│   ├── book-card.tsx
│   ├── book-grid.tsx
│   ├── cart-item.tsx
│   ├── review-form.tsx
│   ├── review-list.tsx
│   ├── recommendation-list.tsx
│   └── order-card.tsx
├── lib/
│   ├── api-client.ts           # HTTP client với JWT
│   ├── auth.ts                 # Auth module: login, register, token management
│   ├── types.ts                # TypeScript interfaces
│   └── utils.ts                # Utility functions
├── next.config.js
├── tailwind.config.ts
├── tsconfig.json
└── package.json
```

### Cấu trúc thư mục Admin App

```
bookstore-frontend/admin-app/
├── app/
│   ├── layout.tsx              # Root layout: Sidebar
│   ├── page.tsx                # Dashboard Page
│   ├── books/
│   │   └── page.tsx            # Quản lý Sách
│   ├── catalogs/
│   │   └── page.tsx            # Quản lý Danh mục
│   ├── staff/
│   │   └── page.tsx            # Quản lý Nhân viên
│   ├── managers/
│   │   └── page.tsx            # Quản lý Quản lý
│   ├── customers/
│   │   └── page.tsx            # Xem Khách hàng
│   ├── orders/
│   │   ├── page.tsx            # Quản lý Đơn hàng
│   │   └── [id]/
│   │       └── page.tsx        # Chi tiết Đơn hàng
│   ├── reviews/
│   │   └── page.tsx            # Kiểm duyệt Đánh giá
│   └── login/
│       └── page.tsx            # Login Page
├── components/
│   ├── ui/                     # shadcn/ui components
│   ├── sidebar.tsx
│   ├── data-table.tsx          # Bảng dữ liệu dùng chung
│   ├── confirm-dialog.tsx      # Dialog xác nhận xóa
│   └── entity-form.tsx         # Form CRUD dùng chung
├── lib/
│   ├── api-client.ts           # HTTP client với JWT
│   ├── auth.ts                 # Auth module
│   ├── types.ts                # TypeScript interfaces
│   └── utils.ts
├── next.config.js
├── tailwind.config.ts
├── tsconfig.json
└── package.json
```

### Luồng xác thực

```mermaid
sequenceDiagram
    participant U as Người dùng
    participant App as Next.js App
    participant Auth as Auth Module
    participant API as API Gateway :8000

    Note over U,API: Đăng ký (Buyer App)
    U->>App: Nhập tên, email
    App->>Auth: register(name, email)
    Auth->>API: POST /api/customers/
    API-->>Auth: 201 + customer data
    Auth->>Auth: Lưu JWT vào localStorage
    Auth-->>App: Chuyển hướng trang chủ

    Note over U,API: Đăng nhập (Admin App)
    U->>App: Nhập email, mật khẩu, vai trò
    App->>Auth: login(email, password, role)
    Auth->>API: POST /api/staff/ hoặc /api/managers/
    API-->>Auth: 200 + user data + JWT
    Auth->>Auth: Lưu JWT + role vào localStorage
    Auth-->>App: Chuyển hướng Dashboard

    Note over U,API: Request có JWT
    App->>Auth: getToken()
    Auth-->>App: JWT token
    App->>API: GET /api/books/ (Authorization: Bearer <JWT>)
    API-->>App: 200 + data

    Note over U,API: Token hết hạn
    App->>API: GET /api/orders/ (Authorization: Bearer <expired>)
    API-->>App: 401 Unauthorized
    App->>Auth: clearToken()
    Auth-->>App: Chuyển hướng Login
```

## Thành phần và Giao diện

### API Client (`lib/api-client.ts`)

Module HTTP client dùng chung cho cả hai app:

```typescript
interface ApiClientConfig {
  baseUrl: string; // http://localhost:8000
}

interface ApiResponse<T> {
  data: T;
  status: number;
}

class ApiClient {
  constructor(config: ApiClientConfig);

  // Tự động gắn JWT token vào header Authorization
  get<T>(path: string): Promise<ApiResponse<T>>;
  post<T>(path: string, body: unknown): Promise<ApiResponse<T>>;
  put<T>(path: string, body: unknown): Promise<ApiResponse<T>>;
  delete(path: string): Promise<void>;
}
```

Xử lý lỗi:
- 401 → Xóa token, chuyển hướng login
- 404 → Throw `NotFoundError`
- 500 / network error → Throw `ServerError`

### Auth Module (`lib/auth.ts`)

```typescript
interface AuthUser {
  id: number;
  name: string;
  email: string;
  role?: 'staff' | 'manager'; // Chỉ Admin App
}

// Buyer App
function register(name: string, email: string): Promise<AuthUser>;
function loginCustomer(email: string): Promise<AuthUser>;

// Admin App
function loginAdmin(email: string, password: string, role: 'staff' | 'manager'): Promise<AuthUser>;

// Chung
function getToken(): string | null;
function setToken(token: string): void;
function clearToken(): void;
function getUser(): AuthUser | null;
function isAuthenticated(): boolean;
```

### Buyer App Components

| Component | Props | Mô tả |
|---|---|---|
| `Header` | `user?: AuthUser` | Header với logo, nav links, user info |
| `Footer` | — | Footer cố định |
| `BookCard` | `book: Book` | Card hiển thị sách trong grid |
| `BookGrid` | `books: Book[]` | Grid responsive hiển thị danh sách sách |
| `CartItem` | `item: CartItemType, onUpdate, onRemove` | Một dòng sản phẩm trong giỏ hàng |
| `ReviewForm` | `bookId: number, onSubmit` | Form đánh giá (1-5 sao + comment) |
| `ReviewList` | `reviews: Review[]` | Danh sách đánh giá |
| `RecommendationList` | `books: Book[]` | Carousel/danh sách ngang sách gợi ý |
| `OrderCard` | `order: Order` | Card hiển thị tóm tắt đơn hàng |

### Admin App Components

| Component | Props | Mô tả |
|---|---|---|
| `Sidebar` | `user: AuthUser, currentPath: string` | Sidebar điều hướng với icon Lucide |
| `DataTable<T>` | `columns, data, onEdit?, onDelete?` | Bảng dữ liệu dùng chung |
| `ConfirmDialog` | `title, message, onConfirm, onCancel` | Dialog xác nhận xóa |
| `EntityForm<T>` | `fields, initialData?, onSubmit, errors?` | Form CRUD dùng chung |

## Mô hình Dữ liệu

### TypeScript Interfaces (dùng chung)

```typescript
// Sách
interface Book {
  id: number;
  title: string;
  author: string;
  price: number;
  stock: number;
  catalog_id?: number;
}

// Khách hàng
interface Customer {
  id: number;
  name: string;
  email: string;
  created_at: string;
}

// Nhân viên
interface Staff {
  id: number;
  name: string;
  email: string;
  role: string;
}

// Quản lý
interface Manager {
  id: number;
  name: string;
  email: string;
  role: string;
}

// Danh mục
interface Catalog {
  id: number;
  name: string;
  description: string;
}

// Giỏ hàng
interface Cart {
  id: number;
  customer_id: number;
  items: CartItem[];
  created_at: string;
}

interface CartItem {
  id: number;
  book_id: number;
  quantity: number;
  book?: Book; // Enriched client-side
}

// Đơn hàng
interface Order {
  id: number;
  customer_id: number;
  payment_method: string;
  shipping_method: string;
  status: 'Pending' | 'Confirmed' | 'Failed';
  total_amount: number;
  created_at: string;
}

// Thanh toán
interface Payment {
  id: number;
  order_id: number;
  amount: number;
  status: 'Pending' | 'Completed' | 'Failed';
  created_at: string;
}

// Vận chuyển
interface Shipment {
  id: number;
  order_id: number;
  shipping_method: string;
  status: 'Pending' | 'Shipped' | 'Delivered';
  created_at: string;
}

// Đánh giá
interface Review {
  id: number;
  book_id: number;
  customer_id: number;
  rating: number; // 1-5
  comment: string;
  created_at: string;
}

// Gợi ý
interface Recommendation {
  customer_id: number;
  book_ids: number[];
}
```

### Trạng thái Client-side

```typescript
// Auth state (localStorage)
interface AuthState {
  token: string | null;
  user: AuthUser | null;
}

// Cart state (derived from API)
interface CartState {
  items: CartItem[];
  totalAmount: number;
  loading: boolean;
  error: string | null;
}
```


## Thuộc tính Đúng đắn (Correctness Properties)

*Một thuộc tính (property) là một đặc điểm hoặc hành vi phải luôn đúng trong mọi lần thực thi hợp lệ của hệ thống — về bản chất, đó là một phát biểu hình thức về những gì hệ thống phải làm. Các thuộc tính đóng vai trò cầu nối giữa đặc tả dễ đọc cho con người và đảm bảo tính đúng đắn có thể kiểm chứng bằng máy.*

### Property 1: API Client gửi đúng request cho mọi thao tác CRUD

*Cho mọi* entity type (book, catalog, staff, manager, customer, order, cart-item, review) và thao tác CRUD (create, read, update, delete) với dữ liệu hợp lệ, API Client phải gửi đúng HTTP method (POST/GET/PUT/DELETE) tới đúng endpoint (`/api/{resource}/` hoặc `/api/{resource}/{id}/`) với đúng payload.

**Validates: Requirements 2.2, 4.1, 4.3, 4.4, 5.3, 7.2, 10.3, 10.5, 11.3, 11.5, 12.3, 12.5, 13.3, 13.5**

### Property 2: Auth token round-trip — lưu và đọc lại

*Cho mọi* JWT token hợp lệ trả về từ API Gateway sau khi đăng ký hoặc đăng nhập thành công, gọi `setToken(token)` rồi `getToken()` phải trả về cùng token đó, và `isAuthenticated()` phải trả về `true`.

**Validates: Requirements 2.3, 2.5, 9.4**

### Property 3: Token không hợp lệ bị xóa

*Cho mọi* JWT token không hợp lệ (expired, malformed, chuỗi rỗng), khi API Gateway trả về 401, Auth Module phải xóa token khỏi localStorage và `isAuthenticated()` phải trả về `false`.

**Validates: Requirements 2.6, 18.2**

### Property 4: Route protection — chặn truy cập khi chưa đăng nhập

*Cho mọi* protected route trong Buyer App (cart, checkout, orders) và mọi route trong Admin App (trừ login), khi người dùng chưa đăng nhập (không có token), hệ thống phải chuyển hướng tới trang đăng nhập.

**Validates: Requirements 2.7, 9.6**

### Property 5: Render entity data hiển thị đầy đủ trường bắt buộc

*Cho mọi* entity data (Book, Order, Review, Staff, Manager, Catalog, Customer) được trả về từ API, khi render thành bảng hoặc grid, output phải chứa tất cả các trường bắt buộc tương ứng (ví dụ: Book phải có title, author, price; Order phải có id, status, total_amount, created_at).

**Validates: Requirements 3.1, 4.2, 6.1, 8.2, 10.1, 11.1, 12.1, 13.1, 14.1, 15.1, 16.1**

### Property 6: Tính toán tổng tiền giỏ hàng

*Cho mọi* danh sách CartItem với price và quantity, tổng tiền hiển thị trên Cart_Page phải bằng tổng của (price × quantity) cho mỗi item.

**Validates: Requirements 4.6**

### Property 7: Sắp xếp đơn hàng theo thời gian giảm dần

*Cho mọi* danh sách đơn hàng, sau khi sắp xếp để hiển thị, mỗi đơn hàng phải có `created_at` lớn hơn hoặc bằng đơn hàng tiếp theo trong danh sách.

**Validates: Requirements 6.3, 15.4**

### Property 8: Validation rating phía client

*Cho mọi* số nguyên ngoài phạm vi 1-5 (bao gồm 0, số âm, số > 5), hàm validation rating phải trả về lỗi và không cho phép gửi request tới API.

**Validates: Requirements 7.4**

### Property 9: Admin login routing theo vai trò

*Cho mọi* lựa chọn vai trò (Staff hoặc Manager), Auth Module phải gửi request xác thực tới đúng endpoint: `/api/staff/` cho Staff và `/api/managers/` cho Manager.

**Validates: Requirements 9.2, 9.3**

### Property 10: JWT token được gắn vào mọi API request

*Cho mọi* request path bắt đầu bằng `/api/` và token tồn tại trong localStorage, API Client phải gắn header `Authorization: Bearer <token>` vào request.

**Validates: Requirements 18.5**

### Property 11: Validation error hiển thị đúng trường

*Cho mọi* API response chứa validation errors dạng `{"field_name": ["error message"]}`, form phải hiển thị thông báo lỗi bên cạnh trường tương ứng.

**Validates: Requirements 10.7**

### Property 12: Hiển thị thông tin người dùng khi đã đăng nhập

*Cho mọi* AuthUser đã đăng nhập, Buyer App header phải chứa tên người dùng, và Admin App sidebar phải chứa tên và vai trò người dùng.

**Validates: Requirements 17.3, 17.4**

## Xử lý Lỗi

### Chiến lược xử lý lỗi theo HTTP status

| HTTP Status | Hành vi | Áp dụng |
|---|---|---|
| 401 Unauthorized | Xóa JWT token, chuyển hướng tới trang đăng nhập | Cả hai app |
| 404 Not Found | Hiển thị trang "Không tìm thấy" với nút quay lại | Cả hai app |
| 400 Bad Request | Hiển thị lỗi validation bên cạnh trường tương ứng trong form | Admin App forms |
| 500 Internal Server Error | Hiển thị thông báo lỗi thân thiện với nút "Thử lại" | Cả hai app |
| Network Error | Hiển thị thông báo "Không thể kết nối tới server" với nút "Thử lại" | Cả hai app |

### Xử lý lỗi trong API Client

```typescript
// lib/api-client.ts
class ApiError extends Error {
  constructor(public status: number, public data: unknown) {
    super(`API Error: ${status}`);
  }
}

// Interceptor xử lý 401 tự động
async function handleResponse(response: Response): Promise<unknown> {
  if (response.status === 401) {
    clearToken();
    window.location.href = '/login';
    throw new ApiError(401, { detail: 'Unauthorized' });
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new ApiError(response.status, data);
  }
  return response.json();
}
```

### Xử lý edge cases

- **Giỏ hàng trống**: Hiển thị thông báo và nút chuyển tới trang sách (Req 4.5)
- **Danh sách gợi ý rỗng**: Ẩn phần gợi ý thay vì hiển thị danh sách trống (Req 8.3)
- **Email trùng lặp**: Hiển thị thông báo cụ thể "Email đã tồn tại" (Req 12.7)
- **Lỗi tạo đơn hàng**: Hiển thị thông báo lỗi và cho phép thử lại (Req 5.5)

## Chiến lược Kiểm thử

### Phương pháp kiểm thử kép

Hệ thống sử dụng cả unit tests và property-based tests để đảm bảo coverage toàn diện.

### Unit Tests

Unit tests kiểm tra các ví dụ cụ thể, edge cases, và integration points:

- **Ví dụ cụ thể**: Form đăng ký có đúng trường (Req 2.1), form đăng nhập Admin có lựa chọn vai trò (Req 9.1), trang checkout hiển thị form thanh toán/vận chuyển (Req 5.2), danh sách khách hàng ở chế độ chỉ đọc (Req 14.2)
- **Edge cases**: Giỏ hàng trống hiển thị thông báo (Req 4.5), gợi ý rỗng bị ẩn (Req 8.3), lỗi email trùng lặp (Req 12.7), lỗi 500/network hiển thị retry (Req 18.3), lỗi 404 hiển thị not found (Req 18.4), lỗi xác thực Admin (Req 9.5), lỗi tải sách hiển thị retry (Req 3.5), lỗi tạo đơn hàng (Req 5.5)
- **UI interactions**: Click sách chuyển tới detail page (Req 3.2), click đơn hàng hiển thị chi tiết (Req 6.2, 15.2), dialog xác nhận xóa (Req 10.6, 11.6, 12.6, 13.6, 16.2), đánh giá cập nhật không reload (Req 7.3)

### Property-Based Tests

Property-based tests kiểm tra các thuộc tính phổ quát trên nhiều input ngẫu nhiên. Mỗi property test:
- Chạy tối thiểu 100 iterations
- Tham chiếu tới property trong design document
- Sử dụng thư viện **fast-check** cho TypeScript/JavaScript

**Thư viện**: [fast-check](https://github.com/dubzzz/fast-check) — thư viện property-based testing cho TypeScript/JavaScript.

**Tag format**: Mỗi test được gắn comment:
```typescript
// Feature: bookstore-frontend, Property {number}: {property_text}
```

**Bảng ánh xạ property tests**:

| Property | Mô tả Test |
|---|---|
| Property 1 | Generate random entity data và CRUD operations, verify đúng HTTP method + endpoint + payload |
| Property 2 | Generate random JWT tokens, gọi setToken rồi getToken, verify round-trip |
| Property 3 | Generate random invalid tokens, simulate 401 response, verify token bị xóa |
| Property 4 | Generate random protected routes, verify redirect khi chưa đăng nhập |
| Property 5 | Generate random entity data, render thành table/grid, verify chứa đủ trường bắt buộc |
| Property 6 | Generate random cart items với price và quantity, verify tổng tiền = sum(price × quantity) |
| Property 7 | Generate random danh sách orders với created_at, verify sắp xếp giảm dần |
| Property 8 | Generate random integers ngoài 1-5, verify validation reject |
| Property 9 | Generate random role selections (Staff/Manager), verify đúng endpoint |
| Property 10 | Generate random API paths và tokens, verify Authorization header được gắn |
| Property 11 | Generate random validation error responses, verify lỗi hiển thị đúng trường |
| Property 12 | Generate random AuthUser data, verify header/sidebar chứa tên và vai trò |

Mỗi correctness property được implement bởi MỘT property-based test duy nhất. Unit tests bổ sung bằng cách cover các edge cases và ví dụ cụ thể liệt kê ở trên.
