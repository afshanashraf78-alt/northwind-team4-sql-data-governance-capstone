#!/usr/bin/env python3
"""Execute a project SQL file with Python's built-in sqlite3 and print result sets."""
from pathlib import Path
import argparse
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = {
    'business_analysis': ROOT / 'sql' / 'business_analysis.sql',
    'data_quality_audit': ROOT / 'sql' / 'data_quality_audit.sql',
}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('script', choices=SCRIPTS, help='Which SQL script to run')
args = parser.parse_args()
source = SCRIPTS[args.script].read_text(encoding='utf-8')
con = sqlite3.connect(ROOT / 'data' / 'northwind.db')
con.row_factory = sqlite3.Row
buffer = ''
for line in source.splitlines():
    buffer += line + '\n'
    if sqlite3.complete_statement(buffer):
        statement = buffer.strip()
        buffer = ''
        if not statement or all(not ln.strip() or ln.lstrip().startswith('--') for ln in statement.splitlines()):
            continue
        cur = con.execute(statement)
        print(f'\nSQL> {" ".join(statement.split())[:180]}')
        if cur.description:
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            print(' | '.join(cols))
            for row in rows:
                print(' | '.join('' if v is None else str(v) for v in row))
            print(f'({len(rows)} row(s))')
if buffer.strip() and not all(not ln.strip() or ln.lstrip().startswith('--') for ln in buffer.splitlines()):
    raise RuntimeError('Trailing SQL is incomplete')
con.close()
