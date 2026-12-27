#!/usr/bin/env bash
# Usage: bash scripts/load-test.sh normal | high | gradual [result-name] [seconds]
set -euo pipefail
cd "$(dirname "$0")/.."
PROFILE="${1:-gradual}"; NAME="${2:-$PROFILE}"; SECONDS_TO_RUN="${3:-120}"
URL="${URL:-http://localhost:30080}"
case "$PROFILE" in
  normal)  LOAD=(-u 3 -r 1 -t "${SECONDS_TO_RUN}s") ;;
  high)    LOAD=(-u 30 -r 10 -t "${SECONDS_TO_RUN}s") ;;
  gradual) LOAD=() ;;
  *) echo "Choose normal, high or gradual"; exit 1 ;;
esac
mkdir -p loadtest/results
docker run --rm --network host --user "$(id -u):$(id -g)" -e HOME=/tmp -e PROFILE="$PROFILE" \
  -v "$PWD/loadtest:/mnt/locust" locustio/locust:2.48.0 \
  -f /mnt/locust/locustfile.py --headless --host "$URL" "${LOAD[@]}" \
  --only-summary --exit-code-on-error 0 \
  --csv "/mnt/locust/results/$NAME" --html "/mnt/locust/results/$NAME.html"
echo "Results saved in loadtest/results/ ($NAME.html and $NAME CSV files)"
