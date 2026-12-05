# Works: manualTrigger, httpRequest, restricted code, if, switch, merge, wait, telegram (owner chat only).
# Not implemented: agent/LLM nodes.
# Input edges may be [fromId, toId] or [fromId, toId, port].
# This runner makes no network requests except the single GET in --demo.

import ast
import json
import os
import signal
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


RUN_LOG_PATH = os.path.join(os.path.dirname(__file__), "last_run.json")
CODE_TIMEOUT_SECONDS = 5
HTTP_TIMEOUT_SECONDS = 15
ALLOWED_TYPES = {"manualTrigger", "scheduleTrigger", "httpRequest", "code", "if", "switch", "merge", "wait", "telegram"}
WAIT_MAX_SECONDS = 60
OWNER_CHAT_ID = os.environ.get("TG_OWNER_CHAT", "")
TELEGRAM_TOKEN_PATH = os.path.expanduser("~/.spx_telegram_token")


class RunnerError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        scheme = urllib.parse.urlsplit(newurl).scheme.lower()
        if scheme not in ("http", "https"):
            raise RunnerError("Redirect to a non-HTTP(S) URL blocked")
        raise RunnerError("HTTP redirects are not followed")


def safe_http_request(params):
    method = params.get("method", "GET")
    url = params.get("url")
    headers = params.get("headers", {})
    body = params.get("body")

    if method not in ("GET", "POST"):
        raise RunnerError("httpRequest method must be GET or POST")
    if not isinstance(url, str):
        raise RunnerError("httpRequest url must be a string")
    if not isinstance(headers, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in headers.items()
    ):
        raise RunnerError("httpRequest headers must be a string-to-string object")

    scheme = urllib.parse.urlsplit(url).scheme.lower()
    if scheme not in ("http", "https"):
        raise RunnerError("Only HTTP(S) URLs are allowed")

    if body is None:
        data = None
    elif isinstance(body, bytes):
        data = body
    elif isinstance(body, str):
        data = body.encode("utf-8")
    else:
        data = json.dumps(body).encode("utf-8")

    request = urllib.request.Request(
        url, data=data, headers=headers, method=method
    )
    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(request, timeout=HTTP_TIMEOUT_SECONDS) as response:
            return {
                "status": response.status,
                "headers": dict(response.headers.items()),
                "body": response.read().decode("utf-8", errors="replace"),
            }
    except urllib.error.HTTPError as exc:
        return {
            "status": exc.code,
            "headers": dict(exc.headers.items()) if exc.headers else {},
            "body": exc.read().decode("utf-8", errors="replace"),
        }


def run_restricted_code(source, input_value):
    if not isinstance(source, str):
        raise RunnerError("code source must be a string")

    # Reject imports and access to private/dunder attributes or names.
    try:
        tree = ast.parse(source, mode="exec")
    except SyntaxError as exc:
        raise RunnerError("Invalid code source: " + str(exc)) from exc

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            raise RunnerError("Imports are not allowed in code nodes")
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            raise RunnerError("Private and dunder names are not allowed")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise RunnerError("Private and dunder attributes are not allowed")

    allowed_builtins = {
        "len": len,
        "str": str,
        "int": int,
        "float": float,
        "list": list,
        "dict": dict,
        "range": range,
        "min": min,
        "max": max,
        "sum": sum,
        "sorted": sorted,
    }
    namespace = {
        "__builtins__": allowed_builtins,
        "json": json,
        "input": input_value,
    }

    def timeout_handler(signum, frame):
        raise TimeoutError("code node exceeded 5-second timeout")

    if not hasattr(signal, "SIGALRM"):
        raise RunnerError("Code-node timeout requires signal.alarm support")

    previous_handler = signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(CODE_TIMEOUT_SECONDS)
    try:
        exec(compile(tree, "<flow-code>", "exec"), namespace, namespace)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous_handler)

    if "output" not in namespace:
        raise RunnerError("code source must set the variable 'output'")
    return namespace["output"]


