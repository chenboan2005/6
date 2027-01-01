import os
import sqlite3
from datetime import date

from flask import Flask, g, jsonify, render_template, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "site_admin.db")

app = Flask(__name__)


def get_db():
    if "db" not in g:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS vendors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            contact TEXT NOT NULL,
            phone TEXT NOT NULL,
            tax_id TEXT NOT NULL,
            rating TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS materials_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_no TEXT NOT NULL,
            date TEXT NOT NULL,
            material_name TEXT NOT NULL,
            unit TEXT NOT NULL,
            in_qty REAL NOT NULL DEFAULT 0,
            out_qty REAL NOT NULL DEFAULT 0,
            safety_stock REAL NOT NULL DEFAULT 0,
            unit_price REAL NOT NULL DEFAULT 0,
            vendor_id INTEGER NOT NULL,
            reconciled INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (vendor_id) REFERENCES vendors(id) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS petty_cash (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('收入','支出')),
            item TEXT NOT NULL,
            amount REAL NOT NULL,
            handler TEXT NOT NULL,
            note TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS equipment_rentals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            equipment_name TEXT NOT NULL,
            borrower TEXT NOT NULL,
            borrow_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('借出中','已歸還'))
        );
        """
    )

    cur.execute("SELECT COUNT(*) FROM vendors")
    if cur.fetchone()[0] == 0:
        vendors = [
            ("宏昌建材行", "水泥/砂石", "陳志明", "02-2345-6789", "12345678", "A"),
            ("大立砂石場", "砂石骨材", "林美玲", "03-456-7890", "23456789", "A"),
            ("永興鋼鐵", "鋼筋/鋼材", "王建宏", "04-2222-3333", "34567890", "B"),
            ("合成五金商行", "五金耗材", "張雅雯", "02-8765-4321", "45678901", "A"),
            ("明德油漆材料", "塗料/油漆", "李俊傑", "07-345-1122", "56789012", "B"),
        ]
        cur.executemany(
            "INSERT INTO vendors (name, category, contact, phone, tax_id, rating) VALUES (?,?,?,?,?,?)",
            vendors,
        )

        # 5 筆材料進出貨模擬資料：水泥與粗砂故意低於安全庫存，觸發紅燈警示
        materials = [
            ("PO-20260401-001", "2026-04-01", "水泥", "包", 20, 18, 10, 165, 1, 0),
            ("PO-20260402-002", "2026-04-02", "粗砂", "噸", 10, 8, 5, 850, 2, 0),
            ("PO-20260403-003", "2026-04-03", "#4鋼筋", "支", 120, 40, 30, 210, 3, 1),
            ("PO-20260405-004", "2026-04-05", "PVC水管 4吋", "支", 50, 10, 15, 320, 4, 0),
            ("PO-20260406-005", "2026-04-06", "防水底漆", "桶", 12, 3, 4, 780, 5, 0),
        ]
        cur.executemany(
            """
            INSERT INTO materials_log
            (order_no, date, material_name, unit, in_qty, out_qty, safety_stock, unit_price, vendor_id, reconciled)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            materials,
        )

        petty = [
            ("2026-04-01", "支出", "工地飲用水", 350, "王小明", "便利商店採購"),
            ("2026-04-02", "支出", "文具影印", 120, "李小華", "合約影印"),
            ("2026-04-03", "收入", "廢鐵回收", 800, "陳大同", "現場廢料變賣"),
            ("2026-04-04", "支出", "清潔用品", 260, "王小明", "拖把、垃圾袋"),
            ("2026-04-05", "支出", "便當加班餐", 900, "李小華", "夜間澆置加班"),
        ]
        cur.executemany(
            "INSERT INTO petty_cash (date, type, item, amount, handler, note) VALUES (?,?,?,?,?,?)",
            petty,
        )

        rentals = [
            ("電鑽", "張師傅", "2026-04-01", "借出中"),
            ("水平儀", "林師傅", "2026-04-02", "已歸還"),
            ("切割機", "黃師傅", "2026-04-03", "借出中"),
            ("震動夯", "吳師傅", "2026-03-28", "已歸還"),
            ("抽水機", "張師傅", "2026-04-06", "借出中"),
        ]
        cur.executemany(
            "INSERT INTO equipment_rentals (equipment_name, borrower, borrow_date, status) VALUES (?,?,?,?)",
            rentals,
        )

    conn.commit()
    conn.close()


def row_to_dict(row):
    return dict(row) if row is not None else None


@app.route("/")
def index():
    return render_template("index.html")


