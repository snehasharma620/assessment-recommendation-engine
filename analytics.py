print("START")

import mysql.connector
import pandas as pd

print("Imports OK")

try:
    print("Before connect")

    conn = mysql.connector.connect(
        host="127.0.0.1",
        port=3306,
        user="root",
        password="Sneha@123",
        database="assessment_db",
        connection_timeout=5
    )

    print("Connected")

    # Create cursor
    cursor = conn.cursor()
    print("Cursor created")

    # Execute query
    cursor.execute("SELECT * FROM assessments")
    print("Query executed")
    cursor.execute("""
        SELECT query, COUNT(*) as total
        FROM search_history
        GROUP BY query
        ORDER BY total DESC
        LIMIT 5
        """)

    data = cursor.fetchall()

    # Fetch rows
    rows = cursor.fetchall()
    print("Rows fetched")

    # Column names
    columns = [desc[0] for desc in cursor.description]

    # Create DataFrame
    df = pd.DataFrame(rows, columns=columns)

    print("\n===== DATA =====")
    print(df)

    print("\n===== ASSESSMENT NAMES =====")
    print(df["assessment_name"])

    # Close connection
    cursor.close()
    conn.close()

    print("\nConnection closed")

except Exception as e:
    print("ERROR:")
    print(e)

print("END")