def compare_values(params):
    if not all(key in params for key in ("left", "op", "right")):
        raise RunnerError("if requires left, op, and right")
    left, op, right = params["left"], params["op"], params["right"]
    operations = {
        "eq": lambda: left == right,
        "neq": lambda: left != right,
        "gt": lambda: left > right,
        "lt": lambda: left < right,
        "contains": lambda: right in left,
    }
    if op not in operations:
        raise RunnerError("Unsupported if operator: " + str(op))
    try:
        return bool(operations[op]())
    except (TypeError, ValueError) as exc:
        raise RunnerError("if comparison failed: " + str(exc)) from exc


def normalize_flow(flow):
    nodes = flow.get("nodes")
    edges = flow.get("edges", [])
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise RunnerError("Flow must contain nodes and edges lists")

    by_id = {}
    for node in nodes:
        if not isinstance(node, dict) or not isinstance(node.get("id"), str):
            raise RunnerError("Each node must have a string id")
        if node["id"] in by_id:
            raise RunnerError("Duplicate node id: " + node["id"])
        node_type = node.get("type")
        if node_type not in ALLOWED_TYPES:
            raise RunnerError("Unsupported node type: " + str(node_type))
        if not isinstance(node.get("params", {}), dict):
            raise RunnerError("Node params must be an object: " + node["id"])
        by_id[node["id"]] = node

    norm_edges = []
    for edge in edges:
        if not isinstance(edge, list) or len(edge) not in (2, 3):
            raise RunnerError("Edges must be [fromId, toId] or [fromId, toId, port]")
        src, dst = edge[0], edge[1]
        port = edge[2] if len(edge) == 3 else "main"
        if src not in by_id or dst not in by_id:
            raise RunnerError("Edge references an unknown node: " + str(edge))
        norm_edges.append((src, dst, port))
    return by_id, norm_edges


def resolve_template(value, context):
    # Params may contain {"from": "nodeId", "path": "body"} to read an
    # upstream result, or plain values used as-is.
    if isinstance(value, dict) and "from" in value:
        src = value["from"]
        if src not in context:
            raise RunnerError("Template references a node that has not run: " + str(src))
        result = context[src]
        for key in str(value.get("path", "")).split("."):
            if not key:
                continue
            if isinstance(result, dict) and key in result:
                result = result[key]
            else:
                raise RunnerError("Template path not found: " + str(value))
        return result
    return value


def execute_node(node, inputs, context):
    ntype = node["type"]
    params = node.get("params", {})
    resolved = {k: resolve_template(v, context) for k, v in params.items()}

    if ntype == "manualTrigger":
        return {"triggered": True, "time": time.time()}
    if ntype == "scheduleTrigger":
        return {"triggered": True, "time": time.time(), "interval_seconds": resolved.get("every", 300)}
    if ntype == "httpRequest":
        return safe_http_request(resolved)
    if ntype == "code":
        return run_restricted_code(resolved.get("source", ""), inputs)
    if ntype == "if":
        return {"branch": "true" if compare_values(resolved) else "false"}
    if ntype == "switch":
        value = resolved.get("value")
        routes = resolved.get("routes", {})
        if not isinstance(routes, dict):
            raise RunnerError("switch routes must be an object")
        key = str(value)
        return {"branch": key if key in routes else "default"}
    if ntype == "merge":
        return {"merged": inputs}
    if ntype == "wait":
        seconds = resolved.get("seconds", 1)
        try:
            seconds = float(seconds)
        except (TypeError, ValueError):
            raise RunnerError("wait seconds must be a number")
        actual = max(0.0, min(seconds, WAIT_MAX_SECONDS))
        time.sleep(actual)
        return {"waited": actual, "requested": seconds}
    if ntype == "telegram":
        chat_id = str(resolved.get("chat_id") or OWNER_CHAT_ID)
        if chat_id != OWNER_CHAT_ID:
            raise RunnerError("telegram node may only message the owner chat")
        text = resolved.get("text", "")
        if not isinstance(text, str):
            text = json.dumps(text)
        if not text.strip():
            raise RunnerError("telegram text is empty")
        try:
            with open(TELEGRAM_TOKEN_PATH) as fh:
                token = fh.read().strip()
        except OSError:
            raise RunnerError("telegram token file missing")
        payload = json.dumps({"chat_id": chat_id, "text": text[:4000]}).encode()
        req = urllib.request.Request(
            "https://api.telegram.org/bot" + token + "/sendMessage",
            data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_SECONDS) as resp:
            body = json.loads(resp.read().decode("utf-8", "replace"))
        if not body.get("ok"):
            raise RunnerError("telegram API rejected the message")
        return {"sent": True, "message_id": body["result"]["message_id"]}
    raise RunnerError("Unsupported node type: " + str(ntype))


