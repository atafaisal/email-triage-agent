import random
import time

TRANSIENT_STATUS = {408, 429, 500, 502, 503, 504}

def _status(e):
    return (
        getattr(e, "status", None)
        or getattr(e, "status_code", None)
        or getattr(getattr(e, "response", None), "status_code", None)
    )

def is_transient(e):
    if _status(e) in TRANSIENT_STATUS:
        return True
    return type(e).__name__ in {"Timeout", "APITimeoutError", "ConnectTimeout",
        "ReadTimeout", "ConnectionError", "APIConnectionError",}

def with_retry(fn, *args, max_attempts=3, base_delay=0.5, sleep=time.sleep, **kw):
    for attempt in range(1, max_attempts +1):
        try:
            return fn(*args, **kw)
        except Exception as e:
            if not is_transient(e) or attempt == max_attempts:
                raise
            delay = base_delay * (2 ** (attempt - 1)) + random.uniform(0, 0.25)
            print(f"attempt {attempt} failed ({type(e).__name__}); retrying in {delay:.2f}s")
            sleep(delay)
