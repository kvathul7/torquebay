#!/usr/bin/env bash
#
# Builds the whole product: React UI -> Spring Boot JAR (with the UI inside)
# -> trimmed Java runtime -> Windows installer.
#
#   ./build-all.sh            full build including the installer
#   ./build-all.sh --no-installer   stop after the JAR and runtime
#
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"

export JAVA_HOME="${JAVA_HOME:-/c/Users/kvath/.jdks/jbr-21.0.11}"
JLINK_JDK="${JLINK_JDK:-$JAVA_HOME}"

SKIP_INSTALLER=0
[ "${1:-}" = "--no-installer" ] && SKIP_INSTALLER=1

say() { printf '\n\033[1;33m==> %s\033[0m\n' "$1"; }

# ---------------------------------------------------------------- 1. the UI
say "Building the React interface"
cd "$ROOT/frontend"
[ -d node_modules ] || npm ci
npm run build

say "Placing the built interface inside the backend JAR"
STATIC="$ROOT/backend/src/main/resources/static"
rm -rf "$STATIC"
mkdir -p "$STATIC"
cp -r "$ROOT/frontend/dist/." "$STATIC/"
echo "    $(find "$STATIC" -type f | wc -l) files staged"

# ------------------------------------------------------------ 2. the backend
say "Building the Spring Boot service (runs the test suite)"
cd "$ROOT/backend"
mvn -B clean package

JAR="$ROOT/backend/target/torquebay-backend.jar"
[ -f "$JAR" ] || { echo "Expected $JAR to exist"; exit 1; }
echo "    $(du -h "$JAR" | cut -f1) executable JAR"

# ------------------------------------------------------- 3. the Java runtime
say "Generating the trimmed Java 21 runtime with jlink"
RUNTIME="$ROOT/desktop/runtime"
rm -rf "$RUNTIME"
"$JLINK_JDK/bin/jlink.exe" \
  --add-modules java.base,java.compiler,java.desktop,java.instrument,java.management,\
java.naming,java.net.http,java.prefs,java.rmi,java.scripting,java.security.jgss,\
java.security.sasl,java.sql,java.sql.rowset,java.transaction.xa,java.xml,\
java.xml.crypto,jdk.crypto.ec,jdk.crypto.cryptoki,jdk.unsupported,jdk.jfr,\
jdk.localedata,jdk.zipfs,jdk.management \
  --include-locales=en \
  --output "$RUNTIME" \
  --compress=zip-6 \
  --no-header-files \
  --no-man-pages \
  --strip-debug
echo "    $(du -sh "$RUNTIME" | cut -f1) runtime"
"$RUNTIME/bin/java.exe" -version

say "Staging the JAR next to the runtime"
mkdir -p "$ROOT/desktop/resources"
cp "$JAR" "$ROOT/desktop/resources/torquebay-backend.jar"

# --------------------------------------------------------- 4. the installer
if [ "$SKIP_INSTALLER" = "1" ]; then
  say "Stopping before the installer, as asked"
  exit 0
fi

say "Packaging the Windows installer"
cd "$ROOT/desktop"
[ -d node_modules ] || npm ci
npm run dist

say "Done"
ls -la "$ROOT/desktop/release" 2>/dev/null | grep -iE "\.exe$" || true
