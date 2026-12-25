from retry import with_retry

calls = {"n": 0}

class ServerError(Exception):
    status_code = 503

def flaky():
    calls["n"] += 1
    if calls["n"] < 3:
        raise ServerError("boom")
    return "ok"

assert with_retry(flaky, sleep=lambda s: None) == "ok"
assert calls["n"] == 3, calls

class BadRequest(Exception):
    status_code = 400

def bad():
    raise BadRequest("nope")

try:
    with_retry(bad, sleep=lambda s: None)
    raise AssertionError("should have raised")
except BadRequest:
    pass

print("PASS 2/2: 503 retried to success, 400 not retried")