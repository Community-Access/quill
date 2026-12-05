from pathlib import Path

import psycopg


def migrate(dsn, target=None):
    with psycopg.connect(dsn) as db:
        db.execute("SELECT pg_advisory_xact_lock(682435191)")
        db.execute("CREATE TABLE IF NOT EXISTS schema_version(version int PRIMARY KEY)")
        installed = {r[0] for r in db.execute("SELECT version FROM schema_version")}
        for path in sorted(Path(__file__).with_name("migrations").glob("*.sql")):
            version = int(path.stem)
            if version in installed or (target is not None and version > target):
                continue
            db.execute(path.read_text())
            db.execute("INSERT INTO schema_version VALUES (%s)", (version,))
