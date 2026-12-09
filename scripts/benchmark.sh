#!/bin/sh
set -eu

nginx_url=${NGINX_URL:-http://127.0.0.1}
wsgi_url=${WSGI_URL:-http://127.0.0.1:8081}
requests=${AB_REQUESTS:-5000}
concurrency=${AB_CONCURRENCY:-20}
cache_url="$nginx_url/benchmark-cached/?run=$(date +%s)"

printf 'ApacheBench: %s запросов, параллельность %s; %s %s\n' "$requests" "$concurrency" "$(uname -s)" "$(uname -m)"
for url in "$nginx_url/sample.html" "$wsgi_url/sample.html" "$wsgi_url/benchmark/" "$nginx_url/benchmark/" "$cache_url"; do
    size=$(curl -fsS "$url" | wc -c | tr -d '[:space:]')
    printf 'Размер %s: %s байт\n' "$url" "$size"
    [ "$size" -eq 4146 ]
done
curl -fsS -D - -o /dev/null "$cache_url" | tr -d '\r' | grep -i '^X-Cache: HIT$'

run() {
    printf '\n%s\n' "$1"
    ab -n "$requests" -c "$concurrency" "$2"
}

run '1. Статика через nginx' "$nginx_url/sample.html"
run '2. Статика напрямую через Gunicorn' "$wsgi_url/sample.html"
run '3. Динамика напрямую через Gunicorn' "$wsgi_url/benchmark/"
run '4. Динамика через nginx без кеша' "$nginx_url/benchmark/"
run '5. Динамика через nginx с прогретым кешем' "$cache_url"
