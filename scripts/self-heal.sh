#!/usr/bin/env bash
# Delete one frontend pod and show that Kubernetes replaces it.
set -euo pipefail
cd "$(dirname "$0")/.."
show() { kubectl -n shoplite get pods -l app=frontend -o wide; }
echo "== Before"; show
bash scripts/watch-availability.sh > /tmp/availability.txt & WATCH=$!
trap 'kill "$WATCH" 2>/dev/null || true' EXIT
sleep 3
POD=$(kubectl -n shoplite get pods -l app=frontend -o jsonpath='{.items[0].metadata.name}')
echo "== Killing $POD"
kubectl -n shoplite delete pod "$POD" --grace-period=0 --force 2>/dev/null
sleep 2
echo "== Two seconds later"; show
kubectl -n shoplite rollout status deployment/frontend --timeout=180s
echo "== After recovery"; show
sleep 3; kill "$WATCH"; wait "$WATCH" || true
echo "== Availability during the test"; tail -1 /tmp/availability.txt
