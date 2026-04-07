"""
Seed data script for BookStore Microservices.
Run after all services are up: python seed_data.py
"""
import requests, sys, time

BASE = "http://localhost"

SERVICES = {
    "catalog":  f"{BASE}:8006",
    "book":     f"{BASE}:8002",
    "customer": f"{BASE}:8001",
    "staff":    f"{BASE}:8004",
    "manager":  f"{BASE}:8005",
}

def post(url, data):
    r = requests.post(url, json=data, timeout=5)
    if r.status_code in (200, 201):
        print(f"  ✓ {url}")
        return r.json()
    else:
        print(f"  ✗ {url} → {r.status_code}: {r.text[:100]}")
        return None

def wait_for_services():
    print("Waiting for services...")
    for name, url in SERVICES.items():
        for i in range(10):
            try:
                requests.get(url, timeout=2)
                print(f"  ✓ {name} ready")
                break
            except Exception:
                if i == 9:
                    print(f"  ✗ {name} not reachable at {url}")
                    sys.exit(1)
                time.sleep(2)

def seed():
    wait_for_services()

    # 1. Catalogs
    print("\n--- Catalogs ---")
    catalogs = [
        {"name": "Fiction", "description": "Novels and fiction books"},
        {"name": "Science", "description": "Science and technology books"},
        {"name": "History", "description": "Historical books"},
        {"name": "Programming", "description": "Software development books"},
        {"name": "Business", "description": "Business and management books"},
    ]
    for c in catalogs:
        post(f"{SERVICES['catalog']}/catalogs/", c)

    # 2. Books
    print("\n--- Books ---")
    books = [
        {"title": "The Great Gatsby", "author": "F. Scott Fitzgerald", "price": 12.99, "stock": 50, "catalog_id": 1,
         "image_url": "https://covers.openlibrary.org/b/isbn/9780743273565-L.jpg"},
        {"title": "1984", "author": "George Orwell", "price": 14.99, "stock": 30, "catalog_id": 1,
         "image_url": "https://covers.openlibrary.org/b/isbn/9780451524935-L.jpg"},
        {"title": "A Brief History of Time", "author": "Stephen Hawking", "price": 18.50, "stock": 25, "catalog_id": 2,
         "image_url": "https://covers.openlibrary.org/b/isbn/9780553380163-L.jpg"},
        {"title": "Clean Code", "author": "Robert C. Martin", "price": 35.00, "stock": 40, "catalog_id": 4,
         "image_url": "https://covers.openlibrary.org/b/isbn/9780132350884-L.jpg"},
        {"title": "Design Patterns", "author": "Gang of Four", "price": 42.00, "stock": 20, "catalog_id": 4,
         "image_url": "https://covers.openlibrary.org/b/isbn/9780201633610-L.jpg"},
        {"title": "The Lean Startup", "author": "Eric Ries", "price": 22.00, "stock": 35, "catalog_id": 5,
         "image_url": "https://covers.openlibrary.org/b/isbn/9780307887894-L.jpg"},
        {"title": "Sapiens", "author": "Yuval Noah Harari", "price": 16.99, "stock": 45, "catalog_id": 3,
         "image_url": "https://covers.openlibrary.org/b/isbn/9780062316097-L.jpg"},
        {"title": "To Kill a Mockingbird", "author": "Harper Lee", "price": 11.50, "stock": 60, "catalog_id": 1,
         "image_url": "https://covers.openlibrary.org/b/isbn/9780061120084-L.jpg"},
        {"title": "Python Crash Course", "author": "Eric Matthes", "price": 29.99, "stock": 30, "catalog_id": 4,
         "image_url": "https://covers.openlibrary.org/b/isbn/9781593279288-L.jpg"},
        {"title": "The Art of War", "author": "Sun Tzu", "price": 9.99, "stock": 100, "catalog_id": 3,
         "image_url": "https://covers.openlibrary.org/b/isbn/9781599869773-L.jpg"},
    ]
    for b in books:
        post(f"{SERVICES['book']}/books/", b)

    # 3. Customers (auto-creates cart via customer-service)
    print("\n--- Customers ---")
    customers = [
        {"name": "Alice Nguyen", "email": "alice@example.com"},
        {"name": "Bob Tran", "email": "bob@example.com"},
        {"name": "Charlie Le", "email": "charlie@example.com"},
    ]
    for c in customers:
        post(f"{SERVICES['customer']}/customers/", c)

    # 4. Staff
    print("\n--- Staff ---")
    staff = [
        {"name": "Staff One", "email": "staff1@example.com", "role": "Sales"},
        {"name": "Staff Two", "email": "staff2@example.com", "role": "Warehouse"},
    ]
    for s in staff:
        post(f"{SERVICES['staff']}/staff/", s)

    # 5. Managers
    print("\n--- Managers ---")
    managers = [
        {"name": "Manager One", "email": "manager1@example.com", "role": "Store Manager"},
        {"name": "Manager Two", "email": "manager2@example.com", "role": "Regional Manager"},
    ]
    for m in managers:
        post(f"{SERVICES['manager']}/managers/", m)

    print("\n✅ Seed data complete!")

if __name__ == "__main__":
    seed()
