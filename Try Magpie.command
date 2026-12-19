#!/bin/bash
set -eu
cd "$(dirname "$0")"
exec python3 -B skills/magpie/scripts/recall/desk.py --sample
