"""Recording proxy between one cell's harness and its model endpoint.

It pins the model id, adds the endpoint key (so the agent never holds it), and
records every completion: who served it, usage, and the reassembled reply.
Subagent calls pass through here too, so they are visible even when a harness
leaves them out of its own event stream.
"""
import hashlib
import http.client
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


def text_of(content):
    if isinstance(content, list):
        return "\n".join(p.get("text", "") for p in content if isinstance(p, dict))
    return content or ""


def reassemble(raw, streamed):
    """Return (message, usage, finish_reason, error) from a JSON or SSE body."""
    text, reasoning, calls, usage, finish, error = [], [], {}, None, None, None
    body = raw.decode("utf-8", "replace")
    chunks = [ln[5:].strip() for ln in body.splitlines() if ln.startswith("data:")] if streamed else [body]
    for chunk in chunks:
        if not chunk or chunk == "[DONE]":
            continue
        try:
            ev = json.loads(chunk)
        except json.JSONDecodeError:
            error = error or "unparsed: " + chunk[:300]
            continue
        error = ev.get("error") or error
        usage = ev.get("usage") or usage
        for choice in ev.get("choices") or []:
            finish = choice.get("finish_reason") or finish
            part = choice.get("delta") or choice.get("message") or {}
            text.append(part.get("content") or "")
            reasoning.append(part.get("reasoning_content") or part.get("reasoning") or "")
            for i, call in enumerate(part.get("tool_calls") or []):
                slot = calls.setdefault(call.get("index", i), {"name": "", "arguments": ""})
                fn = call.get("function") or {}
                slot["name"] = fn.get("name") or slot["name"]
                slot["arguments"] += fn.get("arguments") or ""
    message = {"content": "".join(text), "reasoning": "".join(reasoning), "tool_calls": list(calls.values())}
    return message, usage, finish, error


class Proxy:
    def __init__(self, upstream, model, key, on_record):
        self.records = records = []
        lock, target, begun = threading.Lock(), urlsplit(upstream), time.time()

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_):
                pass

            def do_GET(self):
                body = json.dumps({"object": "list", "data": [{"id": model, "object": "model"}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                asked, req["model"] = req.get("model"), model
                messages = req.get("messages") or []
                first = next((text_of(m.get("content")) for m in messages if m.get("role") == "user"), "")
                system = "".join(text_of(m.get("content")) for m in messages
                                 if m.get("role") in ("system", "developer"))
                start, raw, status, headers, broken = time.time(), b"", 0, {}, None
                send = {"Content-Type": "application/json"}
                if key:
                    send["Authorization"] = "Bearer " + key
                conn = http.client.HTTPConnection(target.hostname, target.port, timeout=600)
                try:
                    path = target.path + "/" + self.path.split("/v1/", 1)[-1]
                    conn.request("POST", path, json.dumps(req), send)
                    resp = conn.getresponse()
                    status, headers = resp.status, {k.lower(): v for k, v in resp.getheaders()}
                    self.send_response(status)
                    self.send_header("Content-Type", headers.get("content-type", "application/json"))
                    if "retry-after" in headers:
                        self.send_header("Retry-After", headers["retry-after"])
                    self.send_header("Connection", "close")
                    self.end_headers()
                    while data := resp.read1(65536):
                        raw += data
                        self.wfile.write(data)
                        self.wfile.flush()
                except (OSError, http.client.HTTPException) as exc:
                    broken = f"{type(exc).__name__}: {exc}"
                finally:
                    conn.close()
                    self.close_connection = True
                streamed = "event-stream" in headers.get("content-type", "")
                message, usage, finish, error = reassemble(raw, streamed)
                record = {
                    "t": round(start - begun, 1), "seconds": round(time.time() - start, 1), "status": status,
                    "routed_via": headers.get("x-routed-via"), "asked_model": asked,
                    "context": hashlib.sha256((system + "\0" + first).encode()).hexdigest()[:10],
                    "first_user": first[:600], "n_messages": len(messages),
                    "tools": sorted((t.get("function") or {}).get("name", "?") for t in req.get("tools") or []),
                    "finish_reason": finish, "usage": usage, "error": broken or error, "message": message,
                }
                with lock:
                    records.append(record)
                    on_record(record)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
