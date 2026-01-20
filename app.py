from flask import Flask, render_template, request, redirect, url_for, session, flash
from flaskext.mysql import MySQL
import os
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import pymysql
from werkzeug.security import generate_password_hash
from datetime import datetime


app = Flask(__name__)
app.secret_key = 'supersecretkey'  

mysql = MySQL()
app.config['MYSQL_DATABASE_USER'] = 'root'
app.config['MYSQL_DATABASE_PASSWORD'] = ''
app.config['MYSQL_DATABASE_DB'] = 'computerShop'
app.config['MYSQL_DATABASE_HOST'] = 'localhost'
app.config['MYSQL_DATABASE_CHARSET'] = 'utf8mb4'
mysql.init_app(app)


app.config['UPLOAD_FOLDER'] = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# UPLOAD_FOLDER = 'static/uploads'
# ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
# app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


# def allowed_file(filename):
#     return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# def get_db_connection():
#     """Get database connection with error handling"""
#     try:
#         conn = mysql.connect()
#         return conn
#     except Exception as e:
#         print(f"Database connection error: {e}")
#         return None


# def allowed_file(filename):
#     return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
def get_db_connection():
    try:
        conn = mysql.connect()
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        return None



db_config = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "computerShop" 
}


username = "admin"
password = "123123"
hashed_password = generate_password_hash(password)

try:
    conn = pymysql.connect(**db_config)
    cursor = conn.cursor()


    cursor.execute("DELETE FROM users WHERE username = %s", (username,))

    
    cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, NULL)", (username, hashed_password))
    conn.commit()

    print("Admin user created successfully.")
    cursor.close()
    conn.close()
except Exception as e:
    print("Error creating admin user:", e)



# def get_db_connection():
#     return pymysql.connect(host='localhost', user='root', password='your_password', db='store_db', cursorclass=pymysql.cursors.DictCursor)

@app.route('/admin')
def admin():
   
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied. Only admin can access this page.', 'error')
        return redirect(url_for('login'))

    search = request.args.get('search', '')
    sort = request.args.get('sort', 'id')
    allowed_sorts = ['id', 'name', 'price', 'quantity', 'category', 'Warranty']
    if sort not in allowed_sorts:
        sort = 'id'

    products = []
    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if search:
            sql = f"SELECT * FROM products WHERE name LIKE %s ORDER BY {sort}"
            cursor.execute(sql, ('%' + search + '%',))
        else:
            sql = f"SELECT * FROM products ORDER BY {sort}"
            cursor.execute(sql)
        products = cursor.fetchall()
    except Exception as e:
        print("Admin error:", e)
        flash('Error loading admin data', 'error')
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

  
    return render_template('admin/admin.html',
                           products=products,
                           current_category='all',
                           search_term=search,
                           current_sort=sort)

@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    category = request.args.get('category', 'all')
    search = request.args.get('search', '')
    sort = request.args.get('sort', 'id')

    allowed_sorts = ['id', 'name', 'price', 'quantity', 'category', 'Warranty']
    if sort not in allowed_sorts:
        sort = 'id'

    query = "SELECT * FROM products"
    conditions = []
    params = []

    if search:
        conditions.append("name LIKE %s")
        params.append(f"%{search}%")

    if category != 'all':
        conditions.append("category = %s")
        params.append(category)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += f" ORDER BY {sort}"

    cursor.execute(query, params)
    products = cursor.fetchall()  

    cursor.execute("SELECT category, COUNT(*) FROM products GROUP BY category")
    category_counts = dict(cursor.fetchall())

    cursor.execute("SELECT COUNT(*) FROM products")
    total_count = cursor.fetchone()['COUNT(*)']

    conn.close()

    categories = ['all', 'Laptop', 'Monitor', 'Keyboard']

    return render_template('product_user.html', products=products,
                           categories=categories,
                           current_category=category,
                           current_sort=sort,
                           search_term=search,
                           category_counts=category_counts,
                           total_count=total_count)



# @app.route('/product_user')
# def product_user():
#     category = request.args.get('category', 'all')
#     conn = get_db_connection()
#     cursor = conn.cursor(pymysql.cursors.DictCursor)

#     if category == 'all':
#         cursor.execute("SELECT * FROM products")
#     else:
#         cursor.execute("SELECT * FROM products WHERE category = %s", (category,))
    
