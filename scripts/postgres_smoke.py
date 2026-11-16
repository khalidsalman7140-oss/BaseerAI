"""Non-destructive PostgreSQL connection check. Supply DATABASE_URL in environment."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.db import engine
from sqlalchemy import text
if engine.dialect.name!='postgresql':raise SystemExit('Set a PostgreSQL DATABASE_URL, not SQLite.')
with engine.connect() as db:
    print('Connected:',db.execute(text('SHOW server_version')).scalar())
    assert db.execute(text('SELECT 1')).scalar()==1
print('Database connection verified; no user tables modified.')
