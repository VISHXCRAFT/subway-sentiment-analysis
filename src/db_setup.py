import duckdb
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'subway_de.duckdb')

def get_connection():
    return duckdb.connect(DB_PATH)

def setup_database():
    con = get_connection()

    con.execute("""
        CREATE TABLE IF NOT EXISTS stores (
            store_id        VARCHAR PRIMARY KEY,
            name            VARCHAR,
            state           VARCHAR,
            state_code      VARCHAR,
            city            VARCHAR,
            address         VARCHAR,
            postal_code     VARCHAR,
            subway_url      VARCHAR,
            maps_cid_url    VARCHAR,
            maps_full_url   VARCHAR,
            discovered_at   TIMESTAMP DEFAULT current_timestamp
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            review_id       VARCHAR PRIMARY KEY,
            store_id        VARCHAR,
            reviewer_name   VARCHAR,
            rating          INTEGER,
            review_text     VARCHAR,
            review_date     VARCHAR,
            language        VARCHAR,
            scraped_at      TIMESTAMP DEFAULT current_timestamp
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS scrape_log (
            store_id        VARCHAR,
            status          VARCHAR,
            reviews_scraped INTEGER DEFAULT 0,
            error_message   VARCHAR,
            attempted_at    TIMESTAMP DEFAULT current_timestamp
        )
    """)

    con.close()
    print("Database and tables created successfully.")

if __name__ == "__main__":
    setup_database()