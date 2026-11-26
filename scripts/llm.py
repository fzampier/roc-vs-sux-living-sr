"""HTTP layer for the API-based LLM readers: API keys, retries with backoff, OpenAI-compatible chat requests.

Claude's stages (adjudication, calibration reader) run in Claude Code, not through an API (see screen_ta.py).

Keys come from the provider's environment variable or, failing that, from the key file (NMB_KEYS_FILE, default
~/Desktop/api.md: a heading line naming the provider, then the key on the next non-empty line). Keys are never
returned in call records, error messages or logs.
"""
import datetime
import hashlib
import json
import os
import socket
import time
import urllib.error
import urllib.request
from pathlib import Path

PROVIDERS = {
    "zai": {"base": "https://api.z.ai/api/paas/v4", "env": "ZAI_API_KEY", "heading": "z.ai"},
    "moonshot": {"base": "https://api.moonshot.ai/v1", "env": "MOONSHOT_API_KEY", "heading": "kimi"},
    "deepseek": {"base": "https://api.deepseek.com", "env": "DEEPSEEK_API_KEY", "heading": "deepseek"},
    "qwen": {"base": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "env": "DASHSCOPE_API_KEY",
             "heading": "qwen"},
    "openrouter": {"base": "https://openrouter.ai/api/v1", "env": "OPENROUTER_API_KEY", "heading": "openrouter"},
    "openai": {"base": "https://api.openai.com/v1", "env": "OPENAI_API_KEY", "heading": "openai"},
}
KEYS_FILE = Path(os.environ.get("NMB_KEYS_FILE", str(Path.home() / "Desktop" / "api.md")))
RETRY_STATUS = {408, 409, 429, 500, 502, 503, 504, 529}
MAX_ATTEMPTS = 5
MAX_RETRY_AFTER = 120.0


class LLMError(Exception):
    pass


def load_key(provider, keys_file=None):
    spec = PROVIDERS[provider]
    if os.environ.get(spec["env"]):
        return os.environ[spec["env"]]
    path = Path(keys_file) if keys_file else KEYS_FILE
    if path.exists():
        lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        for heading, value in zip(lines, lines[1:]):
            if heading.lower() == spec["heading"]:
                return value
    raise LLMError("no API key for %s: set %s or add a '%s' entry to the key file"
                   % (provider, spec["env"], spec["heading"]))


def _urlopen(request, timeout):
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, dict(response.headers), response.read()


def _retry_after(headers):
    try:
        return min(float((headers or {}).get("Retry-After")), MAX_RETRY_AFTER)
    except (TypeError, ValueError):
        return None


def post_json(url, headers, body, timeout, send=None, sleep=time.sleep):
    """POST JSON; retry 408/409/429/5xx, timeouts, connection errors and error bodies. Returns (status, body, secs)."""
    send = send or _urlopen
    data = json.dumps(body).encode("utf-8")
    last = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        request = urllib.request.Request(url, data=data, headers=dict(headers, **{"Content-Type": "application/json"}),
                                         method="POST")
        wait = None
        started = time.monotonic()
        try:
            status, _headers, raw = send(request, timeout)
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and "error" in parsed and not ({"choices", "content"} & set(parsed)):
                last = "error body: %s" % json.dumps(parsed["error"])[:300]
            else:
                return status, parsed, round(time.monotonic() - started, 3)
        except urllib.error.HTTPError as exc:
            detail = exc.read()[:300].decode("utf-8", "replace") if exc.fp else ""
            last = "HTTP %d: %s" % (exc.code, detail)
            if exc.code not in RETRY_STATUS:
                raise LLMError("%s from %s" % (last, url))
            wait = _retry_after(exc.headers)
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, ValueError) as exc:
            last = "%s: %s" % (type(exc).__name__, exc)
        if attempt < MAX_ATTEMPTS:
            sleep(wait if wait is not None else float(2 ** attempt))
    raise LLMError("gave up after %d attempts on %s (%s)" % (MAX_ATTEMPTS, url, last))


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _record(provider, url, model, params, prompt, status, response, elapsed):
    """What a call archives: everything except the key and the full prompt text (stored once per run)."""
    return {"provider": provider, "url": url, "timestamp": _now(),
            "request": {"model": model, "params": params, "prompt_sha256": _sha(prompt)},
            "status": status, "elapsed_s": elapsed, "response": response}


def chat(provider, model, messages, params, send=None, timeout=300):
    """OpenAI-compatible chat completion (Z.ai, Moonshot, DeepSeek, Qwen, OpenRouter, OpenAI)."""
    url = PROVIDERS[provider]["base"] + "/chat/completions"
    body = dict(params, model=model, messages=messages)
    headers = {"Authorization": "Bearer " + load_key(provider)}
    status, response, elapsed = post_json(url, headers, body, timeout, send=send)
    return _record(provider, url, model, params, messages, status, response, elapsed)
