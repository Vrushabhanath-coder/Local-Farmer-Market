from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from pathlib import Path

app = Flask(__name__)
app.secret_key = "change-this-secret-key-before-deployment"
DB_PATH = Path(__file__).with_name("farmer_market.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            location TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('farmer','consumer')),
            password TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS crops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farmer_id INTEGER NOT NULL,
            crop_name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL DEFAULT 'kg',
            location TEXT NOT NULL,
            description TEXT DEFAULT '',
            FOREIGN KEY(farmer_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    return conn

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    conn = get_db()
    q = request.args.get("q", "").strip()
    loc = request.args.get("location", "").strip()
    sql = """SELECT crops.*, users.name AS farmer_name, users.phone AS farmer_phone,
                    users.email AS farmer_email
             FROM crops JOIN users ON crops.farmer_id=users.id WHERE 1=1"""
    params = []
    if q:
        sql += " AND crops.crop_name LIKE ?"
        params.append("%" + q + "%")
    if loc:
        sql += " AND crops.location LIKE ?"
        params.append("%" + loc + "%")
    sql += " ORDER BY crops.price ASC"
    crops = conn.execute(sql, params).fetchall()
    conn.close()
    return render_template("home.html", crops=crops, q=q, location=loc)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        phone = request.form["phone"].strip()
        location = request.form["location"].strip()
        role = request.form["role"]
        password = request.form["password"]
        if not all([name, email, phone, location, password]) or role not in ("farmer", "consumer"):
            flash("Please complete all fields.", "danger")
            return redirect(url_for("register"))
        conn = get_db()
        try:
            conn.execute("INSERT INTO users(name,email,phone,location,role,password) VALUES(?,?,?,?,?,?)",
                         (name, email, phone, location, role, generate_password_hash(password)))
            conn.commit()
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("This email is already registered.", "danger")
        finally:
            conn.close()
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            flash("Welcome, " + user["name"] + "!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.", "info")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    if session["role"] == "farmer":
        crops = conn.execute("SELECT * FROM crops WHERE farmer_id=? ORDER BY id DESC",
                             (session["user_id"],)).fetchall()
        count = len(crops)
        conn.close()
        return render_template("farmer_dashboard.html", crops=crops, count=count)
    crops = conn.execute("""SELECT crops.*, users.name AS farmer_name
                            FROM crops JOIN users ON crops.farmer_id=users.id
                            ORDER BY crops.id DESC LIMIT 8""").fetchall()
    total = conn.execute("SELECT COUNT(*) FROM crops").fetchone()[0]
    conn.close()
    return render_template("consumer_dashboard.html", crops=crops, total=total)

@app.route("/add-crop", methods=["GET", "POST"])
@login_required
def add_crop():
    if session["role"] != "farmer":
        flash("Only farmers can add crop details.", "danger")
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form["crop_name"].strip()
        location = request.form["location"].strip()
        description = request.form.get("description", "").strip()
        try:
            price = float(request.form["price"])
            quantity = float(request.form["quantity"])
            unit = request.form["unit"]
            if not name or not location or price <= 0 or quantity <= 0 or unit not in ("kg", "quintal", "piece"):
                raise ValueError()
        except ValueError:
            flash("Enter valid crop, price and quantity values.", "danger")
            return redirect(url_for("add_crop"))
        conn = get_db()
        conn.execute("""INSERT INTO crops(farmer_id,crop_name,price,quantity,unit,location,description)
                        VALUES(?,?,?,?,?,?,?)""",
                     (session["user_id"], name, price, quantity, unit, location, description))
        conn.commit()
        conn.close()
        flash("Crop details added successfully.", "success")
        return redirect(url_for("dashboard"))
    return render_template("add_crop.html")

@app.route("/delete-crop/<int:crop_id>", methods=["POST"])
@login_required
def delete_crop(crop_id):
    if session["role"] != "farmer":
        return redirect(url_for("dashboard"))
    conn = get_db()
    conn.execute("DELETE FROM crops WHERE id=? AND farmer_id=?", (crop_id, session["user_id"]))
    conn.commit()
    conn.close()
    flash("Crop listing deleted.", "info")
    return redirect(url_for("dashboard"))

@app.route("/contact/<int:crop_id>")
def contact(crop_id):
    conn = get_db()
    crop = conn.execute("""SELECT crops.*, users.name AS farmer_name, users.phone AS farmer_phone,
                           users.email AS farmer_email FROM crops
                           JOIN users ON crops.farmer_id=users.id WHERE crops.id=?""", (crop_id,)).fetchone()
    conn.close()
    if not crop:
        flash("Crop listing not found.", "danger")
        return redirect(url_for("home"))
    return render_template("contact.html", crop=crop)

if __name__ == "__main__":
    get_db().close()
    app.run(debug=True, host="127.0.0.1", port=5000)
