import sqlite3

sql_path = r"run_0\run\eplusout.sql"
conn = sqlite3.connect(sql_path)
cursor = conn.cursor()

print("=== BUILDING AREA ===")
cursor.execute("""
    SELECT RowName, ColumnName, Units, Value
    FROM TabularDataWithStrings
    WHERE TableName = 'Building Area'
""")
for row in cursor.fetchall():
    print(" ", row)

print("\n=== END USES (what energy is being used) ===")
cursor.execute("""
    SELECT RowName, ColumnName, Units, Value
    FROM TabularDataWithStrings
    WHERE TableName = 'End Uses'
""")
for row in cursor.fetchall():
    print(" ", row)

print("\n=== ZONE SUMMARY ===")
cursor.execute("""
    SELECT RowName, ColumnName, Units, Value
    FROM TabularDataWithStrings
    WHERE TableName = 'Zone Summary'
    LIMIT 20
""")
for row in cursor.fetchall():
    print(" ", row)

print("\n=== HVAC SIZING ===")
cursor.execute("""
    SELECT RowName, ColumnName, Units, Value
    FROM TabularDataWithStrings
    WHERE ReportName = 'HVACSizingSummary'
    LIMIT 10
""")
for row in cursor.fetchall():
    print(" ", row)

conn.close()