#     products = cursor.fetchall()
#     conn.close()

#     return render_template('product_user.html', products=products, current_category=category)

@app.route('/product_user')
def product_user():
    category = request.args.get('category', 'all')
    search = request.args.get('search', '')

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    base_query = "SELECT * FROM products"
    conditions = []
    params = []

    if category != 'all':
        conditions.append("category = %s")
        params.append(category)

    if search:
        conditions.append("name LIKE %s")
        params.append(f"%{search}%")

    if conditions:
        base_query += " WHERE " + " AND ".join(conditions)

    cursor.execute(base_query, params)
    products = cursor.fetchall()

    conn.close()

    categories = ['all', 'Laptop', 'Monitor', 'Keyboard']

    return render_template("product_user.html", products=products, categories=categories,
                           current_category=category, search_term=search)



@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        if not username or not password:
            flash('Please enter both username and password', 'error')
            return render_template('login.html')

        conn = get_db_connection()
        if not conn:
            flash('Database connection error', 'error')
            return render_template('login.html')

        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, username, password, role FROM users WHERE username = %s", (username,))
            user = cursor.fetchone()
            cursor.close()

            if user:
                user_id, db_username, db_password, user_role = user
                password_ok = (
                    check_password_hash(db_password, password)
                    if db_password.startswith('pbkdf2:sha256') or db_password.startswith('scrypt:')
                    else db_password == password
                )

                if password_ok:
                  
                    if not user_role and db_username.lower() == 'admin':
                        user_role = 'admin'
                        cursor = conn.cursor()
                        cursor.execute("UPDATE users SET role = %s WHERE id = %s", ('admin', user_id))
                        conn.commit()
                        cursor.close()

                    session['user_id'] = user_id
                    session['username'] = db_username
                    session['role'] = user_role or 'user' 
                    conn.close()

                    flash(f'Welcome back, {db_username}!', 'success')
                    return redirect(url_for('index'))
                else:
                    flash('Invalid username or password', 'error')
                    conn.close()
            else:
                flash('Invalid username or password', 'error')
                conn.close()

        except Exception as e:
            print(f"Login error: {e}")
            flash('Login failed. Please try again.', 'error')
            if conn:
                conn.close()

    return render_template('login.html')




@app.route('/logout')
def logout():
    username = session.get('username', 'User')
    session.clear()
    flash(f'Goodbye, {username}! You have been logged out.', 'success')
    return redirect(url_for('index'))
@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    success = None
    conn = mysql.connect()
    cursor = conn.cursor()

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        existing_user = cursor.fetchone()

        if existing_user:
            error = "Username already exists!"
        else:
            cursor.execute("INSERT INTO users (username, password) VALUES (%s, %s)", (username, password))
            conn.commit()
            success = "Registration successful! Please login."

    return render_template("register.html", error=error, success=success)



@app.route('/products')
def product_list():

    if 'user_id' not in session:
        flash('Please login to access this page', 'error')
        return redirect(url_for('login'))

    if session.get('role') != 'admin':
        flash('Access denied: Admins only', 'error')
        return redirect(url_for('index'))  

    search = request.args.get('search', '')
    sort = request.args.get('sort', 'id')
    category = request.args.get('category', 'all')  

    allowed_sorts = ['id', 'name', 'price', 'quantity', 'category', 'Warranty']
    if sort not in allowed_sorts:
        sort = 'id'

    categories = ['all', 'Laptop', 'Monitor', 'Keyboard']
    if category not in categories:
        category = 'all'

    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return render_template('product_list.html', products=[], categories=categories, 
                               current_category=category, current_sort=sort, search_term=search)

    try:
        cursor = conn.cursor()

        base_query = "SELECT * FROM products"
        conditions = []
        params = []

        if search:
            conditions.append("name LIKE %s")
            params.append('%' + search + '%')

        if category != 'all':
            conditions.append("category = %s")
            params.append(category)

        if conditions:
            base_query += " WHERE " + " AND ".join(conditions)

        query = f"{base_query} ORDER BY {sort}"

        cursor.execute(query, params)
        products = cursor.fetchall()

        cursor.execute("SELECT category, COUNT(*) FROM products GROUP BY category")
        category_counts = dict(cursor.fetchall())


        cursor.execute("SELECT COUNT(*) FROM products")
        total_count = cursor.fetchone()[0]

        cursor.close()
        conn.close()

        return render_template('product_list.html', 
                               products=products, 
                               categories=categories,
                               category_counts=category_counts,
                               total_count=total_count,
                               current_category=category, 
                               current_sort=sort, 
                               search_term=search)

    except Exception as e:
        print(f"Error fetching products: {e}")
        flash('Error loading products', 'error')
        if conn:
            conn.close()
        return render_template('product_list.html', products=[], categories=categories, 
                               current_category=category, current_sort=sort, search_term=search)

