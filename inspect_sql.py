import sqlite3
import os

# Point to one of your existing SQL files
sql_path = r"run_0\run\eplusout.sql"

conn = sqlite3.connect(sql_path)
cursor = conn.cursor()

print("=== ALL REPORT NAMES ===")
cursor.execute("SELECT DISTINCT ReportName FROM TabularDataWithStrings")
for row in cursor.fetchall():
    print(" ", row[0])

print("\n=== ALL TABLE NAMES (first 40) ===")
cursor.execute("SELECT DISTINCT TableName FROM TabularDataWithStrings LIMIT 40")
for row in cursor.fetchall():
    print(" ", row[0])

print("\n=== ROWS CONTAINING 'Energy' in RowName ===")
cursor.execute("""
    SELECT ReportName, TableName, RowName, ColumnName, Units, Value
    FROM TabularDataWithStrings
    WHERE RowName LIKE '%Energy%' OR ColumnName LIKE '%Energy%'
    LIMIT 30
""")
for row in cursor.fetchall():
    print(" ", row)

conn.close()