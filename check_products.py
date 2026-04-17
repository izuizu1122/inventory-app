import sqlite3

conn = sqlite3.connect('database/inventory.db')
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

cursor.execute('SELECT id, product_name, unit_price, sale_price FROM products')
products = cursor.fetchall()

print('=== products テーブル ===')
for p in products:
    print(f'ID: {p["id"]}, 商品名: {p["product_name"]}, 原価: {p["unit_price"]}, 販売価格: {p["sale_price"]}')

conn.close()