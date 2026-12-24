#!/bin/bash
# Run the SDLC guard with whichever Python 3.10+ this machine has.
# Exit 0 is a decision and 2 is a blocked call; anything else means this
# interpreter is missing or unusable, so try the next one.
IFS= read -r -d '' event
# On Windows, python3 is often only a shortcut to the Microsoft Store.
case "$OSTYPE" in
  msys* | cygwin*) names="python py python3" ;;
  *) names="python3 python" ;;
esac
for python in $names; do
  printf '%s' "$event" | "$python" -I -S -B "${0%/*}/../sdlc/sdlc.py" hook
  code=$?
  if [ "$code" -eq 0 ] || [ "$code" -eq 2 ]; then
    exit "$code"
  fi
done
echo "The SDLC guard needs Python 3.10 or newer on PATH." >&2
exit 2
