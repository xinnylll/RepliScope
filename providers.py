"""Optional Chat Completions transport for the supported CLI.

The scientific modules in scope/ are frozen. Structured.ask supplies the same
instructions, schema checks and retry feedback to both transports. The canonical
request stays reconstructible by scope.verify; the wire hash covers the JSON
actually sent after removing the DashScope-only flag.
"""
import ipaddress
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from scope.pipeline import Structured
from scope.record import Live, SYSTEM, canonical, digest, load, save
from scope.verify import body, require

ADAPTER = "chat-completions-v1"


def endpoint(base):
    """Return a validated completion URL and whether it is local."""
    if not base or any(ord(c) <= 32 for c in base) or any(c in base for c in "\\?#"):
        raise ValueError("Use a base URL without whitespace, query or fragment")
    parts = urllib.parse.urlsplit(base)
    if not parts.hostname or parts.username is not None or parts.password is not None:
        raise ValueError("A host is required. Do not embed credentials in the URL")
    if parts.port == 0:
        raise ValueError("Invalid port")
    host = parts.hostname.lower()
    try:
        local = ipaddress.ip_address(host).is_loopback
    except ValueError:
        local = host == "localhost"
    if parts.scheme != "https" and not (local and parts.scheme == "http"):
        raise ValueError("Use HTTPS, or HTTP on a loopback address")
    base = base.rstrip("/")
    if base.endswith("/chat/completions"):
        raise ValueError("Use the API root, for example https://host.example/v1")
    return base + "/chat/completions", local


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Redirect refused", headers, fp)


def wire_payload(envelope):
    return {k: v for k, v in envelope.items() if k != "enable_thinking"}


class ChatTransport(Live):
    def __init__(self, rec, model, limit, base):
        model = model or os.getenv("REPLISCOPE_MODEL")
        if not model or not model.strip():
            raise ValueError("Set REPLISCOPE_MODEL or --model for a custom endpoint")
        super().__init__(rec, model=model, limit=limit)
        self.url, local = endpoint(base)
        self.key = os.getenv("REPLISCOPE_API_KEY", "")
        if not self.key and not local:
            raise ValueError("A custom remote endpoint needs its own REPLISCOPE_API_KEY")
        if self.key and (self.key in self.url or self.key in model):
            raise ValueError("Remove the credential from the URL or model")
        self.opener = urllib.request.build_opener(NoRedirect())

    def ask(self, task, contents, label, max_tokens=2800):
        meta = dict(label=label, task=task, system=SYSTEM, fields=sorted(contents),
                    model=self.model, max_tokens=max_tokens)
        envelope = body(meta, contents)
        wire = wire_payload(envelope)
        data = canonical(wire)
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.key:
            if self.key.encode() in data:
                raise ValueError("Credential in prompt")
            headers["Authorization"] = "Bearer " + self.key
        request = urllib.request.Request(self.url, data=data, headers=headers)
        for attempt in range(3):
            if self.index >= self.limit:
                raise RuntimeError("Run call budget exceeded")
            self.index += 1
            number = f"{self.index:02d}"
            private = self.rec.root / "private"
            private.mkdir(exist_ok=True)
            save(private / f"{number}.json", envelope)
            self.rec.emit("send", call=number, request=digest(envelope), adapter=ADAPTER,
                          endpoint_hash=digest(self.url), wire_request=digest(wire), **meta)
            start = time.monotonic()
            try:
                with self.opener.open(request, timeout=135) as stream:
                    result = json.load(stream)
                choice = result["choices"][0]
                text = choice["message"]["content"]
                if not isinstance(text, str) or not result.get("id") or not result.get("model"):
                    raise ValueError("Expected a response id, model and text content")
                reply = dict(request=digest(envelope), id=result["id"], model=result["model"],
                             usage=result.get("usage"), finish_reason=choice.get("finish_reason"),
                             seconds=round(time.monotonic()-start, 3), text=text)
                if self.key and self.key.encode() in canonical(reply):
                    raise RuntimeError("Credential in response")
            except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
                code = getattr(error, "code", None)
                self.rec.emit("request_error", call=number, label=label, code=code,
                              error_type=type(error).__name__)
                if attempt == 2 or (code is not None and code < 500 and code not in (408, 429)):
                    raise RuntimeError(f"Provider failure: {type(error).__name__} {code}") from None
            else:
                self.rec.seal(f"responses/{number}.json", reply, "receive")
                try:
                    obj = json.loads(text)
                    if not isinstance(obj, dict):
                        raise ValueError("Expected a JSON object")
                    return obj
                except ValueError as error:
                    self.rec.emit("request_error", call=number, label=label, code=None,
                                  error_type=type(error).__name__)
                    if attempt == 2:
                        raise RuntimeError("Provider did not return a JSON object") from None
            time.sleep(2**attempt)


class CompatibleAgent(Structured, ChatTransport):
    """Structured.ask delegates to ChatTransport.ask through super()."""


def agent_for(rec, model=None, limit=24):
    base = os.getenv("REPLISCOPE_BASE_URL")
    if base is None:
        agent = Structured(rec, model=model, limit=limit)
        identity = (None, None)
    else:
        agent = CompatibleAgent(rec, model=model, limit=limit, base=base)
        identity = (ADAPTER, digest(agent.url))
    for e in rec.events:
        if e["action"] == "send":
            require((e.get("adapter"), e.get("endpoint_hash")) == identity,
                    "Cannot switch endpoints during recovery. Start a new attempt.")
    return agent


def verify_transport(rec, calls):
    identities = {(e.get("adapter"), e.get("endpoint_hash")) for e in calls.values()}
    require(len(identities) == 1, "Missing or mixed provider configuration")
    adapter, address = identities.pop()
    if adapter is None:
        require(address is None and all("wire_request" not in e for e in calls.values()),
                "Unexpected provider fields")
        return
    require(adapter == ADAPTER and "providers.py" in rec.events[0].get("distribution", {}),
            "Unregistered transport")
    for num, event in calls.items():
        for value in (address, event.get("wire_request")):
            require(isinstance(value, str) and len(value) == 64 and
                    all(c in "0123456789abcdef" for c in value), "Invalid transport hash")
        private = rec.root / "private" / f"{num}.json"
        if private.exists():
            require(digest(wire_payload(load(private))) == event["wire_request"],
                    "Wire request differs from the canonical request")
