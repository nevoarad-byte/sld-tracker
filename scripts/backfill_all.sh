#!/usr/bin/env bash
# Backfill in batches and push after each one, so no archive is ever downloaded twice.
set -uo pipefail
stop=$(( $(date +%s) + ${MAX_MINUTES:-280} * 60 ))
while :; do
  python scripts/backfill.py --limit "${BATCH:-50}"; code=$?
  bash scripts/save.sh || exit 1
  [ $code -eq 3 ] || exit $code
  [ "$(date +%s)" -lt "$stop" ] || { echo "Time is up, the next run continues"; exit 0; }
done
