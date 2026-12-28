#!/bin/bash
# Builds the ekg that a release holds, for the system it runs on, and makes sure that it runs and
# needs nothing but that system. It goes to build/, next to the licence of the OpenSSL inside it.
set -euo pipefail
cd "$(dirname "$0")/.."
target=() name=ekg
case "$(uname -s)" in
  Linux) target=(--target x86_64-unknown-linux-musl) ;;
  Darwin) export MACOSX_DEPLOYMENT_TARGET=27.0 ;;
  *) name=ekg.exe ;;
esac
mkdir -p build
# `${target[@]+...}`: the bash of macOS calls an empty array unset.
blood build --release ${target[@]+"${target[@]}"} -o "build/$name"
cp vendor/openssl/LICENSE.txt build/OpenSSL-LICENSE.txt
dev/standalone.sh "build/$name"
"build/$name" version
