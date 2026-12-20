import sys
import threading
import time
import psycopg

host, port = sys.argv[1:]
with psycopg.connect(host=host, port=int(port), dbname='postgres', user='postgres') as conn:
    result = []
    def query():
        try:
            conn.execute('select pg_sleep(1)')
            result.append('completed')
        except psycopg.Error as exc:
            result.append(type(exc).__name__)
    worker = threading.Thread(target=query)
    worker.start()
    time.sleep(0.2)
    try:
        conn.cancel()
    except psycopg.Error:
        pass
    worker.join(timeout=5)
    assert not worker.is_alive(), 'consulta não terminou'
    assert result == ['completed'], f'cancelamento mudou de comportamento: {result}'
    print('BR-SOCKET-EX: cancelamento não interrompeu a consulta; REQUIRES_PG18')
