import sqlite3

def init_db():
    conn = sqlite3.connect('fitness.db')
    c = conn.cursor()

    # Users table
    c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        user_id TEXT PRIMARY KEY,
        name TEXT,
        age INTEGER,
        gender TEXT,
        height_cm REAL,
        weight_kg REAL,
        bmi REAL,
        goal TEXT,
        activity_level TEXT,
        created_at TEXT
    )
    ''')

    # Weekly progress table
    c.execute('''
    CREATE TABLE IF NOT EXISTS weekly_progress (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        week_number INTEGER,
        weight_kg REAL,
        workouts_done INTEGER,
        sleep_hours REAL,
        pain TEXT,
        advice TEXT,
        recorded_at TEXT,
        FOREIGN KEY(user_id) REFERENCES users(user_id)
    )
    ''')
    conn.commit()
    conn.close()
    print("Initialized database 'fitness.db'")

if __name__ == "__main__":
    init_db()
