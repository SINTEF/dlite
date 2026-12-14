#!/usr/bin/env bash
#
# Run a command and retry it with increasing delays if it fails.
#
# Usage: retry.sh [-n ATTEMPTS] [-d DELAY] COMMAND [ARGS...]
#
# Options:
#   -n ATTEMPTS  Maximum number of attempts (default: 5).
#   -d DELAY     Delay in seconds before the first retry (default: 30).
#                The delay before retry number k is k*DELAY.
#
# Returns the exit status of the last attempt.
#
# Useful for commands that depend on external services that may fail
# temporarily, e.g. signing with cosign against the public sigstore
# services.
#
# Example:
#   retry.sh -n 3 -d 10 cosign sign --yes ghcr.io/org/image@sha256:...

set -u

attempts=5
delay=30

while getopts "n:d:h" opt; do
  case $opt in
    n) attempts=$OPTARG ;;
    d) delay=$OPTARG ;;
    h) sed -n '3,/^$/s/^# \{0,1\}//p' "$0"; exit 0 ;;
    *) echo "Usage: $0 [-n ATTEMPTS] [-d DELAY] COMMAND [ARGS...]" >&2; exit 2 ;;
  esac
done
shift $((OPTIND - 1))

if [ $# -eq 0 ]; then
  echo "Usage: $0 [-n ATTEMPTS] [-d DELAY] COMMAND [ARGS...]" >&2
  exit 2
fi

for ((attempt = 1; ; attempt++)); do
  "$@"
  status=$?
  if [ $status -eq 0 ]; then
    exit 0
  elif [ $attempt -ge $attempts ]; then
    echo "retry.sh: '$*' failed after $attempt attempts" >&2
    exit $status
  fi
  wait_s=$((attempt * delay))
  echo "retry.sh: '$*' failed with status $status (attempt $attempt of" \
       "$attempts), retrying in ${wait_s}s" >&2
  sleep $wait_s
done
