"""
app.py
Library Book Circulation and Overdue Register.

Flask backend serving:
  - GET  /                     -> the main page
  - GET  /api/records          -> list records (supports ?q= search and ?status= filter)
  - POST /api/records          -> add a new issue record (server-validated)
  - PUT  /api/records/<id>     -> update a record, e.g. mark it returned (server-validated)
  - GET  /api/records/<id>     -> fetch a single record (used to prove 404 handling)

Every derived value (status, days_overdue) is computed here, on the server,
from the raw dates in the database -- never trusted from the client and never
stored redundantly. That is what keeps the register trustworthy: there is only
one place a status could be wrong, and it is recalculated every time it is read.
"""

from datetime import date, datetime
from flask import Flask, jsonify, request, render_template

from database import init_db, get_connection

app = Flask(__name__)

LOAN_PERIOD_DAYS = 14  # ASSUMPTION (see README) -- not stated in the brief


# ---------- helpers ----------

def parse_date(value):
    """Parse an ISO date string (YYYY-MM-DD). Returns a date object or raises ValueError."""
    return datetime.strptime(value, "%Y-%m-%d").date()


def derive_status_and_overdue(due_date_str, return_date_str, today=None):
    """
    Compute status and days_overdue from raw dates. This is the single source
    of truth for these two derived values -- recomputed on every read so it
    can never drift from the underlying dates (Task 3 requirement).
    """
    today = today or date.today()
    due = parse_date(due_date_str)

    if return_date_str:
        returned = parse_date(return_date_str)
        if returned > due:
            return "Returned late", 0
        return "Returned", 0

    if today > due:
        return "Overdue", (today - due).days

    return "Issued", 0


def row_to_dict(row):
    status, days_overdue = derive_status_and_overdue(row["due_date"], row["return_date"])
    return {
        "issue_id": row["issue_id"],
        "book_id": row["book_id"],
        "title": row["title"],
        "member_name": row["member_name"],  # may be None -- frontend must handle this (Task 4)
        "issue_date": row["issue_date"],
        "due_date": row["due_date"],
        "return_date": row["return_date"],
        "status": status,
        "days_overdue": days_overdue,
    }


def validate_record(data, is_update=False):
    """
    Server-side validation (Task 3). Returns a list of human-readable error
    messages; an empty list means the record is valid. Nothing is trusted
    from the client -- this runs regardless of what the frontend already checked.
    """
    errors = []

    def required_text(field):
        val = data.get(field)
        if val is None or str(val).strip() == "":
            errors.append(f"'{field}' is required.")
            return None
        return str(val).strip()

    book_id = required_text("book_id")
    title = required_text("title")

    # member_name is intentionally allowed to be blank/absent -- Task 1's
    # "missing value" awkward case must be a record the app can legitimately
    # hold, not one it rejects.
    member_name = data.get("member_name")
    if member_name is not None:
        member_name = str(member_name).strip() or None

    issue_date_str = data.get("issue_date")
    due_date_str = data.get("due_date")
    return_date_str = data.get("return_date") or None

    issue_date = due_date = return_date = None

    if not issue_date_str:
        errors.append("'issue_date' is required.")
    else:
        try:
            issue_date = parse_date(issue_date_str)
        except ValueError:
            errors.append("'issue_date' must be a valid date (YYYY-MM-DD).")

    if not due_date_str:
        errors.append("'due_date' is required.")
    else:
        try:
            due_date = parse_date(due_date_str)
        except ValueError:
            errors.append("'due_date' must be a valid date (YYYY-MM-DD).")

    if issue_date and due_date and due_date < issue_date:
        errors.append("'due_date' cannot be before 'issue_date'.")

    if return_date_str:
        try:
            return_date = parse_date(return_date_str)
        except ValueError:
            errors.append("'return_date' must be a valid date (YYYY-MM-DD).")
        if issue_date and return_date and return_date < issue_date:
            errors.append("'return_date' cannot be before 'issue_date'.")

    return errors, {
        "book_id": book_id,
        "title": title,
        "member_name": member_name,
        "issue_date": issue_date_str,
        "due_date": due_date_str,
        "return_date": return_date_str,
    }


