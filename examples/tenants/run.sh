#!/bin/sh
# A database for each tenant on a server of Cepheus, end to end: a server whose databases close after 2 s unused, the
# app on it (app.ce, TenantDatabases own), 5 tenants signed up, a note written and read in each, their databases
# closed, the notes read again; it prints "5 tenants: ok" and stops the server. Run it in this folder once its deps are
# in place (cesia pkg install; from Centauri's checkout, tools/example.sh examples/tenants). CESIA and CEPHEUS name the
# commands when they are not cesia and cepheus on the PATH; DB_PORT and APP_PORT the ports, 7490 and 8490.
set -eu
cd "$(dirname "$0")"
CESIA=${CESIA:-cesia}
CEPHEUS=${CEPHEUS:-cepheus}
DB_PORT=${DB_PORT:-7490}
PORT=${APP_PORT:-8490}
origin="http://127.0.0.1:$PORT"
dir=$(mktemp -d)
app=""
server=""

stop() {
  if [ -n "$app" ]; then kill "$app" 2>/dev/null || true; wait "$app" 2>/dev/null || true; fi
  if [ -n "$server" ]; then kill "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true; fi
  rm -rf "$dir"
}
trap stop EXIT
trap 'exit 1' INT TERM

fail() {
  echo "run.sh: $1" >&2
  for log in server app; do
    if [ -s "$dir/$log.log" ]; then echo "--- the $log's last lines:" >&2; tail -n 15 "$dir/$log.log" >&2; fi
  done
  exit 1
}

# waits up to $2 seconds for the command $1 to succeed
within() {
  n=0
  until sh -c "$1" >/dev/null 2>&1; do
    n=$((n + 1))
    [ "$n" -le "$(($2 * 5))" ] || return 1
    sleep 0.2
  done
}

# 1. The server: the platform's database; each tenant's, t-<id>, added by the app at its sign-up and closed after 2 s
# that nobody uses it. A token for the app (the platform and every t-*), and an admin's, which adds the databases
# through a connection to the platform's (it reads it).
"$CEPHEUS" cluster init tenants --dir "$dir" >/dev/null
awk -v port="$DB_PORT" '
  /^name = "main"$/ { print "name = \"platform\""; next }
  /^listen = / { print "listen = \"127.0.0.1:" port "\""; next }
  { print }
  /^\[storage\]$/ { print "idle_close = 2" }' "$dir/cluster.toml" > "$dir/cluster.new"
mv "$dir/cluster.new" "$dir/cluster.toml"
"$CEPHEUS" token add app --database platform=write --database 't-*=write' --config "$dir/cluster.toml" > "$dir/app.token"
"$CEPHEUS" token add boss --database platform=read --admin --config "$dir/cluster.toml" > "$dir/admin.token"
"$CEPHEUS" serve --config "$dir/cluster.toml" > "$dir/server.log" 2>&1 &
server=$!
within "test -S '$dir/run/.s.cepheus.$DB_PORT'" 20 || fail "the server of Cepheus did not start"

# 2. The app, through the server's Unix socket: its tenants' databases are named from the platform's (t-<id>), and a
# connection unused for 1 s is closed, so that the server may close the database.
APP_PORT=$PORT APP_ORIGIN=$origin APP_DATABASE_URL="cepheus://127.0.0.1:$DB_PORT/platform?socket=$dir/run" \
  APP_CEPHEUS_TOKEN=$(cat "$dir/app.token") APP_CEPHEUS_ADMIN_TOKEN=$(cat "$dir/admin.token") APP_TENANT_DATABASES=own \
  APP_TENANT_IDLE=1 "$CESIA" do serve > "$dir/app.log" 2>&1 &
app=$!
within "curl -s -o /dev/null '$origin/auth/me'" 60 || fail "the app did not start"

# 3. Five tenants: each signs up (its team, its database), writes a note and reads it.
call() {  # call TENANT METHOD PATH [BODY]: the answer's body, the tenant's session in its cookie jar
  curl -s -f -b "$dir/jar-$1" -c "$dir/jar-$1" -X "$2" -H "Origin: $origin" -H "Content-Type: application/json" \
    ${4:+--data "$4"} "$origin$3"
}
for i in 1 2 3 4 5; do
  call "$i" POST /auth/signup "{\"Email\":\"owner$i@example.com\",\"Password\":\"correct horse $i$i$i\",\"Name\":\"Owner $i\",\"Tenant\":\"Team $i\"}" \
    > /dev/null || fail "tenant $i could not sign up"
  call "$i" POST /notes "{\"Text\":\"the note of team $i\"}" > /dev/null || fail "tenant $i could not write its note"
  call "$i" GET /notes | grep -q "the note of team $i" || fail "tenant $i did not read its note"
done

# 4. Unused, the app closes its connections (1 s) and the server the databases (2 s): it says so in its log.
within "test \$(grep -c 'database t-[0-9]* closed' '$dir/server.log') -ge 5" 30 || fail "the tenants' databases did not close"

# 5. Read again: each database opens again at its tenant's request, with its note, and no other team's.
for i in 1 2 3 4 5; do
  got=$(call "$i" GET /notes) || fail "tenant $i could not read again"
  echo "$got" | grep -q "the note of team $i" || fail "tenant $i lost its note: $got"
  [ "$(echo "$got" | grep -o 'the note of team' | wc -l)" -eq 1 ] || fail "tenant $i reads another's note: $got"
done
echo "5 tenants: ok"
