from flask import Flask, render_template, request, jsonify
import sqlite3

app = Flask(__name__)
DB = "books.db"


def get_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS books (
            isbn    TEXT PRIMARY KEY,
            title   TEXT NOT NULL,
            copyright TEXT,
            edition TEXT,
            price   REAL NOT NULL,
            quantity INTEGER NOT NULL
        )
    """)
    # Seed sample data
    sample = [
        ("1", "Harry Potter",     "2005", "1st", 595.00, 3),
        ("2", "Lord of the Rings","2004", "3rd", 999.00, 10),
        ("3", "Java Programming", "2010", "JPE", 549.00, 2),
        ("4", "The Notebook",     "1999", "US",  750.00, 11),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO books VALUES (?,?,?,?,?,?)", sample
    )
    conn.commit()
    conn.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/books")
def get_books():
    conn = get_conn()
    books = conn.execute("SELECT * FROM books ORDER BY CAST(isbn AS INTEGER)").fetchall()
    conn.close()
    rows = []
    grand_total = 0
    for b in books:
        total = b["price"] * b["quantity"]
        grand_total += total
        rows.append({
            "isbn": b["isbn"], "title": b["title"],
            "copyright": b["copyright"], "edition": b["edition"],
            "price": b["price"], "quantity": b["quantity"],
            "total": total
        })
    return jsonify({"books": rows, "grand_total": grand_total})


@app.route("/api/search", methods=["POST"])
def search():
    isbn = request.json.get("isbn", "").strip()
    if not isbn:
        return jsonify({"status": "error", "message": "Please enter an ISBN# to search."})
    conn = get_conn()
    book = conn.execute("SELECT * FROM books WHERE isbn = ?", (isbn,)).fetchone()
    conn.close()
    if book:
        return jsonify({
            "status": "found",
            "message": "ITEM IS FOUND",
            "book": {
                "isbn": book["isbn"], "title": book["title"],
                "copyright": book["copyright"], "edition": book["edition"],
                "price": book["price"], "quantity": book["quantity"]
            }
        })
    return jsonify({"status": "not_found", "message": "ITEM NOT FOUND"})


@app.route("/api/add", methods=["POST"])
def add():
    data = request.json
    isbn = data.get("isbn", "").strip()
    title = data.get("title", "").strip()
    if not isbn or not title:
        return jsonify({"status": "error", "message": "NO RECORD TO ADD"})
    conn = get_conn()
    existing = conn.execute("SELECT isbn FROM books WHERE isbn = ?", (isbn,)).fetchone()
    if existing:
        conn.close()
        return jsonify({"status": "exists", "message": "RECORD ALREADY EXISTS"})
    try:
        conn.execute(
            "INSERT INTO books VALUES (?,?,?,?,?,?)",
            (isbn, title, data.get("copyright"), data.get("edition"),
             float(data.get("price", 0)), int(data.get("quantity", 0)))
        )
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": "RECORD SUCCESSFULLY SAVED"})
    except Exception as e:
        conn.close()
        return jsonify({"status": "error", "message": str(e)})


@app.route("/api/edit", methods=["POST"])
def edit():
    data = request.json
    isbn = data.get("isbn", "").strip()
    title = data.get("title", "").strip()
    if not isbn or not title:
        return jsonify({"status": "error", "message": "NO RECORD TO EDIT"})
    conn = get_conn()
    existing = conn.execute("SELECT isbn FROM books WHERE isbn = ?", (isbn,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"status": "not_found", "message": "ISBN# IS NOT FOUND"})
    conn.execute(
        "UPDATE books SET title=?, copyright=?, edition=?, price=?, quantity=? WHERE isbn=?",
        (title, data.get("copyright"), data.get("edition"),
         float(data.get("price", 0)), int(data.get("quantity", 0)), isbn)
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "message": "RECORD SUCCESSFULLY UPDATED"})


@app.route("/api/delete", methods=["POST"])
def delete():
    isbn = request.json.get("isbn", "").strip()
    if not isbn:
        return jsonify({"status": "error", "message": "Please search for a record first."})
    conn = get_conn()
    existing = conn.execute("SELECT isbn FROM books WHERE isbn = ?", (isbn,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"status": "not_found", "message": "ITEM NOT FOUND"})
    conn.execute("DELETE FROM books WHERE isbn = ?", (isbn,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "message": "RECORD SUCCESSFULLY DELETED"})


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
