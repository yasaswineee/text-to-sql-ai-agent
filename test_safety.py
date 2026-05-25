import sqlite3

import app


def assert_rejected(sql):
    try:
        app.validate_sql(sql)
    except ValueError:
        return
    raise AssertionError(f"Expected rejection for: {sql}")


def main():
    assert app.validate_sql("SELECT * FROM customers;").endswith(f"LIMIT {app.MAX_ROWS};")
    assert app.validate_sql("SELECT * FROM customers LIMIT 5;") == "SELECT * FROM customers LIMIT 5;"

    assert_rejected("SELECT * FROM customers; DROP TABLE customers;")
    assert_rejected("DELETE FROM customers;")
    assert_rejected("SELECT randomblob(999999999);")
    assert_rejected("SELECT load_extension('x');")
    assert_rejected("SELECT * FROM customers -- comment")

    df, error = app.run_sql("SELECT COUNT(*) AS total_customers FROM customers;")
    assert error is None, error
    assert int(df.iloc[0]["total_customers"]) == 50

    with sqlite3.connect("store.db") as conn:
        assert conn.execute("PRAGMA foreign_key_list(products)").fetchall()
        assert conn.execute("PRAGMA foreign_key_list(orders)").fetchall()
        assert conn.execute("PRAGMA foreign_key_list(reviews)").fetchall()

    print("Safety checks passed.")


if __name__ == "__main__":
    main()
