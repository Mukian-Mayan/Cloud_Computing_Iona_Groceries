"""
IONA backend — a small Flask API that turns the static storefront into a
cloud-backed application.

What it does:
  * serves the single-page front end (index.html) and the product images
  * reads the product catalogue from data/products.csv  (edit that file to
    add / change groceries — no code change needed)
  * records every checkout to data/orders.csv  (order tracking)
  * computes frequently-purchased products and store insights from the orders
  * stores simple shop preferences in data/preferences.json

Run locally:   pip install -r requirements.txt   then   python app.py
Production:    gunicorn app:app   (configured in Procfile / render.yaml)

Note: on Render's free tier the filesystem is ephemeral, so orders.csv resets
when the service restarts. That's fine for a demo; for permanent storage,
point ORDERS_CSV at a mounted disk or a managed database.
"""
import os, csv, json
from datetime import datetime
from flask import Flask, jsonify, request, send_file

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
PRODUCTS_CSV = os.path.join(DATA, "products.csv")
ORDERS_CSV = os.path.join(DATA, "orders.csv")
PREFS_JSON = os.path.join(DATA, "preferences.json")
os.makedirs(DATA, exist_ok=True)

# Images live in /contents and are served as static files at /contents/<file>
app = Flask(__name__, static_folder="contents", static_url_path="/contents")

ORDER_FIELDS = ["order_id", "timestamp", "name", "phone", "area",
                "items", "item_count", "total", "currency"]


def read_products():
    items = []
    with open(PRODUCTS_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            row["id"] = int(row["id"])
            row["price"] = int(row["price"])
            items.append(row)
    return items


def read_orders():
    if not os.path.exists(ORDERS_CSV):
        return []
    with open(ORDERS_CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def append_order(order):
    is_new = not os.path.exists(ORDERS_CSV)
    with open(ORDERS_CSV, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ORDER_FIELDS)
        if is_new:
            w.writeheader()
        w.writerow(order)


def compute_analytics():
    orders = read_orders()
    total_revenue = sum(int(o.get("total") or 0) for o in orders)
    counts = {}
    for o in orders:
        try:
            items = json.loads(o.get("items", "[]"))
        except Exception:
            items = []
        for it in items:
            nm = it.get("name", "?")
            counts[nm] = counts.get(nm, 0) + int(it.get("qty", 0))
    top = sorted(counts.items(), key=lambda x: -x[1])[:8]
    return {
        "total_orders": len(orders),
        "total_revenue": total_revenue,
        "top_products": [{"name": n, "qty": q} for n, q in top],
    }


# ---------- routes ----------
@app.route("/")
def index():
    return send_file(os.path.join(BASE, "index.html"))


@app.get("/api/health")
def health():
    return jsonify(status="ok")


@app.get("/api/products")
def products():
    return jsonify(read_products())


@app.post("/api/orders")
def create_order():
    data = request.get_json(force=True) or {}
    items = data.get("items", [])
    order = {
        "order_id": "ORD-" + datetime.utcnow().strftime("%Y%m%d%H%M%S%f")[:-3],
        "timestamp": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "name": data.get("name", ""),
        "phone": data.get("phone", ""),
        "area": data.get("area", ""),
        "items": json.dumps(items, ensure_ascii=False),
        "item_count": sum(int(i.get("qty", 0)) for i in items),
        "total": int(data.get("total", 0) or 0),
        "currency": data.get("currency", "UGx"),
    }
    append_order(order)
    return jsonify(ok=True, order_id=order["order_id"]), 201


@app.get("/api/orders")
def list_orders():
    return jsonify(read_orders())


@app.get("/api/analytics")
def analytics():
    return jsonify(compute_analytics())


@app.get("/api/popular")
def popular():
    """Frequently purchased products. Falls back to the first few groceries
    when there are no orders yet."""
    top = compute_analytics()["top_products"]
    by_name = {p["name"]: p for p in read_products()}
    out = []
    for t in top:
        p = by_name.get(t["name"])
        if p:
            out.append({**p, "qty": t["qty"]})
    if not out:
        out = [{**p, "qty": 0} for p in read_products()[:6]]
    return jsonify(out)


@app.get("/api/preferences")
def get_prefs():
    if os.path.exists(PREFS_JSON):
        with open(PREFS_JSON, encoding="utf-8") as f:
            return jsonify(json.load(f))
    return jsonify({})


@app.post("/api/preferences")
def set_prefs():
    data = request.get_json(force=True) or {}
    cur = {}
    if os.path.exists(PREFS_JSON):
        with open(PREFS_JSON, encoding="utf-8") as f:
            cur = json.load(f)
    cur.update(data)
    with open(PREFS_JSON, "w", encoding="utf-8") as f:
        json.dump(cur, f, ensure_ascii=False)
    return jsonify(ok=True, saved=list(data.keys()))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)), debug=True)
