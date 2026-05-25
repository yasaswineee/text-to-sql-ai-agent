import sqlite3
import random

def create_database():
    random.seed(42)
    conn = sqlite3.connect("store.db")
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()

    # Drop existing tables to start fresh
    cursor.execute("DROP TABLE IF EXISTS reviews")
    cursor.execute("DROP TABLE IF EXISTS orders")
    cursor.execute("DROP TABLE IF EXISTS products")
    cursor.execute("DROP TABLE IF EXISTS customers")
    cursor.execute("DROP TABLE IF EXISTS sellers")

    # Create customers table
    cursor.execute("""
        CREATE TABLE customers (
            id INTEGER PRIMARY KEY,
            name TEXT,
            email TEXT,
            city TEXT,
            spending REAL
        )
    """)

    # Create sellers table
    cursor.execute("""
        CREATE TABLE sellers (
            id INTEGER PRIMARY KEY,
            name TEXT,
            email TEXT,
            city TEXT,
            rating REAL
        )
    """)

    # Create products table
    cursor.execute("""
        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            name TEXT,
            category TEXT,
            price REAL,
            stock INTEGER,
            seller_id INTEGER,
            FOREIGN KEY (seller_id) REFERENCES sellers(id)
        )
    """)

    # Create orders table
    cursor.execute("""
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            customer_id INTEGER,
            product_id INTEGER,
            quantity INTEGER,
            total REAL,
            FOREIGN KEY (customer_id) REFERENCES customers(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    # Create reviews table
    cursor.execute("""
        CREATE TABLE reviews (
            id INTEGER PRIMARY KEY,
            customer_id INTEGER,
            product_id INTEGER,
            rating REAL,
            comment TEXT,
            FOREIGN KEY (customer_id) REFERENCES customers(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    # 50 customers
    names = [
        "Alice", "Bob", "Charlie", "Diana", "Eve", "Frank", "Grace", "Henry",
        "Isla", "Jack", "Karen", "Liam", "Mia", "Noah", "Olivia", "Peter",
        "Quinn", "Rachel", "Sam", "Tina", "Uma", "Victor", "Wendy", "Xander",
        "Yara", "Zane", "Amy", "Brian", "Clara", "David", "Emma", "Felix",
        "Gina", "Harry", "Iris", "James", "Kate", "Leo", "Maya", "Nick",
        "Ora", "Paul", "Rita", "Steve", "Tara", "Uri", "Vera", "Will",
        "Xena", "Yusuf"
    ]
    cities = ["New York", "London", "Paris", "Tokyo", "Dubai", "Sydney", "Berlin", "Mumbai", "Singapore", "Toronto"]

    customers = []
    for i, name in enumerate(names, 1):
        email = f"{name.lower()}@gmail.com"
        city = random.choice(cities)
        spending = round(random.uniform(100, 5000), 2)
        customers.append((i, name, email, city, spending))
    cursor.executemany("INSERT INTO customers VALUES (?,?,?,?,?)", customers)

    # 10 sellers
    seller_names = [
        "TechMart", "FurniWorld", "StyleHub", "BookNest", "GadgetZone",
        "HomeDecor", "FashionPeak", "ElectroHub", "ReadMore", "ComfortLiving"
    ]
    sellers = []
    for i, name in enumerate(seller_names, 1):
        email = f"{name.lower()}@store.com"
        city = random.choice(cities)
        rating = round(random.uniform(3.0, 5.0), 1)
        sellers.append((i, name, email, city, rating))
    cursor.executemany("INSERT INTO sellers VALUES (?,?,?,?,?)", sellers)

    # 20 products
    products = [
        (1, "Laptop", "Electronics", 999.99, 50, 1),
        (2, "Phone", "Electronics", 599.99, 100, 1),
        (3, "Tablet", "Electronics", 449.99, 75, 8),
        (4, "Smartwatch", "Electronics", 299.99, 120, 5),
        (5, "Headphones", "Electronics", 149.99, 200, 5),
        (6, "Camera", "Electronics", 799.99, 30, 8),
        (7, "Monitor", "Electronics", 399.99, 45, 1),
        (8, "Keyboard", "Electronics", 99.99, 150, 5),
        (9, "Desk", "Furniture", 299.99, 30, 2),
        (10, "Chair", "Furniture", 199.99, 75, 2),
        (11, "Bookshelf", "Furniture", 149.99, 40, 6),
        (12, "Sofa", "Furniture", 899.99, 20, 10),
        (13, "Bed Frame", "Furniture", 499.99, 25, 10),
        (14, "Coffee Table", "Furniture", 249.99, 35, 6),
        (15, "T-Shirt", "Clothing", 29.99, 300, 3),
        (16, "Jeans", "Clothing", 59.99, 250, 3),
        (17, "Jacket", "Clothing", 89.99, 150, 7),
        (18, "Shoes", "Clothing", 79.99, 200, 7),
        (19, "Python Programming Book", "Books", 49.99, 100, 9),
        (20, "Data Science Book", "Books", 44.99, 80, 4),
    ]
    cursor.executemany("INSERT INTO products VALUES (?,?,?,?,?,?)", products)

    # 100 orders
    orders = []
    for i in range(1, 101):
        customer_id = random.randint(1, 50)
        product_id = random.randint(1, 20)
        quantity = random.randint(1, 5)
        price = products[product_id - 1][3]
        total = round(price * quantity, 2)
        orders.append((i, customer_id, product_id, quantity, total))
    cursor.executemany("INSERT INTO orders VALUES (?,?,?,?,?)", orders)

    # 100 reviews
    comments = [
        "Excellent product!", "Very satisfied!", "Good value for money.",
        "Highly recommended!", "Works perfectly.", "Great quality!",
        "Fast delivery!", "Exactly as described.", "Love it!",
        "Could be better.", "Average product.", "Not bad overall.",
        "Disappointed with quality.", "Amazing purchase!", "Will buy again!"
    ]
    reviews = []
    for i in range(1, 101):
        customer_id = random.randint(1, 50)
        product_id = random.randint(1, 20)
        rating = round(random.uniform(1.0, 5.0), 1)
        comment = random.choice(comments)
        reviews.append((i, customer_id, product_id, rating, comment))
    cursor.executemany("INSERT INTO reviews VALUES (?,?,?,?,?)", reviews)

    conn.commit()
    conn.close()
    print("Database created with 50 customers, 10 sellers, 20 products, 100 orders, 100 reviews!")

if __name__ == "__main__":
    create_database()
