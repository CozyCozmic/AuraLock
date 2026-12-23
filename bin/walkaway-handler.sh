#!/bin/bash

# Skip walk-away lock/DPMS if KDE "Manually Block Sleep and Screen Locking" is active
INHIBITED=$(gdbus call --session --dest org.freedesktop.PowerManagement.Inhibit --object-path /org/freedesktop/PowerManagement/Inhibit --method org.freedesktop.PowerManagement.Inhibit.HasInhibit 2>/dev/null)
if [[ "$INHIBITED" == *"true"* ]]; then
    exit 0
fi

# Check if the lockscreen is already active
LOCKED=$(qdbus6 org.freedesktop.ScreenSaver /ScreenSaver org.freedesktop.ScreenSaver.GetActive 2>/dev/null)

if [ "$LOCKED" = "true" ]; then
    exit 0
fi

"$(dirname "$0")/check-presence.py"
EXIT_CODE=$?

# Exit 3: the camera's privacy shutter is closed, so it cannot tell whether you left
if [ $EXIT_CODE -eq 3 ]; then
    echo "Privacy shutter closed, not locking"
    exit 0
fi

# If face is missing (Exit 1), lock and drop display into DPMS sleep
if [ $EXIT_CODE -ne 0 ]; then
    loginctl lock-session
    sleep 1
    kscreen-doctor --dpms off
fi
