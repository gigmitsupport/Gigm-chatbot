"""GIGM India chatbot - Flask backend."""
import csv
import difflib
import io
import json
import os
import re
import sqlite3
from datetime import datetime
from functools import wraps

from flask import Flask, Response, jsonify, render_template, request

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("GIGM_DB", os.path.join(BASE, "gigm.db"))
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "gigm123")

app = Flask(__name__)
with open(os.path.join(BASE, "data", "knowledge.json"), encoding="utf-8") as f:
    KB = json.load(f)

FALLBACK = {
    "reply": "I'm not sure I understood that. Please choose an option below, or call our team on "
             "<a href='tel:+918971164339'>+91-8971164339</a>.",
    "chips": ["Explore machines", "Get a quotation", "Service & support", "Contact & hours"],
}


# ---------- database ----------
def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    con = db()
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS quotes(
            id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT, name TEXT,
            contact TEXT, machine TEXT, quantity TEXT);
        CREATE TABLE IF NOT EXISTS service_requests(
            id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT, machine TEXT,
            issue TEXT, contact TEXT);
        CREATE TABLE IF NOT EXISTS chats(
            id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT, message TEXT, intent TEXT);
        """
    )
    con.commit()
    con.close()


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------- intent matching ----------
def tokens(text):
    return re.findall(r"[a-z0-9']+", text.lower())


def match_intent(message):
    text = " ".join(tokens(message))
    words = text.split()
    best, best_score = None, 0
    for intent in KB["intents"]:
        score = 0
        for kw in intent["keywords"]:
            if " " in kw:
                score += 2 if kw in text else 0
            elif kw in words:
                score += 2
            elif len(kw) > 4:
                close = difflib.get_close_matches(kw, words, n=1, cutoff=0.85)
                # tolerate small typos, but ignore plural/singular forms (machine vs machines)
                if close and not (close[0].startswith(kw) or kw.startswith(close[0])):
                    score += 1
        if score > best_score:
            best, best_score = intent, score
    return best


def match_product(message):
    text = message.lower()
    for p in KB["products"]:
        if p["name"].lower() in text or any(k in text for k in p["keywords"]):
            return p
    return None


# ---------- public routes ----------
@app.route("/")
def index():
    return render_template("index.html", company=KB["company"])


@app.route("/api/knowledge")
def knowledge():
    return jsonify(products=KB["products"], issues=KB["issues"], company=KB["company"])


@app.route("/api/chat", methods=["POST"])
def chat():
    message = (request.get_json(silent=True) or {}).get("message", "").strip()[:500]
    if not message:
        return jsonify(FALLBACK)
    product = match_product(message)
    intent = None if product else match_intent(message)
    con = db()
    con.execute("INSERT INTO chats(created,message,intent) VALUES(?,?,?)",
                (now(), message, "product" if product else (intent["name"] if intent else "unknown")))
    con.commit()
    con.close()
    if product:
        return jsonify(action="product", product=product)
    if not intent:
        return jsonify(FALLBACK)
    return jsonify(reply=intent["reply"], chips=intent.get("chips", []), action=intent.get("action"))


def save_row(sql, values):
    con = db()
    con.execute(sql, values)
    con.commit()
    con.close()


@app.route("/api/quote", methods=["POST"])
def quote():
    d = request.get_json(silent=True) or {}
    fields = [str(d.get(k, "")).strip()[:200] for k in ("name", "contact", "machine", "quantity")]
    if not all(fields):
        return jsonify(ok=False, error="Missing details"), 400
    save_row("INSERT INTO quotes(created,name,contact,machine,quantity) VALUES(?,?,?,?,?)",
             (now(), fields[0], fields[1], fields[2], fields[3]))
    return jsonify(ok=True)


@app.route("/api/service", methods=["POST"])
def service():
    d = request.get_json(silent=True) or {}
    fields = [str(d.get(k, "")).strip()[:200] for k in ("machine", "issue", "contact")]
    if not all(fields):
        return jsonify(ok=False, error="Missing details"), 400
    save_row("INSERT INTO service_requests(created,machine,issue,contact) VALUES(?,?,?,?)",
             (now(), fields[0], fields[1], fields[2]))
    return jsonify(ok=True)


# ---------- admin ----------
def need_auth(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        auth = request.authorization
        if not auth or auth.username != ADMIN_USER or auth.password != ADMIN_PASS:
            return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="GIGM admin"'})
        return fn(*a, **kw)
    return wrapper


@app.route("/admin")
@need_auth
def admin():
    con = db()
    quotes = con.execute("SELECT * FROM quotes ORDER BY id DESC").fetchall()
    services = con.execute("SELECT * FROM service_requests ORDER BY id DESC").fetchall()
    top = con.execute("SELECT intent, COUNT(*) c FROM chats GROUP BY intent ORDER BY c DESC LIMIT 8").fetchall()
    total = con.execute("SELECT COUNT(*) FROM chats").fetchone()[0]
    con.close()
    return render_template("admin.html", quotes=quotes, services=services, top=top, total=total)


@app.route("/admin/export/<kind>.csv")
@need_auth
def export(kind):
    table = {"quotes": "quotes", "service": "service_requests"}.get(kind)
    if not table:
        return Response("Not found", 404)
    con = db()
    rows = con.execute(f"SELECT * FROM {table} ORDER BY id DESC").fetchall()
    con.close()
    out = io.StringIO()
    w = csv.writer(out)
    if rows:
        w.writerow(rows[0].keys())
        w.writerows([tuple(r) for r in rows])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={kind}.csv"})


init_db()

if __name__ == "__main__":
    app.run(debug=True)
