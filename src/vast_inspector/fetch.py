"""HTTP fetching with per-request timing, a size cap and scheme checks."""

from __future__ import annotations

import ipaddress
import time
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx

from vast_inspector import __version__

MAX_BYTES = 2_000_000
DEFAULT_TIMEOUT = 5.0
DEFAULT_UA = f"vast-inspector/{__version__} (+https://github.com/mzayeem17/vast-inspector)"


@dataclass
class FetchResult:
    url: str
    status: int | None
    ms: float
    body: bytes
    error: str | None = None
    timed_out: bool = False
    content_type: str | None = None


class Fetcher:
    """GETs URLs the way a player would. Inject `client` (e.g. a MockTransport) to test."""

    def __init__(
        self,
        client: httpx.Client | None = None,
        *,
        timeout: float = DEFAULT_TIMEOUT,
        max_bytes: int = MAX_BYTES,
        headers: dict[str, str] | None = None,
        clock: Callable[[], float] = time.perf_counter,
        allow_private: bool = False,
    ) -> None:
        self._own = client is None
        self.client = client or httpx.Client(follow_redirects=True, max_redirects=5)
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.headers = {"User-Agent": DEFAULT_UA, "Accept": "application/xml, text/xml, */*"}
        self.headers.update(headers or {})
        self.clock = clock
        self.allow_private = allow_private

    def close(self) -> None:
        if self._own:
            self.client.close()

    def get(self, url: str) -> FetchResult:
        url = url.strip()
        if url.startswith("//"):
            url = "https:" + url
        if not url.lower().startswith(("http://", "https://")):
            return FetchResult(url, None, 0.0, b"", error="Only http(s) URLs can be fetched.")
        if not self.allow_private and _internal_host(url):
            return FetchResult(
                url,
                None,
                0.0,
                b"",
                error="Refused: localhost / private / link-local address (allow_private to override).",
            )
        start = self.clock()
        try:
            with self.client.stream("GET", url, headers=self.headers, timeout=self.timeout) as resp:
                chunks: list[bytes] = []
                size = 0
                for chunk in resp.iter_bytes():
                    size += len(chunk)
                    if size > self.max_bytes:
                        return FetchResult(
                            url,
                            resp.status_code,
                            self._ms(start),
                            b"",
                            error=f"Response larger than {self.max_bytes:,} bytes; stopped reading.",
                        )
                    chunks.append(chunk)
                return FetchResult(
                    url,
                    resp.status_code,
                    self._ms(start),
                    b"".join(chunks),
                    content_type=resp.headers.get("content-type"),
                )
        except httpx.TimeoutException:
            return FetchResult(url, None, self._ms(start), b"", error="Timed out.", timed_out=True)
        except httpx.HTTPError as exc:
            return FetchResult(url, None, self._ms(start), b"", error=f"{type(exc).__name__}: {exc}")

    def _ms(self, start: float) -> float:
        return round((self.clock() - start) * 1000, 1)


def _internal_host(url: str) -> bool:
    """True for localhost and literal private, loopback, link-local or reserved IPs (SSRF guard)."""
    host = (urlsplit(url).hostname or "").lower()
    if host in ("localhost", "") or host.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_unspecified
