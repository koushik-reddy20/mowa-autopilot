#!/usr/bin/env bash
# Builds MowaAuto.apk with plain Android SDK tools (no Gradle), reusing the
# JDK + SDK that came with Claude Call.  Usage: bash android/build.sh [RAW_BASE]
set -euo pipefail
APP="$(cd "$(dirname "$0")" && pwd)"
T="$(cygpath -u "$USERPROFILE")/claude-call/tools"
SDK="$T/android-sdk"
BT="$SDK/build-tools/34.0.0"
AJ="$SDK/platforms/android-34/android.jar"
export JAVA_HOME="$(cygpath -w "$T/jdk")"
export PATH="$T/jdk/bin:$BT:$PATH"
OUT="$APP/out"
RAW_BASE="${1:-$(cat "$APP/feed_url.txt" 2>/dev/null || echo 'https://raw.githubusercontent.com/YOUR_GITHUB_NAME/mowa-autopilot/main/')}"
rm -rf "$OUT"; mkdir -p "$OUT/classes" "$OUT/dex" "$OUT/gen/app/mowaauto"

cat > "$OUT/gen/app/mowaauto/Config.java" <<EOF
package app.mowaauto;
final class Config {
    static final String RAW_BASE = "$RAW_BASE";
}
EOF

aapt2.exe link -o "$(cygpath -w "$OUT/base.apk")" -I "$(cygpath -w "$AJ")" \
  --manifest "$(cygpath -w "$APP/AndroidManifest.xml")" --min-sdk-version 29 --target-sdk-version 34

SRC=$(find "$APP/src" "$OUT/gen" -name '*.java' -exec cygpath -w {} \;)
javac -encoding UTF-8 -source 11 -target 11 -Xlint:-options -nowarn -cp "$(cygpath -w "$AJ")" \
  -d "$(cygpath -w "$OUT/classes")" $SRC

CLASSES=$(find "$OUT/classes" -name '*.class' -exec cygpath -m {} \;)
java -cp "$(cygpath -m "$BT/lib/d8.jar")" com.android.tools.r8.D8 --min-api 29 \
  --lib "$(cygpath -m "$AJ")" --output "$(cygpath -m "$OUT/dex")" $CLASSES

cp "$OUT/base.apk" "$OUT/unsigned.apk"
(cd "$OUT/dex" && jar uf "$(cygpath -w "$OUT/unsigned.apk")" classes.dex)
zipalign.exe -f 4 "$(cygpath -w "$OUT/unsigned.apk")" "$(cygpath -w "$OUT/aligned.apk")"

KS="$APP/mowaauto.keystore"
if [ ! -f "$KS" ]; then
  keytool -genkeypair -keystore "$(cygpath -w "$KS")" -alias mowaauto -keyalg RSA -keysize 2048 \
    -validity 10000 -storepass mowaauto -keypass mowaauto -dname "CN=Mowa Auto" >/dev/null 2>&1
fi
SIGN="$(cygpath -m "$BT/lib/apksigner.jar")"
java -jar "$SIGN" sign --ks "$(cygpath -m "$KS")" --ks-pass pass:mowaauto --key-pass pass:mowaauto \
  --out "$(cygpath -m "$APP/MowaAuto.apk")" "$(cygpath -m "$OUT/aligned.apk")"
java -jar "$SIGN" verify "$(cygpath -m "$APP/MowaAuto.apk")" && echo "BUILD OK: $APP/MowaAuto.apk ($RAW_BASE)"
