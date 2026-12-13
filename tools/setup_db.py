"""One-command database setup:   python -m tools.setup_db

Applies every migrations/*.sql file once, in order (tracked in table schema_migrations).
Needs DATABASE_URL (use the Neon *pooled* connection string). Safe to run again.
"""
import os, sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass
import psycopg

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


def main(url=None):
    url = url or os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL is not set. Copy the pooled connection string from the Neon dashboard into .env")
    kw = {"connect_timeout": 10, "prepare_threshold": None, "autocommit": True}
    if "sslmode=" not in url:
        kw["sslmode"] = "require"
    with psycopg.connect(url, **kw) as conn:
        conn.execute("create table if not exists schema_migrations(name text primary key, applied_at timestamptz default now())")
        done = {r[0] for r in conn.execute("select name from schema_migrations")}
        for f in sorted(MIGRATIONS.glob("*.sql")):
            if f.name in done:
                print(f"skip   {f.name}")
                continue
            with conn.transaction():
                conn.execute(f.read_text(encoding="utf-8"))
                conn.execute("insert into schema_migrations(name) values (%s)", (f.name,))
            print(f"applied {f.name}")
    print("database ready")


if __name__ == "__main__":
    main()
