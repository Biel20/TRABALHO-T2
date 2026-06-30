import os, time, json
import redis, psycopg2
from prometheus_client import Counter, start_http_server

STREAM = 'notifications:stream'
GROUP = 'notif-workers'
CONSUMER = os.environ.get('WORKER_ID', 'worker-1')
WEBHOOK_URL = os.environ.get('WEBHOOK_URL', 'http://httpbin.org/post')
events_processed = Counter(
    'events_processed_total',
    'Total de eventos processados pelo worker',
    ['type', 'channel']
)

r = redis.Redis(host=os.environ.get('REDIS_HOST','redis'), port=6379, decode_responses=True)

def get_db():
    return psycopg2.connect(
        host=os.environ.get('DB_HOST','db'),
        dbname=os.environ.get('POSTGRES_DB','notifdb'),
        user=os.environ.get('POSTGRES_USER','postgres'),
        password=os.environ.get('POSTGRES_PASSWORD','postgres')
    )

# Cria consumer group (ignora erro se já existe)
def setup_group():
    try:
        r.xgroup_create(STREAM, GROUP, id='0', mkstream=True)
        print(f'Consumer group "{GROUP}" criado')
    except redis.exceptions.ResponseError as e:
        if 'BUSYGROUP' in str(e):
            print(f'Consumer group "{GROUP}" já existe')

def process_event(event_id, fields):
    etype = fields.get('type', 'INFO')
    payload = fields.get('payload', '{}')
    channel = 'log'

    if etype in ('INFO', 'WARNING'):
        print(f'[LOG] {etype}: {payload}')
        channel = 'log'
    elif etype in ('ERROR', 'CRITICAL'):
     try:
        import requests

        max_tentativas = 3

        for tentativa in range(max_tentativas):
            try:
                response = requests.post(
                    WEBHOOK_URL,
                    json={
                        'type': etype,
                        'payload': payload
                    },
                    timeout=5
                )

                print(
                    f'[WEBHOOK] {etype} enviado '
                    f'(status={response.status_code})'
                )

                break

            except Exception as erro:
                print(
                    f'[WEBHOOK] tentativa {tentativa+1} falhou: {erro}'
                )

                if tentativa < max_tentativas - 1:
                    time.sleep(2 ** tentativa)

     except Exception as e:
        print(f'[WEBHOOK] erro geral: {e}')

    channel = 'webhook'

    # Persiste no Postgres
    conn = get_db(); cur = conn.cursor()
    cur.execute("INSERT INTO events (event_type, payload, channel) VALUES (%s, %s::jsonb, %s)",
                (etype, json.dumps({'data': payload}), channel))
    conn.commit(); cur.close(); conn.close()
    
    events_processed.labels(
        type=etype,
        channel=channel
    ).inc()

    
    r.xack(STREAM, GROUP, event_id)
    print(f'XACK {event_id}')

setup_group()

start_http_server(8000)

print(
    f'Worker "{CONSUMER}" aguardando eventos no stream...'
)

while True:
    try:
        # XREADGROUP lê mensagens não entregues a este consumer
        # '>' = apenas novas mensagens
        messages = r.xreadgroup(GROUP, CONSUMER, {STREAM: '>'}, count=10, block=5000)
        if messages:
            for stream_name, msgs in messages:
                for msg_id, fields in msgs:
                    process_event(msg_id, fields)
    except Exception as e:
        print(f'Erro: {e}'); time.sleep(2)