import os, sqlite3
APP_DIR = os.path.expanduser('~/.managersquare')
DB_PATH = os.path.join(APP_DIR, 'manager.db')
EXPORT_DIR = os.path.join(APP_DIR, 'exports')

SCHEMA = '''
CREATE TABLE IF NOT EXISTS team_members(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT DEFAULT '',
    hourly_rate REAL DEFAULT 0.0
);
CREATE TABLE IF NOT EXISTS tasks(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    owner_id INTEGER,
    urgency INTEGER DEFAULT 0,
    importance INTEGER DEFAULT 1,
    status TEXT DEFAULT 'todo',
    due_date TEXT,
    quadrant INTEGER DEFAULT 2
);
CREATE TABLE IF NOT EXISTS objectives(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    owner_id INTEGER,
    start_date TEXT,
    end_date TEXT
);
CREATE TABLE IF NOT EXISTS key_results(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    objective_id INTEGER NOT NULL,
    description TEXT NOT NULL,
    target REAL DEFAULT 100.0,
    current REAL DEFAULT 0.0
);
CREATE TABLE IF NOT EXISTS one_on_one(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL,
    date_str TEXT NOT NULL,
    mood TEXT DEFAULT '',
    highlights TEXT DEFAULT '',
    blockers TEXT DEFAULT '',
    commitments TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS nudges(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    reference TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS applied_nudges(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nudge_id INTEGER,
    applied_at TEXT,
    note TEXT DEFAULT ''
);
'''


def _connect() -> sqlite3.Connection:
    os.makedirs(APP_DIR, exist_ok=True)
    os.makedirs(EXPORT_DIR, exist_ok=True)
    return sqlite3.connect(DB_PATH)

def _migrate(conn):
    cur = conn.cursor()
    # Add objective_id to tasks if missing
    try:
        cur.execute("ALTER TABLE tasks ADD COLUMN objective_id INTEGER")
        conn.commit()
    except Exception:
        pass
    # Create skills table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS skills(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL,
        skill TEXT NOT NULL,
        level INTEGER DEFAULT 2
    );""")
    # Team health
    cur.execute("""
    CREATE TABLE IF NOT EXISTS team_health(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        week TEXT NOT NULL,
        item_code TEXT NOT NULL,
        score INTEGER NOT NULL
    );""")
    # GVA map
    cur.execute("""
    CREATE TABLE IF NOT EXISTS gva_map(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL,
        dimension TEXT NOT NULL,
        score REAL NOT NULL,
        UNIQUE(member_id, dimension)
    );""")
    conn.commit()

def init_db(seed_nudges: list):
    conn = _connect()
    cur = conn.cursor()
    cur.executescript(SCHEMA)
    conn.commit()
    _migrate(conn)
    # Seed team
    if cur.execute("SELECT COUNT(*) FROM team_members").fetchone()[0] == 0:
        cur.executemany("INSERT INTO team_members(name, role, hourly_rate) VALUES(?,?,?)", [
            ("Alex Kumar", "Manager", 1500.0),
            ("Priya Sharma", "Senior Engineer", 1200.0),
            ("Rohit Verma", "Engineer", 900.0),
            ("Sara Iyer", "Designer", 1000.0),
        ])
    # Seed nudges
    if cur.execute("SELECT COUNT(*) FROM nudges").fetchone()[0] == 0:
        cur.executemany("INSERT INTO nudges(code,title,category,description,reference) VALUES(?,?,?,?,?)",
            [(n['code'], n['title'], n['category'], n['description'], n['reference']) for n in seed_nudges])
    # Seed skills
    if cur.execute("SELECT COUNT(*) FROM skills").fetchone()[0] == 0:
        mids = [r[0] for r in cur.execute("SELECT id FROM team_members").fetchall()]
        rows = []
        for mid in mids:
            rows.extend([(mid,"Python",3),(mid,"Communication",4),(mid,"Planning",3)])
        cur.executemany("INSERT INTO skills(member_id,skill,level) VALUES(?,?,?)", rows)
    # Seed GVA
    dims = ["Delivery","Communication","Systems","Coaching","Innovation"]
    for (mid,) in cur.execute("SELECT id FROM team_members").fetchall():
        for d in dims:
            cur.execute("INSERT OR IGNORE INTO gva_map(member_id,dimension,score) VALUES(?,?,?)", (mid, d, 0.5))
    conn.commit()
    conn.close()

def query(sql: str, params: tuple = ()):
    conn = _connect(); cur = conn.cursor()
    cur.execute(sql, params); rows = cur.fetchall(); conn.close(); return rows

def execute(sql: str, params: tuple = ()):
    conn = _connect(); cur = conn.cursor()
    cur.execute(sql, params); conn.commit(); lid = cur.lastrowid; conn.close(); return lid

def executemany(sql: str, seq_params: list):
    conn = _connect(); cur = conn.cursor()
    cur.executemany(sql, seq_params); conn.commit(); conn.close()

def export_markdown(filename: str, content: str) -> str:
    path = os.path.join(EXPORT_DIR, filename)
    with open(path, 'w', encoding='utf-8') as f: f.write(content)
    return path
