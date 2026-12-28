import datetime
import sys
import uuid
import psycopg
from psycopg.types.json import Jsonb

host, port = sys.argv[1:]
with psycopg.connect(host=host, port=int(port), dbname='postgres', user='postgres', prepare_threshold=0) as conn:
    with conn.cursor() as cur:
        cur.execute('SELECT count(*) FROM lab.fixture')
        assert cur.fetchone() == (1,)
        key = uuid.UUID('00000000-0000-4000-8000-000000000002')
        value = {'test': 'sintético', 'n': 7}
        timestamp = datetime.datetime(2024, 2, 1, tzinfo=datetime.timezone.utc)
        cur.execute('INSERT INTO lab.fixture VALUES (%s,%s,%s)', (key, Jsonb(value), timestamp), prepare=True)
        conn.commit()
        cur.execute('SELECT id,payload,created_at FROM lab.fixture WHERE id=%s', (key,), prepare=True)
        assert cur.fetchone() == (key, value, timestamp)
        cur.execute('DELETE FROM lab.fixture WHERE id=%s', (key,))
        conn.rollback()
        cur.execute('SELECT count(*) FROM lab.fixture WHERE id=%s', (key,))
        assert cur.fetchone() == (1,)
        try:
            cur.execute('INSERT INTO lab.fixture VALUES (%s,%s,%s)', (key, Jsonb(value), timestamp))
            raise AssertionError('colisão não detectada')
        except psycopg.errors.UniqueViolation:
            conn.rollback()
print('psycopg: prepare/bind, UUID, JSONB, timestamptz, commit, rollback e colisão OK')
