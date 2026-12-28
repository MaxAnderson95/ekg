#!/bin/bash
# Builds the static OpenSSL that ekg links, into vendor/openssl. Run it once before the first
# `blood build`. It needs a C compiler and Perl; on Linux musl-gcc (musl-tools), and on Windows a
# Visual Studio x64 prompt with NASM and a native Perl, run from Git Bash.
set -euo pipefail
version=3.5.10 # A long-term release: fixes come until April 2030.
sum=809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03

here="$(cd "$(dirname "$0")/.." && pwd)"
out="$here/vendor/openssl"
if [ "$(cat "$out/version" 2>/dev/null)" = "$version" ]; then echo "OpenSSL $version is there already"; exit 0; fi
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cd "$work"
curl -fsSLO "https://github.com/openssl/openssl/releases/download/openssl-$version/openssl-$version.tar.gz"
if command -v sha256sum >/dev/null; then echo "$sum  openssl-$version.tar.gz" | sha256sum -c -; else echo "$sum  openssl-$version.tar.gz" | shasum -a 256 -c -; fi
tar xzf "openssl-$version.tar.gz"
cd "openssl-$version"

# Without no-autoload-config it would obey an openssl.cnf at a fixed path of whatever machine it runs on.
options=(no-shared no-tests no-apps no-docs no-module no-legacy no-async no-autoload-config)
case "$(uname -s)" in
  Linux)
    # musl-gcc brings no kernel headers, which the last two want. Its code also links into a glibc build.
    CC=musl-gcc ./Configure linux-x86_64 "${options[@]}" -fPIC --openssldir=/etc/ssl no-secure-memory no-afalgeng
    make -j"$(nproc)" build_libs
    libs=(libssl.a libcrypto.a) ;;
  Darwin)
    # The oldest macOS that Blood builds for, so that it links into a build for any.
    export MACOSX_DEPLOYMENT_TARGET=15.0
    ./Configure darwin64-arm64-cc "${options[@]}" --openssldir=/etc/ssl
    make -j"$(sysctl -n hw.ncpu)" build_libs
    libs=(libssl.a libcrypto.a) ;;
  *)
    # Git Bash has a Perl of its own, which writes paths that nmake cannot read.
    /c/Strawberry/perl/bin/perl Configure VC-WIN64A "${options[@]}"
    nmake //nologo //S build_libs
    libs=(libssl.lib libcrypto.lib) ;;
esac
rm -rf "$out"
mkdir -p "$out/lib"
cp "${libs[@]}" "$out/lib/"
cp LICENSE.txt "$out/"
echo "$version" > "$out/version"
