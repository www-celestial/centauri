#!/bin/sh
# The files of Centauri on a real server of Cepheus (tools/files-on-cepheus.ce says what it checks): a server started in a
# temporary folder, its two databases and its tokens made, the checks run, the server stopped. CEPHEUS names the cepheus
# command (by default the one of the PATH), PORT its port on this machine (7419). It ends with 0 when every check holds.
#   CEPHEUS=../cepheus/_build/default/bin/main.exe tools/files-on-cepheus.sh
set -e
cd "$(dirname "$0")/.."
cepheus=${CEPHEUS:-cepheus}
port=${PORT:-7419}
command -v "$cepheus" > /dev/null || { echo "files-on-cepheus: no command $cepheus; set CEPHEUS to it" >&2; exit 1; }
at=$(mktemp -d)
server=
trap '[ -z "$server" ] || { kill "$server" 2> /dev/null || true; wait "$server" 2> /dev/null || true; }; rm -rf "$at"' EXIT
trap 'exit 130' INT TERM
mkdir -m 700 "$at/run" "$at/data"
cat > "$at/cluster.toml" <<EOF
[cluster]
name = "files"
id = "cph-c-0f11e50f11e50f11"
me = "srv1"

[[peer]]
name = "srv1"
address = "127.0.0.1:$port"

[clients]
socket = "$at/run"

[storage]
data = "$at/data"
cache = "64M"

[[database]]
name = "platform"

[[database]]
name = "shared"
EOF
CEPHEUS_TOKEN=$("$cepheus" token add app --database platform=write --database shared=write --database 't-*=write' --config "$at/cluster.toml" 2> /dev/null)
CEPHEUS_ADMIN=$("$cepheus" token add boss --database platform=read --admin --config "$at/cluster.toml" 2> /dev/null)
CEPHEUS_SOCKET=$at/run
export CEPHEUS_TOKEN CEPHEUS_ADMIN CEPHEUS_SOCKET
"$cepheus" serve --config "$at/cluster.toml" > "$at/log" 2>&1 &
server=$!
tries=0
until grep -q ready "$at/log"; do
  tries=$((tries + 1))
  if [ $tries -gt 100 ] || ! kill -0 "$server" 2> /dev/null; then cat "$at/log" >&2; exit 1; fi
  sleep 0.1
done
cesia run --allow native=cepheus,ffi=sodium,ffi=vips,net,env,read,write tools/files-on-cepheus.ce
