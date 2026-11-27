import sqlite3,sys,pathlib,json
from local_db import checked_database
src,dst=map(checked_database,sys.argv[1:3])
if not src.is_file() or dst.exists(): raise SystemExit('Origem ausente ou destino existente')
dst.parent.mkdir(parents=True,exist_ok=True)
with dst.open('xb'):
    pass
with sqlite3.connect(src.as_uri()+'?mode=ro',uri=True) as a, sqlite3.connect(dst) as b:
    a.backup(b)
    if b.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise SystemExit('Backup inconsistente')
print(json.dumps({'database_backup':str(dst),'integrity':'ok'}))
