"""
spike_feasibility.py

One-off exploratory script to answer two questions before we commit
to building the scanner:

1. Does shopgoodwill.com's listing pages render server-side (so plain
   requests + BeautifulSoup works), or does it require JS execution
   (which forces Playwright / a headless browser and doubles the
   scraper's build effort)?

2. Does eBay's sold-listings HTML (search with _sop=13) still parse
   cleanly with BeautifulSoup, or has eBay rearranged things such
   that we'd need their paid API for pricing data?

Reports HTML size, HTTP status, and a small signal-check: whether
the fetched page contains item-listing markers we'd need to parse.
"""
from __future__ import annotations

import re
import sys
import time
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup


UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0 Safari/537.36"
)
HEADERS = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"}


def fetch(url: str) -> tuple[int, str, int]:
    r = requests.get(url, headers=HEADERS, timeout=20)
    return r.status_code, r.text, len(r.text)


def signal_count(html: str, patterns: list[str]) -> dict[str, int]:
    return {p: len(re.findall(p, html, re.IGNORECASE)) for p in patterns}


def probe_shopgoodwill() -> None:
    print("\n" + "=" * 70)
    print("SHOPGOODWILL PROBES")
    print("=" * 70)

    urls = [
        # Homepage — should show hot items
        ("home", "https://shopgoodwill.com/"),
        # "Ending soon" auctions — good candidate for a scanner target
        ("ending-soon", "https://shopgoodwill.com/categories?st=&sg=Closing+Today&c=0&s=&lp=0&hp=999999&sbn=&spo=false&snpo=false&socs=false&sdlo=&sdhi=&sd=false&sca=false&p=1&ps=40&desc=false&ss=0&min=1&max=99&col=0"),
        # A category listing
        ("cat-jewelry", "https://shopgoodwill.com/categories/jewelry"),
    ]

    for label, url in urls:
        try:
            status, html, size = fetch(url)
        except Exception as e:
            print(f"[{label}] ERROR: {e}")
            continue
        soup = BeautifulSoup(html, "lxml")
        # heuristics: item cards typically use links to /item/<id>
        item_links = soup.find_all("a", href=re.compile(r"/item/\d+"))
        title_tags = soup.find_all(class_=re.compile(r"item.*title|item.*name", re.I))
        sig = signal_count(html, [
            r"shopgoodwill", r"current[- ]?bid", r"buy[- ]?now",
            r"/item/\d+", r"time[- ]?left",
        ])
        # Signal for JS-only rendering: presence of an Angular / React root
        # and a small body with no visible items
        js_markers = signal_count(html, [
            r"<app-root", r"ng-version", r"data-reactroot",
            r"__NEXT_DATA__", r"<div id=\"?root\"?",
        ])
        print(f"\n[{label}] {url[:80]}...")
        print(f"  HTTP {status}, HTML {size:,} bytes")
        print(f"  <a href=/item/N> tags: {len(item_links)}")
        print(f"  item title-ish class tags: {len(title_tags)}")
        print(f"  signal counts: {sig}")
        print(f"  JS-framework markers: {js_markers}")
        time.sleep(3)


def probe_ebay_sold() -> None:
    print("\n" + "=" * 70)
    print("EBAY SOLD-LISTINGS PROBE")
    print("=" * 70)

    # A commonly-sought collectible: original Nintendo NES cartridge
    queries = [
        "nintendo nes cartridge",
        "vintage pyrex bowl",
        "rolex submariner",  # high-value stress test
    ]

    for q in queries:
        # _sop=13 = sort by "recently sold", LH_Sold=1 = sold items, LH_Complete=1 = completed
        url = (
            f"https://www.ebay.com/sch/i.html?_nkw={quote_plus(q)}"
            f"&_sop=13&LH_Sold=1&LH_Complete=1"
        )
        try:
            status, html, size = fetch(url)
        except Exception as e:
            print(f"[{q}] ERROR: {e}")
            continue
        soup = BeautifulSoup(html, "lxml")

        # eBay sold-price tags are usually in span.s-item__price or similar
        price_tags = soup.select("span.s-item__price")
        title_tags = soup.select("div.s-item__title, span.s-item__title")
        # Sold-date indicator
        sold_indicators = soup.find_all(string=re.compile(r"Sold\s+\w+\s+\d", re.I))
        sig = signal_count(html, [
            r"s-item__price", r"s-item__title", r"Sold\s+\w",
            r"itemsummary", r"data-viewport",
        ])
        print(f"\n[{q}]")
        print(f"  HTTP {status}, HTML {size:,} bytes")
        print(f"  <span.s-item__price> tags: {len(price_tags)}")
        print(f"  <span.s-item__title> tags: {len(title_tags)}")
        print(f"  'Sold DATE' text nodes: {len(sold_indicators)}")
        print(f"  signal counts: {sig}")
        if price_tags:
            print(f"  first 5 prices seen: {[p.get_text(strip=True) for p in price_tags[:5]]}")
        time.sleep(3)


def probe_goodwillfinds() -> None:
    print("\n" + "=" * 70)
    print("GOODWILLFINDS PROBE (fixed-price, newer 2022 site)")
    print("=" * 70)

    urls = [
        ("home", "https://www.goodwillfinds.com/"),
        ("collectibles", "https://www.goodwillfinds.com/collectibles/"),
    ]
    for label, url in urls:
        try:
            status, html, size = fetch(url)
        except Exception as e:
            print(f"[{label}] ERROR: {e}")
            continue
        soup = BeautifulSoup(html, "lxml")
        item_links = soup.find_all("a", href=re.compile(r"/product/|/p/"))
        sig = signal_count(html, [
            r"goodwillfinds", r"\$\d+\.\d\d", r"add[- ]to[- ]cart",
            r"/product/", r"/p/",
        ])
        js_markers = signal_count(html, [
            r"<app-root", r"ng-version", r"data-reactroot",
            r"__NEXT_DATA__", r"<div id=\"?root\"?",
        ])
        print(f"\n[{label}] {url}")
        print(f"  HTTP {status}, HTML {size:,} bytes")
        print(f"  product-link tags: {len(item_links)}")
        print(f"  signal counts: {sig}")
        print(f"  JS-framework markers: {js_markers}")
        time.sleep(3)


if __name__ == "__main__":
    probe_shopgoodwill()
    probe_goodwillfinds()
    probe_ebay_sold()
    print("\ndone.")
