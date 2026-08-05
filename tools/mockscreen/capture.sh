#!/usr/bin/env bash
#
# Captures the placeholder screen used by the README examples.
#
#   tools/mockscreen/capture.sh examples/app-screen.png
#
# Builds MockScreen.swift straight into an .app bundle with swiftc — no Xcode
# project, because a single-file SwiftUI app does not need one. Then installs
# it on the booted simulator and screenshots it through `mockframe capture`,
# which is the same path the skill offers users.
#
# Needs Xcode and a booted iPhone simulator whose screenshot matches a device
# in the table. The iPhone 17 Pro shoots 1206x2622, which is `iphone-16-pro`.
set -euo pipefail

OUT="${1:-examples/app-screen.png}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUNDLE_ID="dev.mockframe.mockscreen"
APP="$(mktemp -d)/MockScreen.app"

command -v xcrun >/dev/null || { echo "xcrun not found: needs macOS with Xcode." >&2; exit 1; }
xcrun simctl list devices booted | grep -q iPhone || {
    echo "No booted iPhone simulator. Open Simulator.app and boot one first." >&2
    exit 1
}

mkdir -p "$APP"
cp "$HERE/Info.plist" "$APP/"
xcrun -sdk iphonesimulator swiftc \
    -parse-as-library \
    -target arm64-apple-ios17.0-simulator \
    -sdk "$(xcrun --sdk iphonesimulator --show-sdk-path)" \
    -O -o "$APP/MockScreen" "$HERE/MockScreen.swift"

xcrun simctl terminate booted "$BUNDLE_ID" 2>/dev/null || true
xcrun simctl install booted "$APP"

# A real clock and a half-empty battery date the image and make re-runs differ.
xcrun simctl status_bar booted override \
    --time "9:41" --batteryState discharging --batteryLevel 100 \
    --cellularMode active --cellularBars 4 --wifiMode active --wifiBars 3

xcrun simctl launch booted "$BUNDLE_ID" >/dev/null
sleep 2

mkdir -p "$(dirname "$OUT")"
NAME="$(basename "${OUT%.png}")"
mockframe capture --screens "$NAME" --outdir "$(dirname "$OUT")"

xcrun simctl status_bar booted clear
rm -rf "$(dirname "$APP")"

python3 - "$OUT" <<'EOF'
import sys
from PIL import Image

im = Image.open(sys.argv[1])
if im.size != (1206, 2622):
    sys.exit("Unexpected resolution %dx%d. The examples assume an iPhone 17 Pro "
             "or 16 Pro simulator (1206x2622)." % im.size)

# simctl writes RGBA with a fully opaque alpha channel and no optimisation,
# which costs about a third of the file for nothing: the renderer converts the
# screenshot to RGB before using it.
im.convert("RGB").save(sys.argv[1], optimize=True)
print("%s  %dx%d" % (sys.argv[1], im.width, im.height))
EOF
