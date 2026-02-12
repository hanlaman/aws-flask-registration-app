from flask import Flask, render_template, request, redirect, url_for, send_from_directory, flash
import sqlite3
import os
from werkzeug.utils import secure_filename

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "users.db")
UPLOAD_DIR = os.path.join(APP_DIR, "uploads")

app = Flask(__name__)
app.secret_key = "change-me"  # fine for class; don't do this in real apps

os.makedirs(UPLOAD_DIR, exist_ok=True)

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            firstname TEXT NOT NULL,
            lastname TEXT NOT NULL,
            email TEXT NOT NULL,
            address TEXT NOT NULL,
            uploaded_filename TEXT,
            uploaded_wordcount INTEGER
        )
    """)
    conn.commit()
    conn.close()

def get_user_by_username(username: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT username, password, firstname, lastname, email, address, uploaded_filename, uploaded_wordcount
        FROM users
        WHERE username = ?
    """, (username,))
    row = c.fetchone()
    conn.close()
    return row

def update_upload(username: str, filename: str, wordcount: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        UPDATE users
        SET uploaded_filename = ?, uploaded_wordcount = ?
        WHERE username = ?
    """, (filename, wordcount, username))
    conn.commit()
    conn.close()

@app.route("/")
def index():
    return redirect(url_for("register_form"))

@app.route("/register", methods=["GET"])
def register_form():
    return render_template("register.html")

@app.route("/register", methods=["POST"])
def register_submit():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()
    firstname = request.form.get("firstname", "").strip()
    lastname = request.form.get("lastname", "").strip()
    email = request.form.get("email", "").strip()
    address = request.form.get("address", "").strip()

    if not all([username, password, firstname, lastname, email, address]):
        flash("Please fill in all fields.")
        return redirect(url_for("register_form"))

    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            INSERT INTO users (username, password, firstname, lastname, email, address)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (username, password, firstname, lastname, email, address))
        conn.commit()
        conn.close()
    except sqlite3.IntegrityError:
        flash("Username already exists. Try a different one.")
        return redirect(url_for("register_form"))

    return redirect(url_for("profile", username=username))

@app.route("/login", methods=["GET"])
def login_form():
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login_submit():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()

    user = get_user_by_username(username)
    if not user or user[1] != password:
        flash("Invalid username or password.")
        return redirect(url_for("login_form"))

    return redirect(url_for("profile", username=username))

@app.route("/profile/<username>", methods=["GET"])
def profile(username):
    user = get_user_by_username(username)
    if not user:
        return "User not found", 404

    # unpack for template clarity
    data = {
        "username": user[0],
        "firstname": user[2],
        "lastname": user[3],
        "email": user[4],
        "address": user[5],
        "uploaded_filename": user[6],
        "uploaded_wordcount": user[7],
    }
    return render_template("profile.html", user=data)

@app.route("/upload/<username>", methods=["POST"])
def upload_file(username):
    user = get_user_by_username(username)
    if not user:
        return "User not found", 404

    if "file" not in request.files:
        flash("No file part.")
        return redirect(url_for("profile", username=username))

    f = request.files["file"]
    if f.filename == "":
        flash("No selected file.")
        return redirect(url_for("profile", username=username))

    filename = secure_filename(f.filename)

    # Optional: enforce Limerick.txt specifically
    # if filename.lower() != "limerick.txt":
    #     flash("Please upload Limerick.txt")
    #     return redirect(url_for("profile", username=username))

    save_path = os.path.join(UPLOAD_DIR, filename)
    f.save(save_path)

    # word count
    with open(save_path, "r", encoding="utf-8", errors="ignore") as fh:
        text = fh.read()
    wordcount = len(text.split())

    update_upload(username, filename, wordcount)
    flash(f"Uploaded {filename}. Word count: {wordcount}")
    return redirect(url_for("profile", username=username))

@app.route("/download/<filename>", methods=["GET"])
def download_file(filename):
    return send_from_directory(UPLOAD_DIR, filename, as_attachment=True)

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
