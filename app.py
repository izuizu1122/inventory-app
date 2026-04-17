from flask import Flask, render_template, request, redirect, url_for, session
from database.db import (
    add_product,
    get_all_products,
    get_product,
    update_product,
    delete_product,
    add_inventory,
    get_all_inventory,
    update_inventory_quantity,
    get_low_stock_items,
    add_user,
    get_user
)

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this'

# ================== ヘルパー関数 ==================

def verify_password(stored_password, provided_password):
    """パスワードを検証"""
    from werkzeug.security import check_password_hash
    return check_password_hash(stored_password, provided_password)

def login_required(f):
    """ログイン必須デコレーター"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ================== 認証ルート ==================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """ログインページ"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = get_user(username)
        
        if user and verify_password(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error='ユーザー名またはパスワードが間違っています')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """ユーザー登録ページ"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        email = request.form.get('email')
        
        if add_user(username, password, email):
            return redirect(url_for('login'))
        else:
            return render_template('register.html', error='ユーザー名またはメールが既に登録されています')
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    """ログアウト"""
    session.clear()
    return redirect(url_for('login'))

# ================== ホーム ==================

@app.route('/')
@login_required
def index():
    products = get_all_products()
    inventory = get_all_inventory()
    low_stock_items = get_low_stock_items(10)
    
    total_products = len(products)
    total_inventory_items = sum(item['quantity'] for item in inventory) if inventory else 0
    total_inventory_value = sum(item['unit_price'] * item['quantity'] for item in inventory) if inventory else 0
    
    return render_template(
        'index.html',
        total_products=total_products,
        total_inventory_items=total_inventory_items,
        total_inventory_value=int(total_inventory_value),
        recent_products=products[:5],
        recent_inventory=inventory[:5],
        low_stock_items=low_stock_items,
        username=session.get('username')
    )

# ================== 商品管理 ==================

@app.route('/products')
@login_required
def products():
    all_products = get_all_products()
    return render_template('products.html', products=all_products, username=session.get('username'))

@app.route('/add-product', methods=['GET', 'POST'])
@login_required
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
    
    return render_template('add_product.html', username=session.get('username'))

@app.route('/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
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
    
    return render_template('edit_product.html', product=product, username=session.get('username'))

@app.route('/delete/<int:product_id>', methods=['POST'])
@login_required
def delete_prod(product_id):
    delete_product(product_id)
    return redirect(url_for('products'))

# ================== 在庫管理 ==================

@app.route('/inventory')
@login_required
def inventory():
    items = get_all_inventory()
    return render_template('inventory.html', inventory_items=items, username=session.get('username'))

@app.route('/update-qty/<int:product_id>', methods=['POST'])
@login_required
def update_qty(product_id):
    qty = int(request.form.get('quantity', 0))
    update_inventory_quantity(product_id, qty)
    return redirect(url_for('inventory'))

# ================== 在庫不足 ==================

@app.route('/low-stock')
@login_required
def low_stock():
    low_items = get_low_stock_items(10)
    return render_template('low_stock.html', low_items=low_items, username=session.get('username'))

# ================== 売上管理 ==================

@app.route('/sales')
@login_required
def sales():
    """売上集計ページ"""
    from database.db import get_sales_summary, get_total_sales_stats
    
    sales_summary = get_sales_summary()
    stats = get_total_sales_stats()
    
    return render_template(
        'sales.html',
        sales_summary=sales_summary,
        stats=stats,
        username=session.get('username')
    )

@app.route('/sales-period')
@login_required
def sales_period():
    """期間別売上集計ページ"""
    from database.db import get_sales_by_period, get_total_sales_stats
    
    period = request.args.get('period', 'month')  # day, week, month
    sales_by_period = get_sales_by_period(period)
    stats = get_total_sales_stats()
    
    return render_template(
        'sales_period.html',
        sales_by_period=sales_by_period,
        period=period,
        stats=stats,
        username=session.get('username')
    )
# ================== 販売価格管理 ==================

@app.route('/sales-price')
@login_required
def sales_price():
    """販売価格設定ページ"""
    from database.db import get_products_with_sale_price
    products = get_products_with_sale_price()
    return render_template('sales_price.html', products=products, username=session.get('username'))

@app.route('/update-sale-price/<int:product_id>', methods=['POST'])
@login_required
def update_sale_price(product_id):
    """販売価格を更新"""
    from database.db import update_product_sale_price
    sale_price = float(request.form.get('sale_price', 0))
    update_product_sale_price(product_id, sale_price)
    return redirect(url_for('sales_price'))
# ================== 販売数量登録 ==================

@app.route('/sales-input')
@login_required
def sales_input():
    """販売数量入力ページ"""
    from database.db import get_all_products
    products = get_all_products()
    return render_template('sales_input.html', products=products, username=session.get('username'))

@app.route('/register-sales', methods=['POST'])
@login_required
def register_sales():
    """販売数量を記録"""
    from database.db import add_sales_record
    
    product_id = int(request.form.get('product_id'))
    quantity = int(request.form.get('quantity'))
    
    if quantity > 0:
        add_sales_record(product_id, quantity)
        return redirect(url_for('sales_input'))
    
    return redirect(url_for('sales_input'))

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)