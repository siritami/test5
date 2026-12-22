#!/usr/bin/env python3
"""Render one URL through the invisible-playwright WebSocket server."""
import json
import sys
import time

from playwright.sync_api import sync_playwright


def main() -> int:
    if len(sys.argv) < 3:
        return 2
    endpoint, url = sys.argv[1], sys.argv[2]
    proxy = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else None

    with sync_playwright() as playwright:
        browser = playwright.firefox.connect(endpoint)
        context = None
        page = None
        try:
            options = {}
            if proxy:
                options["proxy"] = {"server": proxy}
            context = browser.new_context(**options)
            page = context.new_page()
            response = page.goto(url, wait_until="domcontentloaded", timeout=120000)
            title = ""
            for attempt in range(6):
                try:
                    title = page.title()
                except Exception:
                    title = ""
                if response is not None and response.status < 400 and "just a moment" not in title.lower():
                    break
                time.sleep(6)
                try:
                    response2 = page.reload(wait_until="domcontentloaded", timeout=120000)
                    if response2 is not None:
                        response = response2
                except Exception:
                    pass
            try:
                cookies = context.cookies(url)
                cookie_header = "; ".join(
                    f"{cookie.get('name')}={cookie.get('value')}"
                    for cookie in cookies
                    if cookie.get("name")
                )
            except Exception:
                cookie_header = ""
            user_agent = page.evaluate("navigator.userAgent")
            status = response.status if response is not None else 0
            title = page.title()
            print(json.dumps({
                "html": page.content(),
                "cookies": cookie_header,
                "user_agent": user_agent,
                "status": status,
                "title": title,
            }, ensure_ascii=False))
            return 0
        finally:
            if page is not None:
                try:
                    page.close()
                except Exception:
                    pass
            if context is not None:
                try:
                    context.close()
                except Exception:
                    pass


if __name__ == "__main__":
    raise SystemExit(main())
