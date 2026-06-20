"""Minimal Plaud Web API client for user-owned workflow automation."""

from __future__ import annotations

import json
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable


DEFAULT_API_BASE = "https://api.plaud.ai"


class PlaudWebError(RuntimeError):
    """Raised when Plaud Web returns a failed response."""


class PlaudWebClient:
    """Small client for selected Plaud Web endpoints.

    The client expects a Plaud Web bearer token from the user's own signed-in
    browser session. It handles Plaud's region redirect response by switching
    the API base URL and retrying the original request once.
    """

    def __init__(
        self,
        token: str,
        api_base: str = DEFAULT_API_BASE,
        opener: Callable[[urllib.request.Request], Any] | None = None,
    ) -> None:
        token = token.strip()
        if not token:
            raise PlaudWebError("Missing Plaud Web token.")
        if not token.lower().startswith("bearer "):
            token = f"bearer {token}"
        self.token = token
        self.api_base = api_base.rstrip("/")
        self._opener = opener or urllib.request.urlopen

    def request(self, method: str, path: str, body: Any | None = None) -> Any:
        if not path.startswith("/"):
            path = f"/{path}"
        payload = self._request_once(method, path, body)
        if isinstance(payload, dict) and payload.get("status") == -302:
            regional = payload.get("data", {}).get("domains", {}).get("api")
            if regional and regional.rstrip("/") != self.api_base:
                self.api_base = regional.rstrip("/")
                payload = self._request_once(method, path, body)
        return payload

    def _request_once(self, method: str, path: str, body: Any | None = None) -> Any:
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            f"{self.api_base}{path}",
            data=data,
            method=method.upper(),
            headers={
                "Authorization": self.token,
                "Accept": "application/json, text/plain, */*",
                "Content-Type": "application/json",
                "edit-from": "web",
                "app-platform": "web",
                "User-Agent": "plaud-web-workflows/0.1",
            },
        )
        try:
            with self._opener(request, timeout=45) as response:
                raw = response.read().decode("utf-8", errors="replace")
        except TypeError:
            with self._opener(request) as response:
                raw = response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            raise PlaudWebError(raw or f"HTTP {exc.code}") from exc
        except urllib.error.URLError as exc:
            raise PlaudWebError(str(exc.reason)) from exc

        return json.loads(raw) if raw else {}

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        if params:
            clean = {key: value for key, value in params.items() if value is not None}
            query = urllib.parse.urlencode(clean)
            path = f"{path}?{query}" if query else path
        return self.request("GET", path)

    def post(self, path: str, body: Any) -> Any:
        return self.request("POST", path, body)

    def patch(self, path: str, body: Any) -> Any:
        return self.request("PATCH", path, body)

    def download_url(self, url: str, destination: Path) -> int:
        request = urllib.request.Request(url, headers={"User-Agent": "plaud-web-workflows/0.1"})
        try:
            with self._opener(request, timeout=120) as response:
                data = response.read()
        except TypeError:
            with self._opener(request) as response:
                data = response.read()
        except urllib.error.HTTPError as exc:
            raise PlaudWebError(f"download failed: HTTP {exc.code}") from exc
        except urllib.error.URLError as exc:
            raise PlaudWebError(f"download failed: {exc.reason}") from exc

        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        return len(data)


def require_ok(payload: Any) -> Any:
    if isinstance(payload, dict) and payload.get("status") not in (None, 0):
        message = payload.get("msg") or payload.get("message") or payload
        raise PlaudWebError(str(message))
    return payload
