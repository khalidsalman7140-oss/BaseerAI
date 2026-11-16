import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.db import Session,cleanup,init_db
init_db()
with Session() as db:
    cleanup(db);db.commit()
print('Expired records and sessions removed. No image files are stored.')
