#!/usr/bin/env bash
set -o errexit

pip install -r requirements/base.txt
python manage.py collectstatic --noinput

# Older Render services start Gunicorn directly instead of running start.sh.
# Apply pending contact migrations before those instances serve the dashboard.
python manage.py migrate contact --noinput