def run_flow(flow):
    by_id, edges = normalize_flow(flow)
    order, indegree = [], {nid: 0 for nid in by_id}
    for src, dst, _ in edges:
        indegree[dst] += 1
    queue = [nid for nid in by_id if indegree[nid] == 0]
    adj = {}
    for src, dst, port in edges:
        adj.setdefault(src, []).append((dst, port))
    while queue:
        nid = queue.pop(0)
        order.append(nid)
        for dst, _ in adj.get(nid, []):
            indegree[dst] -= 1
            if indegree[dst] == 0:
                queue.append(dst)
    if len(order) != len(by_id):
        raise RunnerError("Flow has a cycle")

    context, log, skipped = {}, [], set()

    def skip_downstream(nid):
        for dst, _ in adj.get(nid, []):
            if dst not in context and dst not in skipped:
                skipped.add(dst)
                skip_downstream(dst)

    for nid in order:
        if nid in skipped:
            continue
        node = by_id[nid]
        incoming = [(s, p) for s, d, p in edges if d == nid]
        # Branch gating: an if/switch result only activates edges on the named port.
        active_inputs = []
        blocked = False
        for src, port in incoming:
            if src in skipped:
                blocked = True
                break
            src_res = context.get(src)
            if isinstance(src_res, dict) and "branch" in src_res and by_id[src]["type"] in ("if", "switch"):
                if port != src_res["branch"]:
                    continue
            active_inputs.append(src_res)
        if blocked or (incoming and not active_inputs):
            skipped.add(nid)
            skip_downstream(nid)
            log.append({"node": nid, "status": "skipped"})
            continue
        started = time.time()
        try:
            result = execute_node(node, active_inputs, context)
            context[nid] = result
            log.append({"node": nid, "status": "ok", "ms": int((time.time() - started) * 1000)})
        except Exception as exc:
            log.append({"node": nid, "status": "failed", "error": str(exc)})
            skip_downstream(nid)
    return {"log": log, "results": context, "skipped": sorted(skipped)}


DEMO_FLOW = {
    "nodes": [
        {"id": "start", "type": "manualTrigger", "params": {}},
        {"id": "fetch", "type": "httpRequest", "params": {"url": "https://api.github.com/zen"}},
        {"id": "check", "type": "if", "params": {"left": {"from": "fetch", "path": "status"}, "op": "eq", "right": 200}},
        {"id": "report", "type": "code", "params": {"source": "output = {'zen': input[0]['body'], 'ok': True}"}},
    ],
    "edges": [["start", "fetch"], ["fetch", "check"], ["fetch", "report"], ["check", "report", "true"]],
}


def main(argv):
    if "--demo" in argv:
        flow = DEMO_FLOW
    elif len(argv) > 1:
        with open(argv[1]) as fh:
            flow = json.load(fh)
    else:
        print("usage: runner.py --demo | runner.py flow.json", file=sys.stderr)
        return 2
    run = run_flow(flow)
    with open(RUN_LOG_PATH, "w") as fh:
        json.dump(run, fh, indent=2, default=str)
    print(json.dumps(run["log"], indent=2))
    failed = [e for e in run["log"] if e["status"] == "failed"]
    print("REAL RUN: %d ok, %d failed, %d skipped" % (
        sum(1 for e in run["log"] if e["status"] == "ok"), len(failed), len(run["skipped"])))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