@app.route('/add', methods=['GET', 'POST'])
def add_product():
    if 'user_id' not in session:
        flash('Please login to add products', 'error')
        return redirect(url_for('login'))

    if request.method == 'POST':
        name = request.form['name'].strip()
        price = request.form['price']
        quantity = request.form['quantity']
        category = request.form['category'].strip()
        warranty = request.form['Warranty'].strip()
        image = request.files['image']

        if not name or not price or not quantity or not warranty:
            flash('Please fill in all required fields', 'error')
            return render_template("add_product.html")

        filename = ""
        if image and allowed_file(image.filename):
            filename = secure_filename(image.filename)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_")
            filename = timestamp + filename
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        conn = get_db_connection()
        if not conn:
            flash('Database connection error', 'error')
            return render_template("add_product.html")

        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO products (name, price, quantity, category, Warranty, image)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (name, float(price), int(quantity), category, warranty, filename))
            conn.commit()
            cursor.close()
            conn.close()
            flash('Product added successfully!', 'success')
            return redirect(url_for('product_list'))

        except Exception as e:
            print(f"Error adding product: {e}")
            flash('Error adding product', 'error')
            if conn:
                conn.close()
            return render_template("add_product.html")

    return render_template("add_product.html")

@app.route('/delete/<int:id>')
def delete_product(id):
    if 'user_id' not in session:
        flash('Please login to delete products', 'error')
        return redirect(url_for('login'))

    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return redirect(url_for('product_list'))

    try:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT image FROM products WHERE id = %s", (id,))
        product = cursor.fetchone()

        if product and product['image']:
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], product['image'])
            if os.path.exists(image_path):
                os.remove(image_path)

        cursor.execute("DELETE FROM products WHERE id = %s", (id,))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Product deleted successfully!', 'success')
    except Exception as e:
        print(f"Error deleting product: {e}")
        flash('Error deleting product', 'error')
        if conn:
            conn.close()

    return redirect(url_for('product_list'))


@app.route('/update/<int:id>', methods=['GET', 'POST'])
def update_product(id):
    if 'user_id' not in session:
        flash('Please login to update products', 'error')
        return redirect(url_for('login'))

    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return redirect(url_for('product_list'))

    try:
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        if request.method == 'POST':
            name = request.form['name'].strip()
            price = request.form['price']
            quantity = request.form['quantity']
            category = request.form['category'].strip()
            warranty = request.form.get('Warranty', '').strip()
            image = request.files.get('image')

            try:
                price_val = float(price)
                if price_val <= 0:
                    flash('Price must be greater than zero', 'error')
                    return render_template('update_product.html', product=request.form)
            except ValueError:
                flash('Invalid price format', 'error')
                return render_template('update_product.html', product=request.form)

       
            try:
                quantity_val = int(quantity)
                if quantity_val < 0:
                    flash('Quantity cannot be negative', 'error')
                    return render_template('update_product.html', product=request.form)
            except ValueError:
                flash('Invalid quantity format', 'error')
                return render_template('update_product.html', product=request.form)

            cursor.execute("SELECT image FROM products WHERE id = %s", (id,))
            old_product = cursor.fetchone()
            old_image = old_product['image'] if old_product else ''

            # Handle image upload
            filename = old_image  # default to old image
            if image and allowed_file(image.filename):
                # Delete old image
                if old_image:
                    old_path = os.path.join(app.config['UPLOAD_FOLDER'], old_image)
                    if os.path.exists(old_path):
                        os.remove(old_path)

                # Save new image
                filename = secure_filename(image.filename)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_")
                filename = timestamp + filename
                image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

            # Update DB
            cursor.execute("""
                UPDATE products 
                SET name = %s, price = %s, quantity = %s, category = %s, warranty = %s, image = %s 
                WHERE id = %s
            """, (name, price_val, quantity_val, category, warranty, filename, id))

            conn.commit()
            cursor.close()
            conn.close()

            flash('Product updated successfully!', 'success')
            return redirect(url_for('product_list'))

        
        cursor.execute("SELECT * FROM products WHERE id = %s", (id,))
        product = cursor.fetchone()
        cursor.close()
        conn.close()

        if not product:
            flash('Product not found', 'error')
            return redirect(url_for('product_list'))

        return render_template('update_product.html', product=product)

    except Exception as e:
        print(f"Error updating product: {e}")
        flash('Error updating product', 'error')
        if conn:
            conn.close()
        return redirect(url_for('product_list'))

