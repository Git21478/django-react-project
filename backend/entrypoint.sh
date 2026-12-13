#!/bin/bash
set -e

if [ "$#" -gt 0 ]; then
    exec "$@"
fi

python manage.py collectstatic --noinput
python manage.py migrate --noinput

SEED_DB=$(echo "${SEED_DB:-false}" | tr '[:upper:]' '[:lower:]')
if [ "$SEED_DB" = "true" ]; then
    DUMP_FILE=db_dumps/db_dump_for_quickstart.sql
    if [ ! -f "$DUMP_FILE" ]; then
        echo "SEED_DB=true, но $DUMP_FILE не найден" >&2
        exit 1
    fi

    DOMAIN_COUNT=$(psql -w -v ON_ERROR_STOP=1 -h database -U ${POSTGRES_USER} -d ${POSTGRES_DB} -t -A -c "SELECT (SELECT count(*) FROM users_user) + (SELECT count(*) FROM products_product) + (SELECT count(*) FROM products_brand) + (SELECT count(*) FROM products_category) + (SELECT count(*) FROM products_review) + (SELECT count(*) FROM products_cart) + (SELECT count(*) FROM products_cartproduct) + (SELECT count(*) FROM products_favorite);")
    DOMAIN_COUNT=$(echo "$DOMAIN_COUNT" | tr -d '[:space:]')
    echo "Domain rows before seed: '$DOMAIN_COUNT'"

    if [ "$DOMAIN_COUNT" -eq 0 ]; then
        python manage.py seed_media

        echo "Seeding database from $DUMP_FILE..."
        psql -w -v ON_ERROR_STOP=1 --single-transaction -h database -U ${POSTGRES_USER} -d ${POSTGRES_DB} < "$DUMP_FILE"
        echo "Database seed complete."
    else
        echo "Database already contains domain data; skipping seed."
    fi
fi


exec gunicorn -c gunicorn.py --bind 0.0.0.0:8000 config.wsgi:application