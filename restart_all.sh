#!/bin/bash
cd ~/agency_deploy/app; export AGENCY_WEB=/tmp/sc AGENCY_APP=$HOME/agency_deploy/app SELF_CAP=1 WORKER_CONCURRENCY=5
pgrep -f "web_server.py" >/dev/null || (setsid nohup python3 ~/agency_deploy/app/web_server.py >/tmp/http.log 2>&1 </dev/null & disown)
pgrep -f bridge/supervisor.py >/dev/null || (setsid nohup python3 bridge/supervisor.py >/tmp/sup.log 2>&1 </dev/null & disown)
pgrep -f stream_server.py >/dev/null || (setsid nohup python3 bridge/stream_server.py >/tmp/stream.log 2>&1 </dev/null & disown)
pgrep -f phone_server.py >/dev/null || (PHONE_PORT=8897 setsid nohup python3 bridge/phone_server.py >/tmp/ph.log 2>&1 </dev/null & disown)
if ! pgrep -f "ssh -o.*localhost.run" >/dev/null; then rm -f /tmp/tun.log; (setsid nohup ssh -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30 -o ExitOnForwardFailure=yes -R 80:127.0.0.1:8897 nokey@localhost.run >/tmp/tun.log 2>&1 </dev/null & disown); fi
sleep 14; U=$(sed 's/\x1b\[[0-9;]*m//g' /tmp/tun.log | grep -o '[a-z0-9]*.app.lhr.life' | tail -1); [ -n "$U" ] && echo "https://$U/v/$(cat ~/.phone_view_token)/" > ~/agency_deploy/CURRENT_LINK.txt
pgrep -f bridge/dashdata.py >/dev/null || (setsid nohup python3 bridge/dashdata.py >/tmp/dd.log 2>&1 </dev/null & disown)
pgrep -f bootcamp/realwork.py >/dev/null || (setsid nohup python3 bootcamp/realwork.py >/tmp/rw.log 2>&1 </dev/null & disown)
pgrep -f bootcamp/backlog_feed.py >/dev/null || (setsid nohup python3 bootcamp/backlog_feed.py >/tmp/feed.log 2>&1 </dev/null & disown)
pgrep -f bridge/taskguard.py >/dev/null || (setsid nohup python3 bridge/taskguard.py >/tmp/guard.log 2>&1 </dev/null & disown)
pgrep -f bridge/tg_center.py >/dev/null || (AGENCY_WEB=/tmp/sc setsid nohup python3 bridge/tg_center.py >>/tmp/tg.log 2>&1 </dev/null & disown)
pgrep -f bridge/ctl_server.py >/dev/null || (AGENCY_WEB=/tmp/sc setsid nohup python3 bridge/ctl_server.py >/tmp/ctl.log 2>&1 </dev/null & disown)
pgrep -f bridge/council_server.py >/dev/null || (AGENCY_WEB=/tmp/sc setsid nohup python3 bridge/council_server.py >/tmp/council_srv.log 2>&1 </dev/null & disown)
