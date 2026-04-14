import sqlite3
from datetime import datetime

def create_connection():
    conn = sqlite3.connect('database/inventory.db')
    conn.row_factory = sqlite3.Row
    return conn

def create_users_table():
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    print("✓ usersテーブルが作成されました")
    conn.close()

def create_products_table():
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            description TEXT,
            category TEXT NOT NULL,
            unit_price REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    print("✓ productsテーブルが作成されました")
    conn.close()

def create_inventory_table():
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            warehouse_location TEXT,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    conn.commit()
    print("✓ inventoryテーブルが作成されました")
    conn.close()

def initialize_database():
    print("📊 データベースを初期化しています...\n")
    create_users_table()
    create_products_table()
    create_inventory_table()
    print("\n✅ すべてのテーブルが正常に作成されました！")

def add_product(product_name, category, unit_price, description=""):
    conn = create_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO products (product_name, category, unit_price, description)
            VALUES (?, ?, ?, ?)
        ''', (product_name, category, unit_price, description))
        conn.commit()
        product_id = cursor.lastrowid
        return product_id
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def get_all_products():
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products ORDER BY created_at DESC')
    products = cursor.fetchall()
    conn.close()
    return [dict(p) for p in products]

def get_product(product_id):
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products WHERE id = ?', (product_id,))
    product = cursor.fetchone()
    conn.close()
    return dict(product) if product else None

def update_product(product_id, product_name=None, category=None, unit_price=None, description=None):
    conn = create_connection()
    cursor = conn.cursor()
    
    updates = []
    params = []
    
    if product_name:
        updates.append("product_name = ?")
        params.append(product_name)
    if category:
        updates.append("category = ?")
        params.append(category)
    if unit_price is not None:
        updates.append("unit_price = ?")
        params.append(unit_price)
    if description is not None:
        updates.append("description = ?")
        params.append(description)
    
    if not updates:
        return False
    
    updates.append("updated_at = CURRENT_TIMESTAMP")
    params.append(product_id)
    
    query = f"UPDATE products SET {', '.join(updates)} WHERE id = ?"
    
    try:
        cursor.execute(query, params)
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def delete_product(product_id):
    conn = create_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM inventory WHERE product_id = ?', (product_id,))
        cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def add_inventory(product_id, quantity, warehouse_location=""):
    conn = create_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO inventory (product_id, quantity, warehouse_location)
            VALUES (?, ?, ?)
        ''', (product_id, quantity, warehouse_location))
        conn.commit()
        inventory_id = cursor.lastrowid
        return inventory_id
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def get_all_inventory():
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT i.*, p.product_name, p.unit_price, p.category
        FROM inventory i
        JOIN products p ON i.product_id = p.id
        ORDER BY p.product_name
    ''')
    inventory = cursor.fetchall()
    conn.close()
    return [dict(inv) for inv in inventory]

def update_inventory_quantity(product_id, quantity):
    conn = create_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            UPDATE inventory 
            SET quantity = ?, last_updated = CURRENT_TIMESTAMP
            WHERE product_id = ?
        ''', (quantity, product_id))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    initialize_database()