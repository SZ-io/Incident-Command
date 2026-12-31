#!/bin/sh
# The tests that use the database, on a throwaway Postgres in Docker. CI runs this too.
# Arguments go to pytest: sh scripts/test_postgres.sh tests/test_store.py
set -eu
cd "$(dirname "$0")/.."

# The same major version as Neon. Change the tag and the digest together.
IMAGE=postgres:18.7-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5

# The name and the traps come first, so Ctrl+C at any later moment removes the container.
container="ic-test-postgres-$$"
trap 'docker rm --force --volumes "$container" >/dev/null 2>&1 || true' EXIT
trap 'exit 1' HUP INT TERM
docker run --detach --rm --name "$container" \
  --env POSTGRES_PASSWORD=test --env POSTGRES_DB=ic_test \
  --tmpfs /var/lib/postgresql --publish 127.0.0.1::5432 "$IMAGE" >/dev/null

# Over TCP: while the image sets itself up, Postgres answers on its socket only.
tries=0
until docker exec "$container" pg_isready --quiet --host 127.0.0.1; do
  tries=$((tries + 1))
  [ "$tries" -lt 60 ] || { echo "Postgres did not start" >&2; exit 1; }
  sleep 0.5
done
port=$(docker port "$container" 5432/tcp | head -n 1 | sed 's/.*://')
TEST_POSTGRES_URL="postgresql://postgres:test@127.0.0.1:$port/ic_test" uv run pytest "$@"
