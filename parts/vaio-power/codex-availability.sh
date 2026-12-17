#!/bin/bash
set -eu
while true; do
    if jq -e '.remoteControlEnabled == true' "$HOME/.codex/app-server-daemon/settings.json" >/dev/null &&
       ! timeout 10 /usr/bin/codex app-server daemon version | jq -e '.status == "running"' >/dev/null; then
        /usr/bin/codex app-server daemon start
    fi
    sleep 60
done
