from flask import Flask, render_template, request, redirect, session
import sqlite3
import requests
import os
import random
from dotenv import load_dotenv
import time

load_dotenv()

app = Flask(__name__)
app.secret_key = "secret123"

SERVER_START_TIME = str(time.time())
UNSPLASH_KEY = os.getenv("UNSPLASH_KEY")


# ---------------- RESET DB ----------------
def init_db():
    conn = sqlite3.connect("users.db")
    c = conn.cursor()

    c.execute("DROP TABLE IF EXISTS users")
    c.execute("DROP TABLE IF EXISTS interactions")

    c.execute('''CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT,
                    password TEXT
                )''')

    c.execute('''CREATE TABLE interactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT,
                    query TEXT
                )''')

    conn.commit()
    conn.close()


init_db()


# ---------------- COLOR BOOST ----------------
color_boost = {
    "black": "all black outfit",
    "white": "all white outfit",
    "blue": "blue denim outfit",
    "red": "red outfit fashion",
    "pink": "pink outfit",
    "yellow": "yellow summer outfit",
    "orange": "orange trendy outfit"
}


# ---------------- FETCH IMAGES ----------------
def fetch_images(query, count=8):
    url = "https://api.unsplash.com/search/photos"

    params = {
        "query": query,
        "per_page": count,
        "client_id": UNSPLASH_KEY,
        "orientation": "portrait"
    }

    try:
        res = requests.get(url, params=params)
        data = res.json()
    except:
        return []

    items = []

    if "results" in data:
        for photo in data["results"]:
            items.append({
                "url": photo["urls"]["regular"],
                "query": query,
                "popularity": random.randint(60, 95)
            })

    return items


# ---------------- HOME ----------------
@app.route("/")
def home():
    if "user" in session:
        if session.get("login_time") != SERVER_START_TIME:
            session.clear()
            return redirect("/login")
        return render_template("index.html")

    return redirect("/login")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        u = request.form.get("username")
        p = request.form.get("password")

        if u:
            u = u.strip()
        if p:
            p = p.strip()

        if not u or not p:
            error = "⚠️ Username and Password are required!"
        else:
            conn = sqlite3.connect("users.db")
            c = conn.cursor()

            c.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p))
            user = c.fetchone()

            conn.close()

            if user:
                session["user"] = u
                session["login_time"] = SERVER_START_TIME
                return redirect("/")
            else:
                error = "❌ Invalid credentials"

    return render_template("login.html", error=error)


# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    error = None

    if request.method == "POST":
        u = request.form.get("username")
        p = request.form.get("password")

        if u:
            u = u.strip()
        if p:
            p = p.strip()

        if not u or not p:
            error = "⚠️ All fields are required!"
        else:
            conn = sqlite3.connect("users.db")
            c = conn.cursor()

            c.execute("SELECT * FROM users WHERE username=?", (u,))
            existing = c.fetchone()

            if existing:
                error = "⚠️ Username already exists!"
            else:
                c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (u, p))
                conn.commit()

            conn.close()

            if not error:
                return redirect("/login")

    return render_template("register.html", error=error)


# ---------------- RESULTS ----------------
@app.route("/results")
def results():

    if "user" not in session or session.get("login_time") != SERVER_START_TIME:
        session.clear()
        return redirect("/login")

    user = session.get("user")

    gender = request.args.get("gender")
    color = request.args.get("color")
    theme = request.args.get("theme")
    category = request.args.get("type")

    color_query = color_boost.get(color, color)

    # ---------------- MAIN QUERY ----------------
    if category == "top":
        query = f"{color_query} {gender} {theme} top outfit"

    elif category == "bottom":
        query = f"{color_query} {gender} {theme} pants outfit"

    elif category == "footwear":
        if gender == "female":
            query = f"{color_query} women's {theme} heels sandals"
        else:
            query = f"{color_query} men's {theme} sneakers shoes"

    else:
        query = f"{color_query} {gender} {theme} outfit"

    # ---------------- SAVE USER INTERACTION ----------------
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute(
        "INSERT INTO interactions (username, query) VALUES (?, ?)",
        (user, query)
    )
    conn.commit()
    conn.close()

    # ---------------- FETCH MAIN RESULTS ----------------
    items = fetch_images(query, 8)

    if not items:
        items = fetch_images(f"{color} outfit", 8)

    # 🔥 SORT MAIN RESULTS
    items = sorted(items, key=lambda x: x["popularity"], reverse=True)

    # ---------------- 👗 STRUCTURED OUTFIT MATCHING ----------------
    top_items = []
    bottom_items = []
    footwear_items = []

    if category == "top":
        bottom_items = fetch_images(f"{color} {gender} {theme} pants outfit", 4)
        footwear_items = fetch_images(f"{color} {gender} {theme} shoes outfit", 4)

    elif category == "bottom":
        top_items = fetch_images(f"{color} {gender} {theme} top outfit", 4)
        footwear_items = fetch_images(f"{color} {gender} {theme} shoes outfit", 4)

    elif category == "footwear":
        top_items = fetch_images(f"{color} {gender} {theme} top outfit", 4)
        bottom_items = fetch_images(f"{color} {gender} {theme} pants outfit", 4)

    # 🔥 SORT EACH CATEGORY
    top_items = sorted(top_items, key=lambda x: x["popularity"], reverse=True)
    bottom_items = sorted(bottom_items, key=lambda x: x["popularity"], reverse=True)
    footwear_items = sorted(footwear_items, key=lambda x: x["popularity"], reverse=True)

    return render_template(
        "results.html",
        items=items,
        top_items=top_items,
        bottom_items=bottom_items,
        footwear_items=footwear_items
    )


# ---------------- SIMILAR ----------------
@app.route("/similar")
def similar():
    if "user" not in session or session.get("login_time") != SERVER_START_TIME:
        session.clear()
        return redirect("/login")

    query = request.args.get("query")

    if not query:
        return redirect("/")

    items = fetch_images(query, 6)
    items = sorted(items, key=lambda x: x["popularity"], reverse=True)

    return render_template("similar.html", items=items)


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)