# ---------- Vendors ----------
@app.get("/api/vendors")
def list_vendors():
    q = request.args.get("q", "").strip()
    db = get_db()
    if q:
        like = f"%{q}%"
        rows = db.execute(
            """
            SELECT * FROM vendors
            WHERE name LIKE ? OR category LIKE ? OR contact LIKE ? OR phone LIKE ? OR tax_id LIKE ? OR rating LIKE ?
            ORDER BY id DESC
            """,
            (like, like, like, like, like, like),
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM vendors ORDER BY id DESC").fetchall()
    return jsonify([row_to_dict(r) for r in rows])


@app.post("/api/vendors")
def create_vendor():
    data = request.get_json(force=True)
    required = ["name", "category", "contact", "phone", "tax_id", "rating"]
    missing = [k for k in required if not str(data.get(k, "")).strip()]
    if missing:
        return jsonify({"error": f"缺少欄位: {', '.join(missing)}"}), 400
    db = get_db()
    cur = db.execute(
        "INSERT INTO vendors (name, category, contact, phone, tax_id, rating) VALUES (?,?,?,?,?,?)",
        (
            data["name"].strip(),
            data["category"].strip(),
            data["contact"].strip(),
            data["phone"].strip(),
            data["tax_id"].strip(),
            str(data["rating"]).strip(),
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM vendors WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(row_to_dict(row)), 201


@app.put("/api/vendors/<int:vendor_id>")
def update_vendor(vendor_id):
    data = request.get_json(force=True)
    db = get_db()
    exists = db.execute("SELECT id FROM vendors WHERE id = ?", (vendor_id,)).fetchone()
    if not exists:
        return jsonify({"error": "找不到廠商"}), 404
    db.execute(
        """
        UPDATE vendors SET name=?, category=?, contact=?, phone=?, tax_id=?, rating=?
        WHERE id=?
        """,
        (
            data.get("name", "").strip(),
            data.get("category", "").strip(),
            data.get("contact", "").strip(),
            data.get("phone", "").strip(),
            data.get("tax_id", "").strip(),
            str(data.get("rating", "")).strip(),
            vendor_id,
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM vendors WHERE id = ?", (vendor_id,)).fetchone()
    return jsonify(row_to_dict(row))


@app.delete("/api/vendors/<int:vendor_id>")
def delete_vendor(vendor_id):
    db = get_db()
    try:
        cur = db.execute("DELETE FROM vendors WHERE id = ?", (vendor_id,))
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "此廠商已有材料進出貨紀錄，無法刪除（請先刪除相關進出貨紀錄）"}), 409
    if cur.rowcount == 0:
        return jsonify({"error": "找不到廠商"}), 404
    return jsonify({"ok": True})


# ---------- Materials ----------
@app.get("/api/materials")
def list_materials():
    q = request.args.get("q", "").strip()
    db = get_db()
    base = """
        SELECT m.*, v.name AS vendor_name, v.contact AS vendor_contact, v.phone AS vendor_phone,
               v.tax_id AS vendor_tax_id, v.category AS vendor_category, v.rating AS vendor_rating,
               (m.in_qty - m.out_qty) AS stock
        FROM materials_log m
        JOIN vendors v ON m.vendor_id = v.id
    """
    if q:
        like = f"%{q}%"
        rows = db.execute(
            base
            + """
            WHERE m.order_no LIKE ? OR m.date LIKE ? OR m.material_name LIKE ? OR m.unit LIKE ? OR v.name LIKE ?
            ORDER BY m.date DESC, m.id DESC
            """,
            (like, like, like, like, like),
        ).fetchall()
    else:
        rows = db.execute(base + " ORDER BY m.date DESC, m.id DESC").fetchall()
    return jsonify([row_to_dict(r) for r in rows])


@app.get("/api/materials/<int:material_id>")
def get_material(material_id):
    db = get_db()
    row = db.execute(
        """
        SELECT m.*, v.name AS vendor_name, v.contact AS vendor_contact, v.phone AS vendor_phone,
               v.tax_id AS vendor_tax_id, v.category AS vendor_category, v.rating AS vendor_rating,
               (m.in_qty - m.out_qty) AS stock
        FROM materials_log m
        JOIN vendors v ON m.vendor_id = v.id
        WHERE m.id = ?
        """,
        (material_id,),
    ).fetchone()
    if not row:
        return jsonify({"error": "找不到資料"}), 404
    return jsonify(row_to_dict(row))


@app.post("/api/materials")
def create_material():
    data = request.get_json(force=True)
    required = ["order_no", "date", "material_name", "unit", "in_qty", "out_qty", "safety_stock", "unit_price", "vendor_id"]
    missing = [k for k in required if str(data.get(k, "")).strip() == ""]
    if missing:
        return jsonify({"error": f"缺少欄位: {', '.join(missing)}"}), 400
    db = get_db()
    vendor = db.execute("SELECT id FROM vendors WHERE id = ?", (data["vendor_id"],)).fetchone()
    if not vendor:
        return jsonify({"error": "廠商不存在"}), 400
    cur = db.execute(
        """
        INSERT INTO materials_log
        (order_no, date, material_name, unit, in_qty, out_qty, safety_stock, unit_price, vendor_id, reconciled)
        VALUES (?,?,?,?,?,?,?,?,?,?)
        """,
        (
            data["order_no"].strip(),
            data["date"].strip(),
            data["material_name"].strip(),
            data["unit"].strip(),
            float(data["in_qty"]),
            float(data["out_qty"]),
            float(data["safety_stock"]),
            float(data["unit_price"]),
            int(data["vendor_id"]),
            1 if data.get("reconciled") in (1, True, "1", "true") else 0,
        ),
    )
    db.commit()
    return get_material(cur.lastrowid)


@app.put("/api/materials/<int:material_id>")
def update_material(material_id):
    data = request.get_json(force=True)
    db = get_db()
    exists = db.execute("SELECT id FROM materials_log WHERE id = ?", (material_id,)).fetchone()
    if not exists:
        return jsonify({"error": "找不到資料"}), 404
    vendor = db.execute("SELECT id FROM vendors WHERE id = ?", (data.get("vendor_id"),)).fetchone()
    if not vendor:
        return jsonify({"error": "廠商不存在"}), 400
    db.execute(
        """
        UPDATE materials_log
        SET order_no=?, date=?, material_name=?, unit=?, in_qty=?, out_qty=?, safety_stock=?, unit_price=?, vendor_id=?, reconciled=?
        WHERE id=?
        """,
        (
            data.get("order_no", "").strip(),
            data.get("date", "").strip(),
            data.get("material_name", "").strip(),
            data.get("unit", "").strip(),
            float(data.get("in_qty", 0)),
            float(data.get("out_qty", 0)),
            float(data.get("safety_stock", 0)),
            float(data.get("unit_price", 0)),
            int(data.get("vendor_id")),
            1 if data.get("reconciled") in (1, True, "1", "true") else 0,
            material_id,
        ),
    )
    db.commit()
    return get_material(material_id)


@app.patch("/api/materials/<int:material_id>/reconciled")
def toggle_reconciled(material_id):
    data = request.get_json(force=True)
    db = get_db()
    exists = db.execute("SELECT id FROM materials_log WHERE id = ?", (material_id,)).fetchone()
    if not exists:
        return jsonify({"error": "找不到資料"}), 404
    value = 1 if data.get("reconciled") in (1, True, "1", "true") else 0
    db.execute("UPDATE materials_log SET reconciled=? WHERE id=?", (value, material_id))
    db.commit()
    return get_material(material_id)


@app.delete("/api/materials/<int:material_id>")
def delete_material(material_id):
    db = get_db()
    cur = db.execute("DELETE FROM materials_log WHERE id = ?", (material_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "找不到資料"}), 404
    return jsonify({"ok": True})


# ---------- Petty cash ----------
@app.get("/api/petty-cash")
def list_petty_cash():
    q = request.args.get("q", "").strip()
    db = get_db()
    if q:
        like = f"%{q}%"
        rows = db.execute(
            """
            SELECT * FROM petty_cash
            WHERE date LIKE ? OR type LIKE ? OR item LIKE ? OR handler LIKE ? OR note LIKE ?
            ORDER BY date DESC, id DESC
            """,
            (like, like, like, like, like),
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM petty_cash ORDER BY date DESC, id DESC").fetchall()
    items = [row_to_dict(r) for r in rows]
    income = sum(r["amount"] for r in items if r["type"] == "收入")
    expense = sum(r["amount"] for r in items if r["type"] == "支出")
    return jsonify({"items": items, "summary": {"income": income, "expense": expense, "balance": income - expense}})


@app.post("/api/petty-cash")
def create_petty_cash():
    data = request.get_json(force=True)
    required = ["date", "type", "item", "amount", "handler"]
    missing = [k for k in required if str(data.get(k, "")).strip() == ""]
    if missing:
        return jsonify({"error": f"缺少欄位: {', '.join(missing)}"}), 400
    if data["type"] not in ("收入", "支出"):
        return jsonify({"error": "類型必須是 收入 或 支出"}), 400
    db = get_db()
    cur = db.execute(
        "INSERT INTO petty_cash (date, type, item, amount, handler, note) VALUES (?,?,?,?,?,?)",
        (
            data["date"].strip(),
            data["type"].strip(),
            data["item"].strip(),
            float(data["amount"]),
            data["handler"].strip(),
            data.get("note", "").strip(),
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM petty_cash WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(row_to_dict(row)), 201


@app.put("/api/petty-cash/<int:entry_id>")
def update_petty_cash(entry_id):
    data = request.get_json(force=True)
    db = get_db()
    exists = db.execute("SELECT id FROM petty_cash WHERE id = ?", (entry_id,)).fetchone()
    if not exists:
        return jsonify({"error": "找不到資料"}), 404
    if data.get("type") not in ("收入", "支出"):
        return jsonify({"error": "類型必須是 收入 或 支出"}), 400
    db.execute(
        "UPDATE petty_cash SET date=?, type=?, item=?, amount=?, handler=?, note=? WHERE id=?",
        (
            data.get("date", "").strip(),
            data.get("type", "").strip(),
            data.get("item", "").strip(),
            float(data.get("amount", 0)),
            data.get("handler", "").strip(),
            data.get("note", "").strip(),
            entry_id,
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM petty_cash WHERE id = ?", (entry_id,)).fetchone()
    return jsonify(row_to_dict(row))


@app.delete("/api/petty-cash/<int:entry_id>")
def delete_petty_cash(entry_id):
    db = get_db()
    cur = db.execute("DELETE FROM petty_cash WHERE id = ?", (entry_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "找不到資料"}), 404
    return jsonify({"ok": True})


# ---------- Equipment rentals ----------
@app.get("/api/rentals")
def list_rentals():
    q = request.args.get("q", "").strip()
    db = get_db()
    if q:
        like = f"%{q}%"
        rows = db.execute(
            """
            SELECT * FROM equipment_rentals
            WHERE equipment_name LIKE ? OR borrower LIKE ? OR borrow_date LIKE ? OR status LIKE ?
            ORDER BY borrow_date DESC, id DESC
            """,
            (like, like, like, like),
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM equipment_rentals ORDER BY borrow_date DESC, id DESC").fetchall()
    return jsonify([row_to_dict(r) for r in rows])


@app.post("/api/rentals")
def create_rental():
    data = request.get_json(force=True)
    required = ["equipment_name", "borrower", "borrow_date", "status"]
    missing = [k for k in required if str(data.get(k, "")).strip() == ""]
    if missing:
        return jsonify({"error": f"缺少欄位: {', '.join(missing)}"}), 400
    if data["status"] not in ("借出中", "已歸還"):
        return jsonify({"error": "狀態必須是 借出中 或 已歸還"}), 400
    db = get_db()
    cur = db.execute(
        "INSERT INTO equipment_rentals (equipment_name, borrower, borrow_date, status) VALUES (?,?,?,?)",
        (data["equipment_name"].strip(), data["borrower"].strip(), data["borrow_date"].strip(), data["status"].strip()),
    )
    db.commit()
    row = db.execute("SELECT * FROM equipment_rentals WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(row_to_dict(row)), 201


@app.put("/api/rentals/<int:rental_id>")
def update_rental(rental_id):
    data = request.get_json(force=True)
    db = get_db()
    exists = db.execute("SELECT id FROM equipment_rentals WHERE id = ?", (rental_id,)).fetchone()
    if not exists:
        return jsonify({"error": "找不到資料"}), 404
    if data.get("status") not in ("借出中", "已歸還"):
        return jsonify({"error": "狀態必須是 借出中 或 已歸還"}), 400
    db.execute(
        "UPDATE equipment_rentals SET equipment_name=?, borrower=?, borrow_date=?, status=? WHERE id=?",
        (
            data.get("equipment_name", "").strip(),
            data.get("borrower", "").strip(),
            data.get("borrow_date", "").strip(),
            data.get("status", "").strip(),
            rental_id,
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM equipment_rentals WHERE id = ?", (rental_id,)).fetchone()
    return jsonify(row_to_dict(row))


@app.delete("/api/rentals/<int:rental_id>")
def delete_rental(rental_id):
    db = get_db()
    cur = db.execute("DELETE FROM equipment_rentals WHERE id = ?", (rental_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "找不到資料"}), 404
    return jsonify({"ok": True})


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
