import asyncio
import json
from main import app

async def check(path):
    messages = []
    delivered = False
    async def receive():
        nonlocal delivered
        if delivered:
            await asyncio.Event().wait()
        delivered = True
        return {"type": "http.request", "body": b"", "more_body": False}
    async def send(message):
        messages.append(message)
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET", "scheme": "http", "path": path, "raw_path": path.encode(), "query_string": b"", "root_path": "", "headers": [], "server": ("localhost", 8000), "client": ("127.0.0.1", 1234)}
    await app(scope, receive, send)
    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    assert status == 200, (path, status)
    print(f"PASS {path}: HTTP {status}, {len(body)} bytes")
    if path == "/empresas":
        data = json.loads(body)
        assert isinstance(data, list)
        assert all(isinstance(row, list) and len(row) == 4 for row in data)
        print(f"PASS real API contract: {len(data)} records (no writes performed)")

async def main():
    for path in ["/", "/app/",  "/openapi.json", "/empresas"]:
        await check(path)

asyncio.run(main())