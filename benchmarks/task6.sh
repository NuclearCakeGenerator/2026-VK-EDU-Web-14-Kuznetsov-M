#!/usr/bin/env bash
set -euo pipefail

nginx_url=${NGINX_URL:-http://localhost}
wsgi_url=${WSGI_URL:-http://localhost:8081}
requests=${REQUESTS:-5000}
concurrency=${CONCURRENCY:-20}
cached_url="$nginx_url/benchmark/cached/?run=$(date +%s)-$$"
sample_dir=$(mktemp -d)
trap 'rm -f "$sample_dir/static" "$sample_dir/response" "$sample_dir/headers"; rmdir "$sample_dir"' EXIT

curl -fsS "$nginx_url/sample.html" -o "$sample_dir/static"
for url in "$wsgi_url/sample.html" "$wsgi_url/benchmark/dynamic/" \
    "$nginx_url/benchmark/dynamic/" "$cached_url"; do
    curl -fsS "$url" -o "$sample_dir/response"
    cmp "$sample_dir/static" "$sample_dir/response"
done

curl -fsS -D "$sample_dir/headers" "$cached_url" -o /dev/null
grep -Eiq '^X-Cache-Status: HIT' "$sample_dir/headers"

printf 'Document size: %s bytes\n' "$(wc -c < "$sample_dir/static")"
run() {
    printf '\n=== %s ===\n' "$1"
    ab -n "$requests" -c "$concurrency" -H 'Accept-Encoding: identity' "$2"
}

run '1. Static file via nginx' "$nginx_url/sample.html"
run '2. Static file via Gunicorn' "$wsgi_url/sample.html"
run '3. Dynamic document via Gunicorn' "$wsgi_url/benchmark/dynamic/"
run '4. Dynamic document via nginx and Gunicorn, cache disabled' "$nginx_url/benchmark/dynamic/"
run '5. Dynamic document via nginx, cache hit' "$cached_url"
