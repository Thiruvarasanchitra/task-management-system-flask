from flask import Flask, render_template, request, redirect, session, flash
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "secret123"

# ==============================
# ✅ MySQL CONFIG
# ==============================
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'root'   # 🔴 change this
app.config['MYSQL_DB'] = 'todo_app'


def get_db_connection():
    return mysql.connector.connect(
        host=app.config['MYSQL_HOST'],
        user=app.config['MYSQL_USER'],
        password=app.config['MYSQL_PASSWORD'],
        database=app.config['MYSQL_DB'],
    )

def init_db():
    # Ensure the database and tables exist before the app starts.
    conn = mysql.connector.connect(
        host=app.config['MYSQL_HOST'],
        user=app.config['MYSQL_USER'],
        password=app.config['MYSQL_PASSWORD'],
    )
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {app.config['MYSQL_DB']}")
    conn.commit()
    cursor.close()
    conn.close()

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) NOT NULL,
            email VARCHAR(100) NOT NULL UNIQUE,
            password VARCHAR(255) NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            title VARCHAR(255) NOT NULL,
            status VARCHAR(50) NOT NULL DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    conn.commit()
    cursor.close()
    conn.close()

# ==============================
# HOME
# ==============================
@app.route('/')
def index():
    return render_template('index.html')

# ==============================
# REGISTER
# ==============================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']

        if not username or not email or not password:
            flash("Please complete all fields.", "danger")
            return redirect('/register')

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id FROM users WHERE email=%s", (email,))
        existing_user = cursor.fetchone()
        if existing_user:
            cursor.close()
            conn.close()
            flash("An account with that email already exists.", "danger")
            return redirect('/register')

        hashed_pw = generate_password_hash(password)
        cursor.execute(
            "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
            (username, email, hashed_pw)
        )
        conn.commit()
        cursor.close()
        conn.close()

        flash("Registered successfully! Please log in.", "success")
        return redirect('/login')

    return render_template('register.html')

# ==============================
# LOGIN
# ==============================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['loggedin'] = True
            session['user_id'] = user['id']
            session['username'] = user['username']

            return redirect('/dashboard')
        else:
            flash("Invalid credentials", "danger")

    return render_template('login.html')

# ==============================
# DASHBOARD
# ==============================
@app.route('/dashboard')
def dashboard():
    if 'loggedin' in session:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM tasks WHERE user_id=%s", (session['user_id'],))
        tasks = cursor.fetchall()
        cursor.close()
        conn.close()

        return render_template('dashboard.html', tasks=tasks)

    return redirect('/login')

# ==============================
# ADD TASK
# ==============================
@app.route('/add', methods=['POST'])
def add_task():
    if 'loggedin' in session:
        title = request.form['title']

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tasks (user_id, title, status) VALUES (%s, %s, %s)",
            (session['user_id'], title, 'Pending')
        )
        conn.commit()
        cursor.close()
        conn.close()

    return redirect('/dashboard')

# ==============================
# UPDATE TASK
# ==============================
@app.route('/update/<int:id>')
def update_task(id):
    if 'loggedin' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE tasks SET status=%s WHERE id=%s AND user_id=%s",
        ('Completed', id, session['user_id'])
    )
    conn.commit()
    cursor.close()
    conn.close()

    return redirect('/dashboard')

# ==============================
# DELETE TASK
# ==============================
@app.route('/delete/<int:id>')
def delete_task(id):
    if 'loggedin' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM tasks WHERE id=%s AND user_id=%s",
        (id, session['user_id'])
    )
    conn.commit()
    cursor.close()
    conn.close()

    return redirect('/dashboard')

# ==============================
# LOGOUT
# ==============================
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ==============================
# RUN
# ==============================
if __name__ == '__main__':
    init_db()  # Initialize database and tables
    app.run(debug=True)