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

def get_low_stock_items(threshold=10):
    """在庫が指定数以下の商品を取得"""
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT p.product_name, i.quantity, i.product_id
        FROM products p
        JOIN inventory i ON p.id = i.product_id
        WHERE i.quantity < ?
    ''', (threshold,))
    low_items = cursor.fetchall()
    conn.close()
    return [dict(item) for item in low_items]

def add_user(username, password, email):
    """ユーザーを追加"""
    from werkzeug.security import generate_password_hash
    
    conn = create_connection()
    cursor = conn.cursor()
    try:
        hashed_password = generate_password_hash(password)
        cursor.execute('''
            INSERT INTO users (username, password, email)
            VALUES (?, ?, ?)
        ''', (username, hashed_password, email))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_user(username):
    """ユーザーを取得"""
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def verify_password(stored_password, provided_password):
    """パスワードを検証"""
    from werkzeug.security import check_password_hash
    return check_password_hash(stored_password, provided_password)

# ================== 売上管理 ==================

def add_sales_record(product_id, quantity_sold):
    """販売記録を追加（販売価格は products テーブルから自動取得）"""
    conn = create_connection()
    cursor = conn.cursor()
    
    # sales テーブルがなければ作成
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            quantity_sold INTEGER NOT NULL,
            sale_price REAL NOT NULL,
            total_sale REAL NOT NULL,
            sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    conn.commit()
    
    try:
        # products テーブルから sale_price を取得
        cursor.execute('SELECT sale_price FROM products WHERE id = ?', (product_id,))
        result = cursor.fetchone()
        
        if not result or result['sale_price'] is None or result['sale_price'] == 0:
            print(f"⚠️ 警告：商品ID={product_id}の販売価格が設定されていません")
            return False
        
        sale_price = result['sale_price']
        total_sale = quantity_sold * sale_price
        
        cursor.execute('''
            INSERT INTO sales (product_id, quantity_sold, sale_price, total_sale)
            VALUES (?, ?, ?, ?)
        ''', (product_id, quantity_sold, sale_price, total_sale))
        conn.commit()
        print(f"✅ 販売記録が追加されました（商品ID: {product_id}, 数量: {quantity_sold}, 価格: ¥{sale_price}）")
        return True
    except Exception as e:
        print(f"❌ エラー: {e}")
        return False
    finally:
        conn.close()

def get_sales_summary():
    """売上集計（詳細版）- すべての商品を表示"""
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT 
            p.id,
            p.product_name,
            p.unit_price,
            p.sale_price,
            COALESCE(SUM(s.quantity_sold), 0) as total_quantity,
            COALESCE(SUM(s.total_sale), 0) as total_revenue,
            COALESCE(SUM(s.quantity_sold * p.unit_price), 0) as total_cost,
            COALESCE(SUM(s.total_sale), 0) - COALESCE(SUM(s.quantity_sold * p.unit_price), 0) as profit,
            CASE 
                WHEN COALESCE(SUM(s.total_sale), 0) = 0 THEN 0
                ELSE ROUND((COALESCE(SUM(s.total_sale), 0) - COALESCE(SUM(s.quantity_sold * p.unit_price), 0)) / COALESCE(SUM(s.total_sale), 0) * 100, 2)
            END as profit_rate
        FROM products p
        LEFT JOIN sales s ON p.id = s.product_id
        GROUP BY p.id, p.sale_price
        ORDER BY total_revenue DESC
    ''')
    results = cursor.fetchall()
    conn.close()
    return [dict(row) for row in results]

def get_sales_by_period(period='month'):
    """期間別売上集計"""
    from datetime import datetime, timedelta
    
    conn = create_connection()
    cursor = conn.cursor()
    
    if period == 'day':
        # 日別集計
        cursor.execute('''
            SELECT 
                DATE(sale_date) as period,
                SUM(quantity_sold) as total_quantity,
                SUM(total_sale) as total_revenue,
                COUNT(DISTINCT product_id) as product_count
            FROM sales
            GROUP BY DATE(sale_date)
            ORDER BY period DESC
            LIMIT 30
        ''')
    elif period == 'week':
        # 週別集計
        cursor.execute('''
            SELECT 
                strftime('%Y-W%W', sale_date) as period,
                SUM(quantity_sold) as total_quantity,
                SUM(total_sale) as total_revenue,
                COUNT(DISTINCT product_id) as product_count
            FROM sales
            GROUP BY strftime('%Y-W%W', sale_date)
            ORDER BY period DESC
            LIMIT 12
        ''')
    else:  # month
        # 月別集計
        cursor.execute('''
            SELECT 
                strftime('%Y-%m', sale_date) as period,
                SUM(quantity_sold) as total_quantity,
                SUM(total_sale) as total_revenue,
                COUNT(DISTINCT product_id) as product_count
            FROM sales
            GROUP BY strftime('%Y-%m', sale_date)
            ORDER BY period DESC
            LIMIT 12
        ''')
    
    results = cursor.fetchall()
    conn.close()
    return [dict(row) for row in results]

def get_total_sales_stats():
    """全体売上統計"""
    conn = create_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            COUNT(DISTINCT p.id) as unique_products,
            COALESCE(SUM(s.quantity_sold), 0) as total_items_sold,
            COALESCE(SUM(s.total_sale), 0) as total_revenue,
            CASE 
                WHEN COUNT(s.id) = 0 THEN 0
                ELSE ROUND(AVG(s.sale_price), 2)
            END as avg_sale_price,
            COALESCE(MAX(s.total_sale), 0) as max_sale
        FROM products p
        LEFT JOIN sales s ON p.id = s.product_id
    ''')
    
    result = cursor.fetchone()
    conn.close()
    return dict(result) if result else None

if __name__ == "__main__":
    initialize_database()
def update_product_sale_price(product_id, sale_price):
    """商品の販売価格を更新"""
    conn = create_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            UPDATE products 
            SET sale_price = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (sale_price, product_id))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def get_products_with_sale_price():
    """販売価格付きで全商品を取得"""
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT 
            p.id,
            p.product_name,
            p.unit_price,
            p.sale_price,
            p.category,
            i.quantity
        FROM products p
        LEFT JOIN inventory i ON p.id = i.product_id
        ORDER BY p.created_at DESC
    ''')
    products = cursor.fetchall()
    conn.close()
    return [dict(p) for p in products]