import asyncio
import hashlib
import time
import urllib.robotparser
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import httpx
from app.core.security import SSRFBlockedError, validate_public_url

USER_AGENT = "CompetexBot/1.0 (+https://competex.lk/about)"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024  # 2 MB cap
MAX_REDIRECTS = 5
MIN_HOST_INTERVAL_SEC = 2.0


@dataclass
class FetchResult:
    url: str
    final_url: str
    status_code: int
    content_type: str
    body_text: str
    content_hash: str
    etag: str | None = None
    last_modified: str | None = None
    not_modified: bool = False
    robots_allowed: bool = True


class RespectfulFetcher:
    """
    SSRF-hardened, robots.txt-compliant, rate-throttled HTTP fetcher.
    Validates initial URL AND every redirect hop against private/loopback/link-local IPs.
    """

    def __init__(self, *, resolve_dns: bool = True, min_host_interval: float = MIN_HOST_INTERVAL_SEC):
        self.resolve_dns = resolve_dns
        self.min_host_interval = min_host_interval
        self._robots_cache: dict[str, tuple[float, urllib.robotparser.RobotFileParser | None]] = {}
        self._host_last_fetch: dict[str, float] = {}

    async def _throttle_host(self, host: str) -> None:
        last = self._host_last_fetch.get(host)
        if last is not None:
            wait = self.min_host_interval - (time.monotonic() - last)
            if wait > 0:
                await asyncio.sleep(wait)
        self._host_last_fetch[host] = time.monotonic()

    async def check_robots_allowed(self, client: httpx.AsyncClient, url: str) -> bool:
        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        cached = self._robots_cache.get(base)
        now = time.monotonic()
        if cached and (now - cached[0]) < 86400:
            rp = cached[1]
            return True if rp is None else rp.can_fetch(USER_AGENT, url)

        robots_url = f"{base}/robots.txt"
        try:
            validate_public_url(robots_url, resolve_dns=self.resolve_dns)
            resp = await client.get(robots_url, headers={"User-Agent": USER_AGENT}, timeout=8.0, follow_redirects=False)
            if resp.status_code == 200:
                rp = urllib.robotparser.RobotFileParser()
                rp.parse(resp.text.splitlines())
                self._robots_cache[base] = (now, rp)
                return rp.can_fetch(USER_AGENT, url)
        except Exception:
            pass

        self._robots_cache[base] = (now, None)
        return True

    async def fetch(
        self,
        url: str,
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        check_robots: bool = True,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> FetchResult:
        current_url = validate_public_url(url, resolve_dns=self.resolve_dns)

        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(12.0, connect=6.0),
            follow_redirects=False,
            transport=transport,
        ) as client:
            if check_robots:
                allowed = await self.check_robots_allowed(client, current_url)
                if not allowed:
                    return FetchResult(
                        url=url,
                        final_url=current_url,
                        status_code=403,
                        content_type="text/plain",
                        body_text="",
                        content_hash="",
                        robots_allowed=False,
                    )

            for _hop in range(MAX_REDIRECTS + 1):
                host = urlparse(current_url).hostname or ""
                if self.min_host_interval > 0:
                    await self._throttle_host(host)

                resp = await client.get(current_url, headers=headers)
                if resp.status_code in (301, 302, 303, 307, 308):
                    location = resp.headers.get("location")
                    if not location:
                        break
                    next_url = urljoin(current_url, location)
                    # CRITICAL: Re-validate redirect target against SSRF!
                    current_url = validate_public_url(next_url, resolve_dns=self.resolve_dns)
                    continue

                if resp.status_code == 304:
                    return FetchResult(
                        url=url,
                        final_url=current_url,
                        status_code=304,
                        content_type=resp.headers.get("content-type", ""),
                        body_text="",
                        content_hash="",
                        etag=resp.headers.get("etag") or etag,
                        last_modified=resp.headers.get("last-modified") or last_modified,
                        not_modified=True,
                    )

                raw_bytes = resp.content[:MAX_RESPONSE_BYTES]
                text = raw_bytes.decode(resp.encoding or "utf-8", errors="ignore")
                content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
                return FetchResult(
                    url=url,
                    final_url=current_url,
                    status_code=resp.status_code,
                    content_type=resp.headers.get("content-type", ""),
                    body_text=text,
                    content_hash=content_hash,
                    etag=resp.headers.get("etag"),
                    last_modified=resp.headers.get("last-modified"),
                )

        raise SSRFBlockedError("Exceeded maximum safe redirect hops")
