#!/bin/sh
# The tests of Centauri, or of an app, on another database than a fork of Cepheus: every apptest.Start that names none
# opens a database of its own there. Run it in Centauri's folder, or in an app's (with deps/www-celestial/centauri).
#   tools/suite-on.sh sqlite [cesia test args...]
#   tools/suite-on.sh postgres://postgres@127.0.0.1:5432/postgres --allow net=127.0.0.1:5432
#   tools/suite-on.sh mysql://root:pw@127.0.0.1:3306/mysql --allow net=127.0.0.1:3306
# It writes the line testDatabase of apptest.ce for the run (in an app, the line of cesia.lock that checks it too), and
# writes both back after. Each test makes its own schema (PostgreSQL) or database (MySQL), named t, the second it was
# made, _ and 8 hexadecimal digits: drop them after.
set -e
url=$1; shift
f=src/apptest/apptest.ce
lock=
if [ ! -f "$f" ]; then
  f=deps/www-celestial/centauri/src/apptest/apptest.ce
  lock=cesia.lock
fi
[ -f "$f" ] || { echo "suite-on: no apptest.ce here"; exit 1; }
keep=$(mktemp -d)
cp "$f" "$keep/apptest.ce"
[ -z "$lock" ] || cp "$lock" "$keep/cesia.lock"
trap 'cp "$keep/apptest.ce" "$f"; [ -z "$lock" ] || cp "$keep/cesia.lock" "$lock"; rm -rf "$keep"' EXIT
trap 'exit 130' INT TERM
said=$(printf '%s' "$url" | sed 's/[&#\\]/\\&/g')
sed -i "s#^testDatabase = missing\$#testDatabase = \"$said\"#" "$f"
grep -q "^testDatabase = \"" "$f" || { echo "suite-on: no line testDatabase = missing in $f"; exit 1; }
if [ -n "$lock" ]; then
  was=$(b2sum -l 256 "$keep/apptest.ce" | cut -d' ' -f1)
  now=$(b2sum -l 256 "$f" | cut -d' ' -f1)
  sed -i "s#$f blake2:$was#$f blake2:$now#" "$lock"
fi
cesia test "$@"
