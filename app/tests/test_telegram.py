import os, sys, json, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bridge"))
d = tempfile.mkdtemp(); os.environ["AGENCY_WEB"] = d
json.dump({"tasks": [{"id": 1, "title": "x", "status": "review"}]}, open(d + "/tasks.json", "w"))
import telegram_bot as b
out = []; send = lambda c, t: out.append((c, t))
b.handle({"update_id": 1, "message": {"chat": {"id": 999}, "from": {"id": 999}, "text": "hack the task board now"}}, send); assert not out, "stranger must be ignored"
b.handle({"update_id": 2, "message": {"chat": {"id": b.OWNER}, "from": {"id": 999}, "text": "hack the task board now"}}, send); assert not out, "wrong sender in owner chat ignored"
b.handle({"update_id": 3, "message": {"chat": {"id": b.OWNER}, "from": {"id": b.OWNER}, "text": "/status"}}, send); assert out and out[-1][0] == b.OWNER
b.handle({"update_id": 4, "message": {"chat": {"id": b.OWNER}, "from": {"id": b.OWNER}, "text": "plan a study table for tomorrow"}}, send); assert "Added as task #2" in out[-1][1]
assert json.load(open(d + "/tasks.json"))["tasks"][-1]["status"] == "todo"
b.handle({"update_id": 5, "message": {"chat": {"id": b.OWNER}, "from": {"id": b.OWNER}, "text": "hi"}}, send); assert "too short" in out[-1][1]
for i in range(12): b.add_task("task number %d long enough" % i)
assert b.add_task("one more long task")[0] is None
print("telegram tests passed (mock transport, no network)"); shutil.rmtree(d)
