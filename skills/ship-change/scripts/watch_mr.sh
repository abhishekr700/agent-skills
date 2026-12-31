#!/bin/zsh
# watch_mr.sh <project path> <MR number>: polls GitLab every 30 s and exits when the MR is merged or closed, or its
# pipeline fails. Read-only. Needs GITLAB_TOKEN in the interactive zsh config.
T=$(zsh -ic 'print -rn -- "$GITLAB_TOKEN"' 2>/dev/null | tail -1); [ -n "$T" ] || { echo "no token"; exit 1; }
bad=0
while true; do
  r=$(curl -sS -m 20 -H "PRIVATE-TOKEN: $T" "https://gitlab.com/api/v4/projects/${1//\//%2F}/merge_requests/$2" | python3 -I -c 'import json,sys;d=json.load(sys.stdin);print(d["state"],(d.get("head_pipeline") or {}).get("status","none"),d.get("merge_commit_sha") or "-")' 2>/dev/null)
  case "$r" in
    merged*|closed*) echo "MR $2: $r"; exit 0;;
    opened\ failed*) echo "MR $2: pipeline failed"; exit 0;;
    opened*) bad=0; [ "$r" = "$last" ] || echo "$(date +%T) $r"; last=$r;;
    *) bad=$((bad+1)); [ $bad -ge 20 ] && { echo "GitLab unreachable or token rejected for 10 minutes"; exit 1; };;
  esac
  sleep 30
done
