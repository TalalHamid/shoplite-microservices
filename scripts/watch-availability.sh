#!/usr/bin/env bash
# Open the shop twice a second and count failures. Press Ctrl+C to stop.
URL="${URL:-http://localhost:30080}"; ok=0; bad=0
finish() { echo; echo "Successful requests: $ok   Failed requests: $bad"; exit 0; }
trap finish INT TERM
while true; do
  page=$(curl -s --max-time 10 -w '\n%{http_code}' "$URL/" || true)
  code=${page##*$'\n'}
  version=$(sed -n 's/.*id="version">\([^<]*\)<.*/\1/p' <<<"$page")
  pod=$(sed -n 's/.*id="pod">\([^<]*\)<.*/\1/p' <<<"$page")
  if [ "$code" = 200 ]; then ok=$((ok + 1)); else bad=$((bad + 1)); fi
  echo "$(date +%T)  HTTP $code  version ${version:--}  ${pod:--}"
  sleep 0.5
done
