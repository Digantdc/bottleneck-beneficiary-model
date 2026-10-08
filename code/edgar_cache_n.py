#!/usr/bin/env python3
"""edgar_cache_n.py - Lane D-N: polite, cached EDGAR fetcher (SEC fair access).

* <= 5 requests/second (one request start every >= 0.21 s, single thread), User-Agent
  "bottleneck-beneficiary-model/0.1 (<SEC_CONTACT>)" (SEC_CONTACT from the environment; source
  ../sp500-dashboard/pipeline/env.sh first). The contact value is never printed or logged.
* every response body is cached gzip-compressed under data/edgar_8k_text/ (path chosen by the caller), so reruns
  are free; offline=True never touches the network (CacheMiss on a missing file).
* HTTP 403/429 (rate limiting) -> pause, and after MAX_THROTTLE such pauses raise Throttled so the caller can stop
  cleanly and write its resume point; 404 -> NotFound (cached as a small marker so it is not retried).
"""
import gzip
import json
import os
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path

MIN_INTERVAL = 0.21          # seconds between request starts (< 5 requests/second)
MAX_THROTTLE = 3             # 403/429 pauses before giving up (stop cleanly, resume later)
THROTTLE_PAUSE = 300         # seconds


class CacheMiss(Exception):
    pass


class NotFound(Exception):
    pass


class Throttled(Exception):
    pass


class BudgetExceeded(Exception):
    pass


class Fetcher:
    def __init__(self, offline=False, budget=6000, log=print):
        self.offline, self.budget, self.log = offline, budget, log
        self.n_net = self.n_cache = self.n_404 = self.n_throttle = 0
        self._last = 0.0
        self._ua = None
        self._ctx = None

    def _setup(self):
        if self._ua is None:
            contact = os.environ.get("SEC_CONTACT", "").strip()
            if not contact:
                raise SystemExit("SEC_CONTACT not set - source ../sp500-dashboard/pipeline/env.sh first (SEC fair-access User-Agent)")
            self._ua = f"bottleneck-beneficiary-model/0.1 ({contact})"
            try:
                import certifi
                self._ctx = ssl.create_default_context(cafile=certifi.where())
            except Exception:  # noqa: BLE001
                self._ctx = ssl.create_default_context()

    def _http(self, url: str) -> bytes:
        if self.offline:
            raise CacheMiss(url)
        if self.n_net >= self.budget:
            raise BudgetExceeded(f"network budget {self.budget} reached")
        self._setup()
        req = urllib.request.Request(url, headers={"User-Agent": self._ua, "Accept-Encoding": "gzip"})
        waits = [2, 5, 10, 20, 40]
        for att in range(len(waits) + 1):
            dt = time.time() - self._last
            if dt < MIN_INTERVAL:
                time.sleep(MIN_INTERVAL - dt)
            self._last = time.time()
            self.n_net += 1
            try:
                with urllib.request.urlopen(req, timeout=90, context=self._ctx) as r:
                    b = r.read()
                    if r.headers.get("Content-Encoding") == "gzip":
                        b = gzip.decompress(b)
                    return b
            except urllib.error.HTTPError as ex:
                if ex.code == 404:
                    raise NotFound(url) from None
                if ex.code in (403, 429):
                    self.n_throttle += 1
                    if self.n_throttle > MAX_THROTTLE:
                        raise Throttled(f"HTTP {ex.code} x{self.n_throttle}") from None
                    self.log(f"HTTP {ex.code} (rate limit?) - pausing {THROTTLE_PAUSE} s ({self.n_throttle}/{MAX_THROTTLE})")
                    time.sleep(THROTTLE_PAUSE)
                    continue
                if ex.code < 500 or att == len(waits):
                    raise
                time.sleep(waits[att])
            except (urllib.error.URLError, TimeoutError, ConnectionError) as ex:
                if att == len(waits):
                    raise
                self.log(f"network error {type(ex).__name__}: retry in {waits[att]} s")
                time.sleep(waits[att])
        raise RuntimeError("unreachable")

    def get(self, url: str, cache: Path, refresh=False) -> bytes:
        """Body of url, from cache when present. A cached 404 marker raises NotFound without a request."""
        cache = Path(cache)
        miss = cache.with_name(cache.name + ".404")
        if not refresh:
            if cache.exists():
                self.n_cache += 1
                with gzip.open(cache, "rb") as fh:
                    return fh.read()
            if miss.exists():
                self.n_cache += 1
                raise NotFound(url)
        try:
            b = self._http(url)
        except NotFound:
            self.n_404 += 1
            miss.parent.mkdir(parents=True, exist_ok=True)
            miss.write_text(url)
            raise
        cache.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache.with_name(cache.name + ".tmp")
        with gzip.open(tmp, "wb") as fh:
            fh.write(b)
        os.replace(tmp, cache)
        return b

    def get_json(self, url: str, cache: Path, refresh=False) -> dict:
        return json.loads(self.get(url, cache, refresh))