@app.route('/buy', methods=['GET', 'POST'])
def buy_product():
    if 'user_id' not in session:
        flash('Please login to make purchases', 'error')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT id, name, price, quantity, Warranty FROM products WHERE quantity > 0")
        products = cursor.fetchall()

        if request.method == 'POST':
            product_id = int(request.form['product_id'])
            quantity = int(request.form['quantity'])

            cursor.execute("SELECT name, price, quantity, Warranty FROM products WHERE id = %s", (product_id,))
            product = cursor.fetchone()

            if not product:
                flash('Product not found', 'error')
                return render_template("buy_product.html", products=products)

            name = product['name']
            price = float(product['price'])
            available_qty = int(product['quantity'])
            warranty = product['Warranty']

            if quantity > available_qty:
                flash('Not enough stock!', 'error')
                return render_template("buy_product.html", products=products)

            new_qty = available_qty - quantity
            cursor.execute("UPDATE products SET quantity = %s WHERE id = %s", (new_qty, product_id))

            total = price * quantity
            purchase_date = datetime.now()

            cursor.execute("""
                INSERT INTO purchases (user_id, product_name, quantity, unit_price, total_amount, purchase_date, warranty)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (session['user_id'], name, quantity, price, total, purchase_date, warranty))

            conn.commit()
            flash("Purchase completed successfully!", "success")
            return redirect(url_for('invoicesUser'))

        return render_template("buy_product.html", products=products)

    except Exception as e:
        print("Buy Error:", e)
        flash("An error occurred", "error")
        return redirect(url_for('index'))

    finally:
        cursor.close()
        conn.close()


@app.route('/invoicesUser')
def invoicesUser():
    if 'user_id' not in session:
        flash('Please login to view your invoices', 'error')
        return redirect(url_for('login'))

    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return render_template('invoicesUser.html', invoice=None)

    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id, u.username, p.product_name, p.quantity, 
                   p.unit_price, p.total_amount, p.purchase_date, p.Warranty
            FROM purchases p
            JOIN users u ON p.user_id = u.id
            WHERE p.user_id = %s
            ORDER BY p.purchase_date DESC
            LIMIT 1
        """, (session['user_id'],))

        invoice = cursor.fetchone()
        print("Fetched invoice:", invoice)
        return render_template('invoicesUser.html', invoice=invoice)

    except Exception as e:
        print(f"Error fetching user invoice: {e}")
        flash('Error loading invoice', 'error')
        return render_template('invoicesUser.html', invoice=None)

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()





