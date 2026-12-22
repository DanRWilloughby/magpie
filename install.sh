#!/usr/bin/env bash
# Install the skill locally. With no arguments keep the original Claude target.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
skill="$here/skills/magpie"
library="${MAGPIE_LIBRARY:-$HOME/Documents/Magpie}"
case "$#:${1:-}:${2:-}" in
  0::|2:--client:claude) clients=(.claude) ;;
  2:--client:codex) clients=(.agents) ;;
  2:--client:both) clients=(.claude .agents) ;;
  *) echo "Usage: ./install.sh [--client claude|codex|both]" >&2; exit 2 ;;
esac

for file in SKILL.md assets/cheat-sheet.html assets/cheat-sheet.pdf \
  assets/roundtable.md scripts/recall/roundtable.py scripts/recall/roundtables.py \
  scripts/recall/roundtable_evidence.py scripts/recall/roundtable_store.py \
  assets/artifact.md assets/artifact/brief.css assets/artifact/brief.js assets/artifact/flight.svg \
  scripts/recall/artifact.py scripts/recall/artifact_service.py scripts/recall/artifact_store.py \
  scripts/recall/artifact_render.py scripts/recall/guide_render.py \
  assets/guide.md assets/artifact/guide.css assets/artifact/guide.js \
  scripts/recall/public_article.py scripts/recall/public_video.py scripts/capture/media.py \
  assets/decision.md scripts/recall/decision.py scripts/recall/decision_service.py \
  scripts/recall/decision_message.py \
  assets/learning.md assets/desk/desk.html assets/desk/desk.css assets/desk/art.js \
  assets/desk/desk.js assets/desk/actions.js assets/desk/mark.svg assets/sample/raw/lecture/transcript.md \
  scripts/recall/learn.py scripts/recall/progress.py scripts/recall/shelf.py scripts/recall/learning.py \
  scripts/recall/interests.py scripts/recall/checkins.py scripts/recall/desk.py scripts/recall/sample.py \
  assets/board.md scripts/recall/board.py assets/people.md scripts/recall/people.py scripts/recall/live.py assets/people-sample/raw/river/extracts.md assets/people-sample/raw/kit/extracts.md assets/people-sample/raw/sage/extracts.md assets/people-sample/people/river/000001.md assets/people-sample/people/kit/000001.md assets/people-sample/people/sage/000001.md assets/study.md scripts/recall/records.py scripts/recall/study.py assets/connections.md assets/changes/topics/retries/000001.md scripts/recall/connections.py assets/recall.md assets/writing.md scripts/recall/recall.py scripts/capture/capture.py scripts/doctor.sh scripts/init.sh; do
  test -f "$skill/$file" || { echo "Missing package file: $file" >&2; exit 1; }
done
for client in "${clients[@]}"; do
  dest="$HOME/$client/skills/magpie"
  if [[ -L "$dest" || ( -e "$dest" && ! -f "$dest/SKILL.md" ) ]]; then
    echo "Check the existing skill at $dest. Linked or unrelated paths are left alone." >&2
    exit 1
  fi
  python3 - "$library" "$dest" <<'PY'
import sys
from pathlib import Path
library, skill = (Path(p).resolve() for p in sys.argv[1:])
if library == skill or skill in library.parents or library in skill.parents:
    sys.exit("Choose a MAGPIE_LIBRARY separate from your installed skill.")
PY
done

bash "$skill/scripts/init.sh"
for client in "${clients[@]}"; do
  root="$HOME/$client"
  dest="$root/skills/magpie"
  mkdir -p "$root/skills"
  staging=$(mktemp -d "$root/.magpie-install.XXXXXX")
  python3 - "$skill" "$staging/new" <<'PY'
import shutil
import sys
shutil.copytree(sys.argv[1], sys.argv[2],
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
PY
  if [[ -e "$dest" ]]; then
    mv "$dest" "$staging/previous"
  fi
  if ! mv "$staging/new" "$dest"; then
    if [[ -d "$staging/previous" ]]; then mv "$staging/previous" "$dest"; fi
    exit 1
  fi
  if [[ -d "$staging/previous" ]]; then
    echo "Previous skill saved at $staging/previous"
  else
    rmdir "$staging"
  fi
  echo "Installed $dest"
done
echo 'Restart your client. Ask Magpie to run doctor or try the offline demo.'
