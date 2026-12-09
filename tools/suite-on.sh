#!/bin/sh
# The tests of Centauri, or of an app, on another database than a fork of Cepheus: every apptest.Start that names none
# opens a database of its own there. Run it in Centauri's folder or in an app's (its deps/www-celestial/centauri).
#   tools/suite-on.sh sqlite [cesia test args...]
#   tools/suite-on.sh postgres://postgres@127.0.0.1:5432/postgres --allow net=127.0.0.1:5432
#   tools/suite-on.sh mysql://root:pw@127.0.0.1:3306/mysql --allow net=127.0.0.1:3306
# It writes the line testDatabase of apptest.ce for the run, and writes it back after. Each test makes its own schema
# (PostgreSQL) or database (MySQL), named t and 12 hexadecimal digits: drop them after.
set -e
url=$1; shift
f=src/apptest/apptest.ce
[ -f "$f" ] || f=deps/www-celestial/centauri/src/apptest/apptest.ce
[ -f "$f" ] || { echo "suite-on: no apptest.ce here"; exit 1; }
cp "$f" "$f.keep"
trap 'mv "$f.keep" "$f"' EXIT INT TERM
sed -i "s#^testDatabase = missing\$#testDatabase = \"$url\"#" "$f"
grep -q "^testDatabase = \"$url\"" "$f" || { echo "suite-on: no line testDatabase = missing in $f"; exit 1; }
cesia test "$@"
