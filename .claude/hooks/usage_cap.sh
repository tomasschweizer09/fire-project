#!/usr/bin/env bash
# Hook (UserPromptSubmit, PreToolUse): stops Claude when the 5-hour
# usage window is at or above the cap (default 85%). The weekly window is
# ignored on purpose (owner decision 2026-12-13). Reads the file written by
# usage_statusline.sh. Windows whose reset time has passed are ignored.
# Override: set FIRES_USAGE_CAP_OFF=1, or create .claude/usage_cap_off.
cat > /dev/null
[ "${FIRES_USAGE_CAP_OFF:-0}" = 1 ] && exit 0
[ -f "${CLAUDE_PROJECT_DIR:-.}/.claude/usage_cap_off" ] && exit 0
state="$HOME/.claude/usage_state.txt"
[ -f "$state" ] || exit 0
cap=${FIRES_USAGE_CAP:-85}
now=$(date +%s)
while read -r w pct rst; do
  [ -z "$pct" ] && continue
  [ "$w" = five_hour ] || continue
  rst=${rst%.*}
  [ "${rst:-0}" -gt 0 ] && [ "$rst" -le "$now" ] && continue
  p=${pct%.*}
  if [ "${p:-0}" -ge "$cap" ]; then
    label=$([ "$w" = five_hour ] && echo "5-hour" || echo "weekly")
    when=$(date -d "@$rst" '+%a %H:%M' 2>/dev/null)
    msg="Usage cap: $label limit at ${pct}% (cap ${cap}%). Paused until it resets${when:+ ($when)}. To override: create .claude/usage_cap_off or set FIRES_USAGE_CAP_OFF=1."
    printf '{"continue": false, "stopReason": "%s", "systemMessage": "%s"}\n' "$msg" "$msg"
    exit 0
  fi
done < "$state"
exit 0
