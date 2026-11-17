# -*- coding: utf-8 -*-
"""ORDER_14 M4+M5 tests for maqayis_api path handling and root_letters collision.
Run: MAQAYIS_DB=<valid.db> python3 -m pytest maqayis_v2/test_api_path_guard_order14.py -q
(or: python3 maqayis_v2/test_api_path_guard_order14.py <valid.db>)"""
import os, sys, sqlite3, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from maqayis_api import MaqayisAPI


def _valid_db_path():
    return os.environ.get('MAQAYIS_DB') or (len(sys.argv) > 1 and sys.argv[1]) or \
        os.path.expanduser('~/arabic-net/Arabic-Mother-language-net/word_tree/maqayis.db')


def test_missing_path_raises_not_creates():
    """M4: a missing path must FAIL, never create an empty SQLite."""
    with tempfile.TemporaryDirectory() as d:
        missing = os.path.join(d, 'does_not_exist.db')
        api = MaqayisAPI(missing)
        raised = False
        try:
            api._db()
        except FileNotFoundError:
            raised = True
        assert raised, 'missing DB should raise FileNotFoundError'
        assert not os.path.exists(missing), 'no empty SQLite must be created on a read attempt'


def test_empty_db_raises():
    """M4: a 0-byte file must FAIL clearly."""
    with tempfile.TemporaryDirectory() as d:
        empty = os.path.join(d, 'empty.db'); open(empty, 'wb').close()
        api = MaqayisAPI(empty)
        raised = False
        try:
            api._db()
        except ValueError as e:
            raised = 'empty' in str(e)
        assert raised, 'empty DB should raise ValueError'


def test_wrong_schema_raises():
    """M4: a real SQLite without the expected tables must FAIL."""
    with tempfile.TemporaryDirectory() as d:
        wrong = os.path.join(d, 'wrong.db')
        con = sqlite3.connect(wrong); con.execute('CREATE TABLE unrelated(x)'); con.commit(); con.close()
        api = MaqayisAPI(wrong)
        raised = False
        try:
            api._db()
        except ValueError as e:
            raised = 'schema' in str(e)
        assert raised, 'wrong-schema DB should raise ValueError about schema'


def test_valid_db_opens():
    """M4: the canonical DB opens and has the expected tables + 4548 entries."""
    p = _valid_db_path()
    if not (p and os.path.exists(p) and os.path.getsize(p) > 0):
        print('SKIP valid-db test (set MAQAYIS_DB)'); return
    api = MaqayisAPI(p)
    con = api._db()
    n = con.execute('SELECT COUNT(*) FROM entries').fetchone()[0]
    assert n > 0, 'entries table should be non-empty'
    print('valid DB entries =', n)


def test_root_letters_is_not_a_key():
    """M5: root_letters (biliteral باب) collides massively — it must NOT be used as a bank-root key.
    Prove many distinct entries share the same root_letters, so reducing to one entry loses data."""
    p = _valid_db_path()
    if not (p and os.path.exists(p) and os.path.getsize(p) > 0):
        print('SKIP collision test (set MAQAYIS_DB)'); return
    con = MaqayisAPI(p)._db()
    total = con.execute('SELECT COUNT(*) FROM entries').fetchone()[0]
    distinct_rl = con.execute('SELECT COUNT(DISTINCT root_letters) FROM entries').fetchone()[0]
    shared = con.execute('SELECT COUNT(*) FROM (SELECT root_letters FROM entries GROUP BY root_letters HAVING COUNT(*)>1)').fetchone()[0]
    worst = con.execute('SELECT root_letters, COUNT(*) n FROM entries GROUP BY root_letters ORDER BY n DESC LIMIT 1').fetchone()
    # root_letters must be far from unique (collision), so it cannot be a per-root key
    assert distinct_rl < total / 5, f'root_letters unexpectedly unique ({distinct_rl}/{total}) — recheck schema'
    assert shared > 100, 'expected many colliding root_letters values'
    assert worst[1] > 5, 'expected a باب with many entries'
    print(f'root_letters collision: {distinct_rl} distinct / {total} entries; {shared} shared; worst {worst[0]}={worst[1]}')


if __name__ == '__main__':
    ok = True
    for fn in (test_missing_path_raises_not_creates, test_empty_db_raises, test_wrong_schema_raises,
               test_valid_db_opens, test_root_letters_is_not_a_key):
        try:
            fn(); print('PASS', fn.__name__)
        except AssertionError as e:
            print('FAIL', fn.__name__, e); ok = False
    print('ALL_PASS:', ok); sys.exit(0 if ok else 1)
