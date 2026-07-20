# Feasibility spike findings — 2026-07-20

Ran `spike_feasibility.py` to answer two pre-build questions before
committing to the full v1 build. Both answers matter for the effort
estimate.

## Q1: Can shopgoodwill.com be scraped with plain HTTP requests?

**No.** shopgoodwill is a full Angular SPA. All three probed pages
(home, ending-soon auctions, jewelry category) return the same
Angular shell with `<app-root>` and `ng-version` markers. Zero
`<a href="/item/N">` links, zero "current bid" / "buy now" / "time
left" text in the raw HTML. Real content only appears after JS
execution.

Additional signals of hardened bot protection:
- Google reCAPTCHA loaded on every page
- No obvious `/api/` URL exposed in the homepage HTML (would have
  suggested an easy JSON backend to hit directly)

**Implication:** the scraper needs a headless browser (Playwright
or Selenium), OR we need to spend real time reverse-engineering
their internal Angular-to-backend API by opening the site in Chrome
DevTools and watching Network activity while browsing. Neither is
the "plain requests + BeautifulSoup" path the original scope
assumed.

**Effort impact:**
- Playwright route: +6-10 hours over the original scraper estimate
  (install Playwright, headless browser lifecycle management, wait
  strategies for AJAX loads, session persistence)
- API-reverse-engineering route: 2-4 hours of manual investigation
  in DevTools by whoever's willing to do that browser-side. If it
  works, the API-based scraper is easier than the Playwright
  scraper. If they've obfuscated the API or require auth tokens
  extracted from the browser, this collapses back to Playwright.

## Q2: Does eBay sold-listings HTML still parse cleanly?

**No, worse than expected.** All three sold-listings queries
(`nintendo nes cartridge`, `vintage pyrex bowl`, `rolex submariner`)
returned HTTP 403 with a 1,832-byte block page. eBay's bot
detection blocks the request outright with a basic User-Agent
header, before we even get HTML to parse.

**Implication:** the free-scrape path for eBay pricing is not
viable from a residential IP without more sophisticated bot
evasion (rotating IPs, real browser fingerprints, session cookies).
Real options:
1. eBay official Browse API (free tier, but Sold-price data is
   restricted to the Marketplace Insights API which requires
   higher access tier / eBay Partner Network approval)
2. Third-party services (130point.com for cards, Terapeak at $27/mo
   bundled with an eBay Store subscription)
3. Playwright with a persistent session (medium reliability;
   still risks IP blocks)
4. Claude-only value estimates (much wider error bars, but zero
   infra cost and no scraping)

## Q3: Does goodwillfinds.com even exist?

**Unclear.** `nslookup goodwillfinds.com` returns SERVFAIL. Either:
- The domain never existed under this exact name (I may have had
  the name wrong when writing the original scope)
- The site was launched briefly and taken down
- Some other naming (`shopgoodwillfinds`, `findsgoodwill`, etc.)

Requires 10 minutes of manual verification (google "Goodwill online
fixed price marketplace" and see what the actual URL is).

## Revised effort estimate

Original v1: 15-25 hours. Realistic revised estimate given the
findings:

| Path | Effort | Reliability | Ongoing cost |
|---|---|---|---|
| Playwright-based shopgoodwill scraper + eBay-Playwright pricing | 30-45 hours | Medium (breaks when either site's DOM shifts) | $50-150/mo Claude |
| shopgoodwill API discovery + eBay official Browse API (limited) | 25-35 hours (if API discovery pans out) | Higher (structured JSON is stable) | $50-150/mo Claude + potential eBay tier fees |
| shopgoodwill Playwright + Claude-only value estimates (no eBay) | 20-30 hours | Lower on value accuracy | $50-150/mo Claude |
| Pivot target sources entirely (Craigslist, estate sales, Mercari, etc.) | 15-25 hours to build the new-source scraper | Depends on source | $50-150/mo Claude |

## Recommendations

**Highest-leverage next step:** 30 minutes of manual browser work by
the operator (or someone else, not this bot):

1. Open shopgoodwill.com in Chrome, open DevTools → Network tab,
   filter by XHR/Fetch, browse a few pages. Screenshot or copy the
   list of API URLs the Angular app calls. That answers whether the
   API route is feasible.
2. Confirm the actual URL of Goodwill's fixed-price marketplace
   (goodwillfinds.com doesn't resolve).
3. Decide whether the "pivot target sources" option (Craigslist,
   estate sales, Mercari) is more attractive given the friction on
   the Goodwill path.

**If we proceed on the Goodwill path anyway,** the practical build
is:
- Playwright for shopgoodwill (accept the effort)
- Claude-only value estimates for v1 (skip eBay entirely until we
  have signal that the scanner is worth the price-data investment)
- Reassess whether to add eBay Marketplace Insights or Terapeak
  once we know if the scanner produces actionable finds

## What I did NOT try in this spike

- Loading the Angular JS bundle to search for API URL patterns
  (would require pulling the ~1MB bundle and searching)
- Using Playwright directly to verify shopgoodwill renders correctly
  (would answer the "yes it works with a real browser" question
  definitively, but confirms the assumption we already have)
- Testing eBay's official Browse API (requires developer-account
  setup, not appropriate for a 3-hour spike)
- Testing alternate thrift sources (Craigslist, estate sales,
  Mercari, Whatnot) — would double the spike scope

## Files in this spike

- `spike_feasibility.py` — the probe script (kept for reference, can
  be rerun any time to check whether the sites' anti-bot posture
  changes)
