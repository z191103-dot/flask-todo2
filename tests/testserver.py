"""Tiny integration smoke test, run inside the compose network by CI.

Create a todo, then check that the count endpoint agrees with the todo list.
Uses only the standard library so the test image needs no pip install.
"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE_URL = "http://backend:5000"  # the compose service name


def try_create():
    payload = json.dumps({"title": "Buy groceries"}).encode()
    req = urllib.request.Request(
        f"{BASE_URL}/api/todos",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        body = json.loads(resp.read())
        return resp.status, body


def main():
    # The backend may still be booting; retry for a while before giving up.
    for attempt in range(1, 31):
        try:
            status, body = try_create()
            if status == 201 and body.get("title") == "Buy groceries":
                print("TEST PASSED:", body)
                break
            print("TEST FAILED: unexpected response", status, body)
            return 1
        except urllib.error.URLError as exc:
            print(f"attempt {attempt}: backend not ready ({exc}); retrying...")
            time.sleep(2)
    else:
        print("TEST FAILED: backend never became reachable")
        return 1

    with urllib.request.urlopen(f"{BASE_URL}/api/todos", timeout=5) as resp:
        expected_count = len(json.load(resp))

    with urllib.request.urlopen(f"{BASE_URL}/api/todos/count", timeout=5) as resp:
        body = json.load(resp)
        count = body.get("count")
        if resp.status != 200 or type(count) is not int or count != expected_count:
            print(f"TEST FAILED: expected 200 and count {expected_count}, got", resp.status, body)
            return 1
        print("TEST PASSED: GET /api/todos/count", resp.status, body)
        return 0


if __name__ == "__main__":
    sys.exit(main())