# Invoices Page
@app.route('/invoices')
def invoices():
    if 'user_id' not in session:
        flash('Please login to view invoices', 'error')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return render_template('invoices.html', invoices=[])
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id, u.username, p.product_name, p.quantity, p.unit_price,total_amount, p.purchase_date
            FROM purchases p
            JOIN users u ON p.user_id = u.id
            ORDER BY p.purchase_date DESC
        """)
        invoices = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('invoices.html', invoices=invoices)
        
    except Exception as e:
        print(f"Error fetching invoices: {e}")
        flash('Error loading invoices', 'error')
        if conn:
            conn.close()
        return render_template('invoices.html', invoices=[])

@app.route('/delete_invoice/<int:id>')
def delete_invoice(id):
    if 'user_id' not in session:
        flash('Please login to delete invoices', 'error')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return redirect(url_for('invoices'))
    
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM purchases WHERE id = %s", (id,))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Invoice deleted successfully!', 'success')
    except Exception as e:
        print(f"Error deleting invoice: {e}")
        flash('Error deleting invoice', 'error')
        if conn:
            conn.close()
    
    return redirect(url_for('invoices'))



@app.route('/employees', methods=['GET', 'POST'])
def employee_list():
    search = request.args.get('search', '')
    sort = request.args.get('sort', 'id')

    allowed_sorts = ['id', 'name', 'position', 'department']
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied. Only admin can access employees.', 'error')
        return redirect(url_for('login'))
    if sort not in allowed_sorts:
        sort = 'id'

    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return render_template('employees.html', employees=[])

    try:
        cursor = conn.cursor()

        if search:
            query = f"SELECT * FROM employees WHERE name LIKE %s ORDER BY {sort}"
            cursor.execute(query, ('%' + search + '%',))
        else:
            query = f"SELECT * FROM employees ORDER BY {sort}"
            cursor.execute(query)

        employees = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('employees.html', employees=employees)

    except Exception as e:
        flash('Error loading employees', 'error')
        return render_template('employees.html', employees=[])


@app.route('/employees/add', methods=['GET', 'POST'])
def add_employee():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied. Only admin can edit employees.', 'error')
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name']
        position = request.form['position']
        salary = request.form['salary']
        department = request.form['department']

        conn = get_db_connection()
        if not conn:
            flash('Database connection error', 'error')
            return render_template('add_employee.html')

        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO employees (name, position, salary, department) VALUES (%s, %s, %s, %s)",
                           (name, position, salary, department))
            conn.commit()
            cursor.close()
            conn.close()
            flash('Employee added successfully!', 'success')
            return redirect(url_for('employee_list'))
        except Exception as e:
            flash('Error adding employee', 'error')

    return render_template('add_employee.html')
@app.route('/employees/edit/<int:id>', methods=['GET', 'POST'])
def edit_employee(id):
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied. Only admin can edit employees.', 'error')
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form['name']
        position = request.form['position']
        salary = request.form['salary']
        department = request.form['department']
        cursor.execute("""
            UPDATE employees 
            SET name = %s, position = %s, salary = %s, department = %s 
            WHERE id = %s
        """, (name, position, salary, department, id))
        conn.commit()
        flash('Employee updated successfully!', 'success')
        return redirect(url_for('employee_list'))

    cursor.execute("SELECT * FROM employees WHERE id = %s", (id,))
    employee = cursor.fetchone()
    return render_template('edit_employee.html', employee=employee)
@app.route('/employees/delete/<int:id>')
def delete_employee(id):
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied. Only admin can edit employees.', 'error')
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM employees WHERE id = %s", (id,))
    conn.commit()
    flash('Employee deleted successfully!', 'success')
    return redirect(url_for('employee_list'))
@app.route('/employees/view/<int:id>')
def view_employee(id):
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM employees WHERE id = %s", (id,))
    employee = cursor.fetchone()
    cursor.close()
    conn.close()

    return render_template('view_employee.html', employee=employee)


@app.route('/employees/update/<int:id>', methods=['GET', 'POST'])
def update_employee(id):
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form['name']
        position = request.form['position']
        salary = request.form['salary']
        department = request.form['department']

        cursor.execute("""
            UPDATE employees
            SET name = %s, position = %s, salary = %s, department = %s
            WHERE id = %s
        """, (name, position, salary, department, id))
        conn.commit()
        flash('Employee updated successfully!', 'success')
        return redirect(url_for('employee_list'))

    cursor.execute("SELECT * FROM employees WHERE id = %s", (id,))
    employee = cursor.fetchone()
    return render_template('edit_employee.html', employee=employee)

@app.route('/users')
def user_accounts():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied. Only admin can view user accounts.', 'error')
        return redirect(url_for('login'))

    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return render_template('admin/users.html', users=[])

    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, password, role FROM users")
        users = cursor.fetchall()
        cursor.close()
        conn.close()

        return render_template('admin/users.html', users=users)

    except Exception as e:
        print(f"Error loading user accounts: {e}")
        flash('Error loading user accounts', 'error')
        if conn:
            conn.close()
        return render_template('admin/users.html', users=[])

@app.route('/about')
def about():
    return render_template('about.html')


@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

if __name__ == "__main__":
    app.run(debug=True)