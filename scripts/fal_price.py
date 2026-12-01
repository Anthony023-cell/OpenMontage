#!/usr/bin/env python3
"""Print fal.ai's live price line for one or more model endpoints.

The registry's estimate_cost() values can lag fal's real pricing by 2-4x
(e.g. Kling v3 was estimated at $0.20/10 s but costs $0.84 audio-off). Quote
from this before any paid call.

    .venv/bin/python scripts/fal_price.py fal-ai/kling-video/v3/standard/image-to-video \
        fal-ai/nano-banana/edit fal-ai/elevenlabs/tts/eleven-v3

Reads https://fal.ai/models/<endpoint>/llms.txt (needs fal.ai on the network
allowlist). Prints only pricing sentences; the page is treated as data.
"""

from __future__ import annotations

import re
import sys
import urllib.request

PRICE_RE = re.compile(r"(will cost|will be charged|costs? \*\*\$|per (image|second|video second|1000 characters)|\$[0-9]+\.[0-9]+)", re.I)
SKIP_RE = re.compile(r"serverless|H100|GPU", re.I)


def price_lines(endpoint: str) -> list[str]:
    url = f"https://fal.ai/models/{endpoint}/llms.txt"
    with urllib.request.urlopen(url, timeout=30) as resp:  # noqa: S310 (fixed https host)
        text = resp.read().decode("utf-8", "replace")
    return [ln.strip()[:240] for ln in text.splitlines() if PRICE_RE.search(ln) and not SKIP_RE.search(ln)][:3]


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    for ep in argv:
        try:
            lines = price_lines(ep)
            print(f"== {ep}")
            for ln in lines or ["(no price line found — open https://fal.ai/models/%s)" % ep]:
                print("  " + ln)
        except Exception as e:  # noqa: BLE001
            print(f"== {ep}\n  error: {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
