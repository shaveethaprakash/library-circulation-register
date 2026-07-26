import sqlite3
conn = sqlite3.connect("library.db")
cur = conn.execute("DELETE FROM issues WHERE title = 'PS' AND book_id = '121'")
print(f"Deleted {cur.rowcount} test record(s).")
conn.commit()
conn.close()