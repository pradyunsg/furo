"""Screenshots of the kitchen-sink pages for VisualCI.

Serves the built docs (build/docs), then takes a full-page screenshot of each
kitchen-sink page in light and dark mode, both left to right and with
dir="rtl" set on the page, into visualci-out (or $VISUALCI_OUT).
"""

import functools
import http.server
import os
import pathlib
import struct
import threading
import zlib

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / "build" / "docs"
OUT = pathlib.Path(os.environ.get("VISUALCI_OUT", ROOT / "visualci-out"))

PAGES = [
    "kitchen-sink/",
    "kitchen-sink/admonitions/",
    "kitchen-sink/api/",
    "kitchen-sink/blocks/",
    "kitchen-sink/generic/",
    "kitchen-sink/images/",
    "kitchen-sink/lists/",
    "kitchen-sink/sphinx-design/",
    "kitchen-sink/structure/",
    "kitchen-sink/tables/",
    "kitchen-sink/typography/",
]


def placeholder_png(size=200):
    """Return a plain grey PNG, served in place of external images so every run is the same."""
    row = b"\x00" + b"\x9a\xa5\xb1" * size
    data = zlib.compress(row * size)

    def chunk(kind, body):
        return (
            struct.pack(">I", len(body))
            + kind
            + body
            + struct.pack(">I", zlib.crc32(kind + body))
        )

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", data)
        + chunk(b"IEND", b"")
    )


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Serve the built docs without logging each request."""

    def log_message(self, *args):
        """Log nothing."""


def main():
    """Take the screenshots."""
    OUT.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(QuietHandler, directory=str(SITE))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/"
    image = placeholder_png()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for scheme in ("light", "dark"):
            context = browser.new_context(
                viewport={"width": 1280, "height": 800},
                color_scheme=scheme,
                reduced_motion="reduce",
            )
            context.route(
                lambda url: not url.startswith(base),
                lambda route: (
                    route.fulfill(body=image, content_type="image/png")
                    if route.request.resource_type == "image"
                    else route.continue_()
                ),
            )
            page = context.new_page()
            for path in PAGES:
                page.goto(base + path, wait_until="networkidle")
                for direction in ("ltr", "rtl"):
                    page.evaluate(
                        """async (dir) => {
                            document.documentElement.dir = dir;
                            for (const img of document.images) img.loading = "eager";
                            await Promise.all([...document.images].map((img) => img.decode().catch(() => {})));
                            await document.fonts.ready;
                        }""",
                        direction,
                    )
                    page.wait_for_timeout(200)
                    name = path.strip("/").replace("/", "_")
                    page.screenshot(
                        path=OUT / f"{name}-{direction}-{scheme}.png",
                        full_page=True,
                        animations="disabled",
                    )
            context.close()
        browser.close()
    server.shutdown()


if __name__ == "__main__":
    main()
