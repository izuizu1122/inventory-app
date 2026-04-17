import sqlite3

conn = sqlite3.connect('database/inventory.db')
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

cursor.execute('SELECT s.id, s.product_id, s.quantity_sold, s.sale_price, p.product_name FROM sales s LEFT JOIN products p ON s.product_id = p.id')
sales = cursor.fetchall()

print('=== sales テーブル ===')
for s in sales:
    print(f'ID: {s["id"]}, 商品ID: {s["product_id"]}, 商品名: {s["product_name"]}, 数量: {s["quantity_sold"]}, 価格: ¥{s["sale_price"]}')

conn.close()