#!/bin/bash
# Wires the gate as a git pre-push hook. Needs a git repo in ~/agency_deploy (git init first).
cd ~/agency_deploy || exit 1; [ -d .git ] || { echo "no git repo here; run: git init"; exit 1; }
printf '#!/bin/bash\nexec ~/agency_deploy/app/tools/prepush_gate.sh\n' > .git/hooks/pre-push; chmod +x .git/hooks/pre-push; echo hook installed
