#!/bin/sh
# Link every skill in skills/ to where agents look for them. Safe to re-run; never replaces a real folder or another link.
#   ~/.claude/skills  Claude Code
#   ~/.agents/skills  shared folder that other agents read
set -eu
claude_only="learn"  # space-separated; these depend on Claude Code's own files
src=$(cd "$(dirname "$0")/skills" && pwd)

link() { # skill folder, destination folder
  n=${1##*/}
  mkdir -p "$2"
  if [ "$(readlink "$2/$n" || true)" = "$1" ]; then echo "ok      $2/$n"
  elif [ -e "$2/$n" ] || [ -L "$2/$n" ]; then echo "SKIPPED $2/$n already exists" >&2
  else ln -s "$1" "$2/$n"; echo "linked  $2/$n"; fi
}

for d in "$src"/*/; do
  d=${d%/}
  link "$d" "$HOME/.claude/skills"
  case " $claude_only " in *" ${d##*/} "*) ;; *) link "$d" "$HOME/.agents/skills" ;; esac
done
