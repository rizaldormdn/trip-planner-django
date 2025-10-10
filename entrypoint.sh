#!/bin/bash
sleep 5

# Jalankan migrasi
echo "Running migrations..."
python manage.py migrate --noinput

# Jalankan server
echo "Starting Gunicorn..."
exec gunicorn truck_management.wsgi:application