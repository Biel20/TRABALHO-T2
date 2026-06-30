import os, time
import redis, psycopg2
from flask import Flask, request, jsonify
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

events_received = Counter(
    'events_received_total',
    'Total de eventos recebidos'
)

r = redis.Redis(
    host=os.environ.get('REDIS_HOST','redis'),
    port=6379,
    decode_responses=True
)

def get_db():
    return psycopg2.connect(
        host=os.environ.get('DB_HOST','db'),
        dbname=os.environ.get('POSTGRES_DB','notifdb'),
        user=os.environ.get('POSTGRES_USER','postgres'),
        password=os.environ.get('POSTGRES_PASSWORD','postgres')
    )

def init_db():
    conn = get_db(); cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id SERIAL PRIMARY KEY,
            event_type VARCHAR(50) NOT NULL,
            payload JSONB,
            channel VARCHAR(50),
            processed_at TIMESTAMP DEFAULT NOW()
        );
    """)
    conn.commit(); cur.close(); conn.close()

@app.route('/event', methods=['POST'])
def post_event():
    data = request.get_json()
    
    events_received.inc()
    
    etype = data.get('type', 'INFO')
    payload = data.get('payload', {})
    # XADD adiciona ao stream com ID automático (*)
    event_id = r.xadd('notifications:stream', {
        'type': etype,
        'payload': str(payload)
    })
    return jsonify({'event_id': event_id, 'type': etype})

@app.route('/events')
def get_events():
    etype = request.args.get('type')
    limit = int(request.args.get('limit', 50))
    offset = int(request.args.get('offset', 0))

    conn = get_db()
    cur = conn.cursor()

    # Conta total de registros
    if etype:
        cur.execute("SELECT COUNT(*) FROM events WHERE event_type=%s", (etype,))
    else:
        cur.execute("SELECT COUNT(*) FROM events")

    total = cur.fetchone()[0]

    # Busca paginada
    if etype:
        cur.execute("""
            SELECT * FROM events
            WHERE event_type=%s
            ORDER BY processed_at DESC
            LIMIT %s OFFSET %s
        """, (etype, limit, offset))
    else:
        cur.execute("""
            SELECT * FROM events
            ORDER BY processed_at DESC
            LIMIT %s OFFSET %s
        """, (limit, offset))

    rows = cur.fetchall()

    cur.close()
    conn.close()

    return jsonify({
        "total": total,
        "limit": limit,
        "offset": offset,
        "events": [
            {
                'id': r[0],
                'type': r[1],
                'payload': r[2],
                'channel': r[3],
                'at': str(r[4])
            }
            for r in rows
        ]
    })

@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {
        'Content-Type': CONTENT_TYPE_LATEST
    }
    
@app.route('/health')
def health(): return 'ok'

if __name__ == '__main__':
    time.sleep(3); init_db()
    app.run(host='0.0.0.0', port=5000)