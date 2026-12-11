#!/usr/bin/env bash
# Cloud environment setup: installs ffmpeg for the renderer.
set -e
if ! command -v ffmpeg >/dev/null; then
  (sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg) || (apt-get update -qq && apt-get install -y -qq ffmpeg)
fi
ffmpeg -version | head -1
