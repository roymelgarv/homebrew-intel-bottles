#!/bin/bash
# Usage: build.sh <root formula> "<formulae to build>"
# Runs on macos-15-intel. Leaves verified bottles in ./bottles.
set -euo pipefail

root="$1"
to_build=" $2 "
repo="$(cd "$(dirname "$0")/.." && pwd)"
out="$repo/bottles"
mkdir -p "$out"

build() {
  local f="$1" work
  echo "::group::build $f"
  brew uninstall --ignore-dependencies --force "$f" 2>/dev/null || true
  # --build-bottle targets the oldest supported CPU instead of this machine's.
  brew install --build-bottle --ignore-dependencies "$f"
  brew linkage --test "$f"
  if [ "$f" = "$root" ]; then brew test "$f"; fi
  work="$(mktemp -d)"
  (cd "$work" && brew bottle --json --no-rebuild "$f")
  mv "$work"/* "$out"/
  echo "::endgroup::"
}

# Install a bottle this repository published earlier.
reuse() {
  local f="$1" file asset sha dir
  file="$(jq -r --arg f "$f" '.[$f].file // empty' "$repo/index.json")"
  [ -n "$file" ] || return 1
  asset="$(jq -r --arg f "$f" '.[$f].asset' "$repo/index.json")"
  sha="$(jq -r --arg f "$f" '.[$f].sha256' "$repo/index.json")"
  dir="$(mktemp -d)"
  curl -fsSL --retry 3 -o "$dir/$file" \
    "https://github.com/$GITHUB_REPOSITORY/releases/download/bottles/$asset" || return 1
  echo "$sha  $dir/$file" | shasum -a 256 -c - || return 1
  brew uninstall --ignore-dependencies --force "$f" 2>/dev/null || true
  brew install --ignore-dependencies "$dir/$file"
}

for f in $(brew deps --topological "$root") "$root"; do
  case "$to_build" in
    *" $f "*) build "$f" ;;
    *)
      echo "::group::install $f"
      reuse "$f" || brew install --force-bottle "$f"
      echo "::endgroup::"
      ;;
  esac
done
ls -la "$out"
