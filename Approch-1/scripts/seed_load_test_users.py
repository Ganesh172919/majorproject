"""Create disposable load-test users; refuse the real project ledger.

The fixture deliberately shares one test-only password hash to avoid spending
minutes seeding accounts. Every HTTP login still verifies PBKDF2 at 600k rounds.
The credentials manifest stays beside the explicitly selected test database.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import sys

ROOT=Path(__file__).resolve().parents[2]
DEFAULT_DB=ROOT/'Approch-1/database/claims_decision.db'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',type=Path,required=True)
    p.add_argument('--count',type=int,default=1000)
    args=p.parse_args()
    target=args.db.resolve()
    if target==DEFAULT_DB.resolve() or (target.exists() and DEFAULT_DB.exists() and target.samefile(DEFAULT_DB)):
        p.error('Refusing to seed the default database; use a disposable copy.')
    if not 1<=args.count<=10000:p.error('--count must be between 1 and 10000')
    target.parent.mkdir(parents=True,exist_ok=True)
    manifest=target.with_suffix('.load-users.json')
    if manifest.exists():p.error('This fixture has already been seeded; use its existing manifest.')
    os.environ['DATABASE_PATH']=str(target)
    sys.path.insert(0,str(ROOT/'Approch-1'))
    from src.database import init_db,get_connection,hash_password
    init_db()
    password=secrets.token_urlsafe(24)
    stored=hash_password(password)
    prefix='load_'+secrets.token_hex(4)+'_'
    users=[prefix+str(i).zfill(4) for i in range(args.count)]
    with get_connection() as conn:
        conn.executemany('INSERT INTO users (username,full_name,role,email,password_hash) VALUES (?,?,?,?,?)',
          [(n,'Synthetic load tester','Load Test Analyst',n+'@example.invalid',stored) for n in users])
    result=dict(disposable=True,db=str(target),generated_utc=datetime.now(timezone.utc).isoformat(),
                count=len(users),usernames=users,password=password,
                password_fixture_scope='Shared test hash; HTTP verification still uses 600k PBKDF2 iterations.')
    manifest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(seeded_users=len(users),db=str(target),private_fixture=str(manifest)),indent=2))


if __name__=='__main__':main()
