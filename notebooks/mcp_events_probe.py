"""No-model loopback check for Everything 2.4.0/2.4.1, not an OpenCode automation test."""

import http.client
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager

HOST = "127.0.0.1"
VERSION = "2026-07-28"
EXT = "io.modelcontextprotocol/events"
if len(sys.argv) != 2:
    raise SystemExit("Usage: python3 mcp_events_probe.py /path/to/everything/dist/index.js")
node_cli = os.path.abspath(sys.argv[1])
with socket.socket() as s:
    s.bind((HOST, 0))
    PORT = s.getsockname()[1]

@contextmanager
def server():
    with tempfile.TemporaryDirectory(prefix="mcp-events-home-") as home, tempfile.TemporaryFile() as log:
        p = subprocess.Popen(
            ["node", node_cli, "streamableHttp"],
            env={"PATH": os.environ["PATH"], "HOME": home, "HOST": HOST, "PORT": str(PORT)},
            stdout=subprocess.DEVNULL, stderr=log,
        )
        try:
            for _ in range(80):
                log.seek(0)
                output = log.read().decode(errors="replace")
                if p.poll() is not None:
                    raise RuntimeError(f"Everything exited: {p.returncode}\n{output}")
                if f"listening on {HOST}:{PORT}" in output:
                    break
                time.sleep(0.05)
            else:
                raise RuntimeError(f"Everything did not start on loopback\n{output}")
            yield
        finally:
            p.terminate()
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()

@contextmanager
def request(method, **params):
    params["_meta"] = {
        "io.modelcontextprotocol/protocolVersion": VERSION,
        "io.modelcontextprotocol/clientCapabilities": {"extensions": {EXT: {}}},
    }
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": VERSION,
        "Mcp-Method": method,
    }
    if "name" in params:
        headers["Mcp-Name"] = params["name"]
    c = http.client.HTTPConnection(HOST, PORT, timeout=8)
    try:
        c.request(
            "POST", "/mcp",
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}),
            headers,
        )
        with c.getresponse() as r:
            if r.status != 200:
                raise RuntimeError((method, r.status, r.read().decode()))
            yield r
    finally:
        c.close()

def frames(r):
    if "application/json" in r.getheader("Content-Type", ""):
        yield json.load(r)
        return
    for line in r:
        if line.startswith(b"data:"):
            yield json.loads(line[5:])

def rpc(method, **params):
    with request(method, **params) as r:
        for x in frames(r):
            if x.get("id") == 1:
                if "result" in x:
                    return x["result"]
                raise RuntimeError((method, x))
    raise RuntimeError(f"{method}: no JSON-RPC result")

def take(stream, kind):
    for x in stream:
        if x.get("method") == "notifications/events/" + kind:
            return x["params"]
        if "error" in x:
            raise RuntimeError(x["error"])
    raise RuntimeError(f"stream closed before {kind}")

with server():
    discover = rpc("server/discover")
    assert EXT in discover["capabilities"]["extensions"], discover
    print("discover:", VERSION, EXT, flush=True)
    listing = rpc("events/list")
    offered = {x["name"]: set(x["delivery"]) for x in listing["events"]}
    assert offered["clock-tick"] == {"poll", "push"}
    assert offered["custom-event"] == {"push"}
    print("events/list:", sorted(offered), flush=True)
    with request("events/stream", name="clock-tick") as r:
        stream = frames(r)
        assert not take(stream, "active")["truncated"]
        saved = take(stream, "event")
    time.sleep(10.2)
    with request("events/stream", name="clock-tick", cursor=saved["cursor"]) as r:
        stream = frames(r)
        assert not take(stream, "active")["truncated"]
        resumed = take(stream, "event")
        assert resumed["data"]["tick"] == saved["data"]["tick"] + 1
        print("replay:", saved["eventId"], saved["cursor"], "->", resumed["eventId"], resumed["cursor"], flush=True)
    with request("events/stream", name="clock-tick", cursor=saved["cursor"], maxAgeMs=1) as r:
        assert take(frames(r), "active")["truncated"]
        print("truncated: true (maxAgeMs=1, protocol probe)", flush=True)

    def trigger(message):
        result = rpc("tools/call", name="trigger-event", arguments={"message": message})
        assert not result.get("isError"), result
    trigger("while-offline")
    with request("events/stream", name="custom-event") as r:
        stream = frames(r)
        assert take(stream, "active")["cursor"] is None
        trigger("while-online")
        event = take(stream, "event")
        assert event["data"]["message"] == "while-online" and event["cursor"] is None
        print("custom-event: missed while-offline; received while-online with null cursor", flush=True)
with server():
    with request("events/stream", name="clock-tick", cursor=saved["cursor"]) as r:
        stream=frames(r)
        assert not take(stream, "active")["truncated"]
        event=take(stream, "event")
        assert event["eventId"] == resumed["eventId"]
        print("Everything process restart, same cursor -> same eventId:", event["eventId"], flush=True)
