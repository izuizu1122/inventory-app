from flask import Flask, render_template, request, redirect, url_for
from database.db import (
    add_product,
    get_all_products,
    get_product,
    update_product,
    delete_product,
    add_inventory,
    get_all_inventory,
    update_inventory_quantity
)

app = Flask(__name__)

@app.route('/')
def index():
    products = get_all_products()
    inventory = get_all_inventory()
    
    total_products = len(products)
    total_inventory_items = sum(item['quantity'] for item in inventory) if inventory else 0
    total_inventory_value = sum(item['unit_price'] * item['quantity'] for item in inventory) if inventory else 0
    
    return render_template(
        'index.html',
        total_products=total_products,
        total_inventory_items=total_inventory_items,
        total_inventory_value=int(total_inventory_value),
        recent_products=products[:5],
        recent_inventory=inventory[:5]
    )

@app.route('/products')
def products():
    all_products = get_all_products()
    return render_template('products.html', products=all_products)

@app.route('/add-product', methods=['GET', 'POST'])
def add_product_page():
    if request.method == 'POST':
        name = request.form.get('product_name')
        cat = request.form.get('category')
        price = request.form.get('unit_price')
        desc = request.form.get('description', '')
        
        try:
            pid = add_product(name, cat, float(price), desc)
            if pid:
                add_inventory(pid, 0, '')
                return redirect(url_for('products'))
        except:
            pass
    
    return render_template('add_product.html')

@app.route('/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    product = get_product(product_id)
    if not product:
        return redirect(url_for('products'))
    
    if request.method == 'POST':
        update_product(
            product_id,
            request.form.get('product_name'),
            request.form.get('category'),
            float(request.form.get('unit_price')),
            request.form.get('description')
        )
        return redirect(url_for('products'))
    
    return render_template('edit_product.html', product=product)

@app.route('/delete/<int:product_id>', methods=['POST'])
def delete_prod(product_id):
    delete_product(product_id)
    return redirect(url_for('products'))

@app.route('/inventory')
def inventory():
    items = get_all_inventory()
    return render_template('inventory.html', inventory_items=items)

@app.route('/update-qty/<int:product_id>', methods=['POST'])
def update_qty(product_id):
    qty = int(request.form.get('quantity', 0))
    update_inventory_quantity(product_id, qty)
    return redirect(url_for('inventory'))

if __name__ == '__main__':
    app.run(debug=True, host='localhost', port=5000)