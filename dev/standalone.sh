#!/bin/bash
# Fails when a built ekg needs a library that does not come with the system.
#   dev/standalone.sh BINARY
set -euo pipefail
case "$(uname -s)" in
  Linux) needs="$(readelf -d "$1" | grep NEEDED || true)"; extra="$needs" ;;
  Darwin) needs="$(otool -L "$1" | tail -n +2)"; extra="$(grep -vE '^\s*(/usr/lib|/System/Library)/' <<<"$needs" || true)" ;;
  *) needs="$(dumpbin //nologo //dependents "$1" | grep -iE '^\s+\S+\.dll\s*$' | tr -d ' \r')"
     # ucrtbase and api-ms-win-crt would be there on Windows 10, but VCRUNTIME140 is not.
     extra="$(grep -viE '^(kernel32|ws2_32|bcrypt|crypt32|advapi32|user32|ntdll|api-ms-win-core-[a-z0-9-]+)\.dll$' <<<"$needs" || true)" ;;
esac
echo "needs: ${needs:-nothing}"
if [ -n "$extra" ]; then echo "not part of the system: $extra" >&2; exit 1; fi
