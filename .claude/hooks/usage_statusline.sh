#!/usr/bin/env bash
# Status line: shows usage-limit % and saves it for usage_cap.sh.
# Claude Code sends rate_limits.{five_hour,seven_day}.{used_percentage,resets_at}
# on stdin (claude.ai Pro/Max, after the first reply of a session).
input=$(cat)
state="$HOME/.claude/usage_state.txt"
out=""
new=""
for w in five_hour seven_day; do
  block=$(printf '%s' "$input" | tr -d '\n' | grep -o "\"$w\"[^}]*}" | head -n1)
  [ -z "$block" ] && continue
  pct=$(printf '%s' "$block" | grep -o '"used_percentage"[^,}]*' | sed 's/.*: *//')
  rst=$(printf '%s' "$block" | grep -o '"resets_at"[^,}]*' | sed 's/.*: *//')
  [ -z "$pct" ] && continue
  new="$new$w $pct ${rst:-0}"$'\n'
  label=$([ "$w" = five_hour ] && echo 5h || echo 7d)
  out="$out$label ${pct%.*}%  "
done
if [ -n "$new" ]; then
  printf '%s' "$new" > "$state.tmp" && mv -f "$state.tmp" "$state"
fi
cap=${FIRES_USAGE_CAP:-85}
printf "%s(5h cap %s%%)\n" "${out:-usage: n/a  }" "$cap"
