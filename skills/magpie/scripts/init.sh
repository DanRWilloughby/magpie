#!/usr/bin/env bash
# Shared by the repository installer and standalone skill packages.
set -eu
assets="$(cd "$(dirname "$0")/../assets" && pwd)"
lib="${MAGPIE_LIBRARY:-$HOME/Documents/Magpie}"
mkdir -p "$lib"/{raw,notes,rivals,digests}
seed() {
  local source=$1 dest="$lib/$2"
  if [[ -L "$dest" || ( -e "$dest" && ! -f "$dest" ) ]]; then
    echo "Expected a regular file at $dest, leaving it untouched." >&2
    exit 1
  fi
  if [[ ! -e "$dest" ]]; then
    cp -n "$source" "$dest"
  fi
}
for file in index.md queue.md log.md LIBRARY.md; do
  seed "$assets/library-starter/$file" "$file"
done
rules="$assets/library-starter/CLAUDE.md"
if [[ -f "$lib/AGENTS.md" && ! -L "$lib/AGENTS.md" ]]; then
  rules="$lib/AGENTS.md"
fi
seed "$rules" CLAUDE.md
seed "$lib/CLAUDE.md" AGENTS.md
seed "$assets/voice-template.md" voice.md
echo "Library ready at $lib"
