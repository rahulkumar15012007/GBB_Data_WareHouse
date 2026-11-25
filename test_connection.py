"""Quick check: can Python reach your MySQL table? Run:  python test_connection.py"""
import mysql.connector

conn = mysql.connector.connect(host="localhost", port=3306, user="root",
                               password="2025", database="gbb_data_warehouse")
print("Connected:", conn.is_connected())
cur = conn.cursor()
cur.execute("SELECT COUNT(*) FROM gbb_data_warehouse")
print("Rows in gbb_data_warehouse:", cur.fetchone()[0])
cur.execute("DESCRIBE gbb_data_warehouse")
for row in cur.fetchall():
    print(row[0], row[1])
conn.close()
