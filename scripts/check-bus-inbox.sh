#!/usr/bin/env bash
# check-bus-inbox.sh — Check Frank's bus inbox for unread messages
# Called by Hermes cron every 5 min. Silent when no messages.

set -euo pipefail

INBOX="{{HERMES_HOME}}/shared/bus/inbox/frank"
BUS_SEND="{{HERMES_HOME}}/shared/scripts/bus-send.py"

# Check for unread messages
messages=$(python3 "$BUS_SEND" check frank 2>&1)

# If no messages, exit silently (no output = cron sends nothing)
if echo "$messages" | grep -q "No messages"; then
    exit 0
fi

# There are messages — output them for the cron agent to process
echo "$messages"

# Mark all as read after outputting
for f in "$INBOX"/*.json; do
    [ -f "$f" ] || continue
    msg_id=$(basename "$f" .json)
    python3 "$BUS_SEND" read frank "$msg_id" 2>/dev/null || true
done
