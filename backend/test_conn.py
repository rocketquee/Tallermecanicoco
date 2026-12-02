#!/usr/bin/env python3
import psycopg2
try:
    c = psycopg2.connect(
        host='apex-elite-db-jonnatanm20-c649.k.aivencloud.com',
        port=19151,
        user='avnadmin',
        dbname='defaultdb',
        sslmode='require',
        connect_timeout=10
    )
    print('CONEXION OK')
except Exception as e:
    print(f'ERROR: {e}')
