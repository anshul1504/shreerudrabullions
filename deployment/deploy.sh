#!/usr/bin/env bash
# Update the live server to the latest code. Run on the server from the project folder:
#   bash deployment/deploy.sh
# It backs up the database first and stops on the first error.
set -euo pipefail
cd "$(dirname "$0")/.."

stamp=$(date +%Y%m%d-%H%M%S)
mkdir -p ../backups
if [ -f db.sqlite3 ]; then cp db.sqlite3 "../backups/db-$stamp.sqlite3"; fi
.venv/bin/python manage.py dumpdata --natural-foreign --exclude contenttypes --exclude auth.permission \
    -o "../backups/data-$stamp.json"
echo "Backup saved in ../backups (stamp $stamp)"

git fetch origin
git checkout "${BRANCH:-ecommerce-v2}"
git pull --ff-only origin "${BRANCH:-ecommerce-v2}"
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python manage.py migrate --noinput
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python manage.py check --deploy

echo "Done. Now restart the app (e.g. sudo systemctl restart shreerudra, or Restart in the panel)."
