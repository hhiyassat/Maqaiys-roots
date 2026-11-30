# -*- coding: utf-8 -*-
"""Phase 0 (2026-11-30): MaqayisAPI opens the database read-only.
Run: python3 -m pytest maqayis_v2/test_api_readonly_phase0.py -q
Uses a temporary copy with the expected schema, so the real maqayis.db is never touched."""
import os, sys, sqlite3, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from maqayis_api import MaqayisAPI


def _make_db(path):
    con = sqlite3.connect(path)
    con.execute('CREATE TABLE entries(id INTEGER PRIMARY KEY, root_display TEXT)')
    con.execute('CREATE TABLE semantic_axes(id INTEGER PRIMARY KEY, entry_id INT)')
    con.execute("INSERT INTO entries VALUES (1, 'كتب')")
    con.commit(); con.close()


def test_api_connection_refuses_writes():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'm.db'); _make_db(p)
        before = open(p, 'rb').read()
        api = MaqayisAPI(p)
        con = api._db()
        assert con.execute('SELECT count(*) FROM entries').fetchone()[0] == 1   # reading works
        refused = False
        try:
            con.execute("INSERT INTO entries VALUES (2, 'x')")
        except sqlite3.OperationalError as e:
            refused = 'readonly' in str(e).lower()
        api.close()
        assert refused, 'MaqayisAPI connection must refuse writes'
        assert open(p, 'rb').read() == before, 'database bytes must be unchanged'


def test_counter_case_plain_connection_could_write():
    """Counter-case: the same write through a default connection succeeds, so the test above measures the mode."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'm.db'); _make_db(p)
        con = sqlite3.connect(p)
        con.execute("INSERT INTO entries VALUES (2, 'x')"); con.commit()
        assert con.execute('SELECT count(*) FROM entries').fetchone()[0] == 2
        con.close()


if __name__ == '__main__':
    test_api_connection_refuses_writes(); test_counter_case_plain_connection_could_write(); print('OK')
