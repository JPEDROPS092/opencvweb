#!/bin/bash
# Script to run Django migrations safely

set -e

echo "Waiting for database to be ready..."
python << END
import sys
import time
import psycopg2
from decouple import config

max_retries = 30
retry_count = 0

while retry_count < max_retries:
    try:
        db_url = config('DATABASE_URL', default='')
        if 'postgres' in db_url:
            # Extract connection parameters from DATABASE_URL
            conn = psycopg2.connect(db_url)
            conn.close()
            print("Database is ready!")
            sys.exit(0)
        else:
            print("Using SQLite, no need to wait")
            sys.exit(0)
    except psycopg2.OperationalError:
        retry_count += 1
        print(f"Database not ready yet. Retry {retry_count}/{max_retries}...")
        time.sleep(2)

print("Could not connect to database after maximum retries")
sys.exit(1)
END

echo "Running database migrations..."
python manage.py migrate --noinput

echo "Creating cache table..."
python manage.py createcachetable || true

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Migrations completed successfully!"
