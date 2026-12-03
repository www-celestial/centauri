#!/bin/sh
# An example of Centauri on the code of this checkout: tools/example.sh examples/invoices runs cesia pkg install in the
# example, which puts in its deps/ what its cesia.toml asks, at their tags (Cepheus and its engine, Ceres, Centauri),
# then puts Centauri's own packages and tools from this checkout over the tagged ones, and writes their fingerprints in
# the example's cesia.lock: the example's tests and tools/shots.sh then run on the changes not yet tagged. A program
# takes Centauri with cesia pkg add alone; Centauri's own tests take Cepheus and Ceres with cesia pkg install.
set -e
cd "$(dirname "$0")/.."
here=$(pwd)
into=${1:?usage: tools/example.sh examples/NAME}
(cd "$into" && cesia pkg install)
own=$into/deps/www-celestial/centauri
rm -rf "$own"
mkdir -p "$own/src"
cp cesia.toml "$own/"
for p in src/*/; do cp -R "$p" "$own/src/"; done
cp -R tools "$own/"
find "$own/src" -name '*.test.ce' -delete
cd "$into" && cesia run --allow read,write "$here/tools/lock.ce"
