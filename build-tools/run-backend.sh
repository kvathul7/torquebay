#!/usr/bin/env bash
# Starts the backend from compiled classes for fast iteration.
#   ./run-backend.sh <port> <data-dir>
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE/../backend"
export JAVA_HOME="${JAVA_HOME:-/c/Users/kvath/.jdks/jbr-21.0.11}"
PORT="${1:-8799}"
DATA="${2:-$HOME/.torquebay-dev-data}"
[ -f target/cp.txt ] || mvn -B -q dependency:build-classpath -Dmdep.outputFile=target/cp.txt
exec "$JAVA_HOME/bin/java.exe" -cp "target/classes;$(cat target/cp.txt)" \
  com.torquebay.workshop.GarageApplication --server.port="$PORT" --app.data-dir="$DATA"