# ---------- routes: page ----------

@app.route("/")
def index():
    return render_template("index.html")


# ---------- routes: API ----------

@app.route("/api/records", methods=["GET"])
def list_records():
    q = (request.args.get("q") or "").strip().lower()
    status_filter = (request.args.get("status") or "").strip()

    conn = get_connection()
    rows = conn.execute("SELECT * FROM issues ORDER BY issue_id DESC").fetchall()
    conn.close()

    records = [row_to_dict(r) for r in rows]

    if q:
        records = [
            r for r in records
            if q in r["title"].lower()
            or q in r["book_id"].lower()
            or q in (r["member_name"] or "").lower()
        ]

    if status_filter and status_filter != "All":
        records = [r for r in records if r["status"] == status_filter]

    return jsonify({"records": records, "count": len(records)})


@app.route("/api/records/<int:issue_id>", methods=["GET"])
def get_record(issue_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM issues WHERE issue_id = ?", (issue_id,)).fetchone()
    conn.close()
    if row is None:
        return jsonify({"error": f"No record found with issue_id {issue_id}."}), 404
    return jsonify(row_to_dict(row))


@app.route("/api/records", methods=["POST"])
def create_record():
    data = request.get_json(silent=True) or {}
    errors, clean = validate_record(data)
    if errors:
        return jsonify({"errors": errors}), 400

    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO issues (book_id, title, member_name, issue_date, due_date, return_date)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (clean["book_id"], clean["title"], clean["member_name"],
         clean["issue_date"], clean["due_date"], clean["return_date"]),
    )
    conn.commit()
    new_id = cur.lastrowid
    row = conn.execute("SELECT * FROM issues WHERE issue_id = ?", (new_id,)).fetchone()
    conn.close()

    return jsonify(row_to_dict(row)), 201


@app.route("/api/records/<int:issue_id>", methods=["PUT"])
def update_record(issue_id):
    conn = get_connection()
    existing = conn.execute("SELECT * FROM issues WHERE issue_id = ?", (issue_id,)).fetchone()
    if existing is None:
        conn.close()
        return jsonify({"error": f"No record found with issue_id {issue_id}."}), 404

    data = request.get_json(silent=True) or {}
    # Merge with existing values so a partial update (e.g. just setting return_date) still validates as a whole record.
    merged = {
        "book_id": data.get("book_id", existing["book_id"]),
        "title": data.get("title", existing["title"]),
        "member_name": data.get("member_name", existing["member_name"]),
        "issue_date": data.get("issue_date", existing["issue_date"]),
        "due_date": data.get("due_date", existing["due_date"]),
        "return_date": data.get("return_date", existing["return_date"]),
    }

    errors, clean = validate_record(merged, is_update=True)
    if errors:
        conn.close()
        return jsonify({"errors": errors}), 400

    conn.execute(
        """UPDATE issues
           SET book_id = ?, title = ?, member_name = ?, issue_date = ?, due_date = ?, return_date = ?
           WHERE issue_id = ?""",
        (clean["book_id"], clean["title"], clean["member_name"],
         clean["issue_date"], clean["due_date"], clean["return_date"], issue_id),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM issues WHERE issue_id = ?", (issue_id,)).fetchone()
    conn.close()

    # status/days_overdue are recalculated automatically here because row_to_dict
    # always derives them fresh -- this is Task 3's "recalculate ... automatically" requirement.
    return jsonify(row_to_dict(row))


@app.route("/api/stats", methods=["GET"])
def stats():
    """Most-borrowed titles -- lets the librarian see demand at a glance."""
    conn = get_connection()
    rows = conn.execute(
        """SELECT title, COUNT(*) as times_issued
           FROM issues GROUP BY title ORDER BY times_issued DESC, title ASC LIMIT 5"""
    ).fetchall()
    conn.close()
    return jsonify({"most_borrowed": [dict(r) for r in rows]})


if __name__ == "__main__":
    init_db(reset=False)
    app.run(debug=True, host="0.0.0.0", port=5000)
