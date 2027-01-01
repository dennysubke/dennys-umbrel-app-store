set -eu
umask 077
python -m flask db upgrade
python /app/reader.py
unset BOOKLOGR_PASSWORD
exec gunicorn --workers 2 --bind 0.0.0.0:5000 reader:application
