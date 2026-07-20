# thrift-arb scanner: design scope

Fresh recreation of the design doc after operator decision to
segregate this project 100% from the trading bot. Original scope
was drafted in the trading-bot repo on 2026-07-20 and deleted from
there once the segregation decision was made.

Status: **v0 scaffold committed 2026-07-20.** Scanner modules not
yet built. Pre-build feasibility spike still needed before serious
build. Waiting on operator input on target categories, capital
commit, and scan cadence.

## Objective

Automate the "which thrift listing is worth buying" filtering step
of an online resell business. Operator commits capital + physical
labor (buying, receiving, listing, shipping). Claude does the
scouting, pricing research, and prioritization so operator time is
spent only on positive-EV finds instead of doom-scrolling thousands
of listings a week.

Concrete deliverable: a daily or hourly email digest of the top 5-15
finds from Goodwill's online channels, each with:
- Item title + photos (thumbnails or links)
- Current bid / fixed price
- Auction close time (if applicable)
- Claude's estimated fair value with reasoning
- Expected profit after buyer's premium, shipping, and eBay fees
- Confidence rating (obvious win vs. speculative)

Two-way email so operator can reply with commands from
`thrift_arb/email_bridge.py`'s grammar and the system tracks bids
placed and outcomes.

## Data sources

### Buy-side (thrift inventory)

| Source | Type | Feasibility | Notes |
|---|---|---|---|
| shopgoodwill.com | Auction | Medium | Central Goodwill auction site. Thousands of new listings daily. Likely JS-rendered; may need `requests-html` or Playwright. TOS review needed. Rate-limit conservatively. |
| goodwillfinds.com | Fixed price | Medium | Newer (2022), less picked-over. Same technical constraints as shopgoodwill. |
| americasthrift.com | Fixed price | Low | Small online catalog. Add later if v1 works. |
| eBay "thrift store" seller pages | Fixed / auction | Low priority | Reserved for v2. |

**Feasibility unknown to resolve in a 2-3 hour spike before serious
build:** can shopgoodwill's listing pages be reliably parsed from
plain HTTP requests, or do we need a headless browser? This
determines whether the scraper is 200 lines or 800.

### Sell-side pricing (eBay sold-listings)

The hardest data problem in the whole system. Options:

| Approach | Cost | Reliability | Notes |
|---|---|---|---|
| eBay official Browse + Marketplace Insights API | Free tier limited; higher tiers gated | High | Sold-price data is the restricted piece. May not be accessible without a store subscription. |
| Scrape eBay `_sop=13` sold-items HTML | Free | Medium | eBay is aggressive about IP blocks. Works with conservative rate limits. |
| 130point.com | Free tier + $10/mo pro | Medium | Focuses on cards but has broader coverage. |
| Terapeak (bundled with eBay store $27/mo+) | $27/mo+ | High | Best data, requires eBay store subscription. |
| Claude estimates from item description + general knowledge | ~$0.02/est | Low precision | Wide error bars, but zero infra cost. Good as a first-pass filter. |

**Recommended stack:** Claude for first-pass value estimate, then
eBay HTML scrape for the top N candidates (respectful rate limits,
5-10 sec spacing). Upgrade to Terapeak or the paid API once volume
justifies the $27/mo.

## Architecture

Same pattern as the trading bot's morning-brief loop (fetch → score
→ email). Scanner runs on cron, Claude scores, email digest goes to
operator, operator replies with actions.

```
cron (every 2-4 hrs during high-activity windows)
   ↓
Scraper: shopgoodwill + goodwillfinds new-listing pages
   ↓
Dedup vs. state store (already-alerted items)
   ↓
Category prefilter (only categories operator has said they care about)
   ↓
Claude scoring pass: real find? estimated value? confidence?
   ↓
Value verification pass: for top-scoring items, fetch eBay
                          sold-listings
   ↓
Profit calc: subtract Goodwill buyer's premium + est. shipping in
             + est. shipping out + eBay fees
   ↓
Filter: keep only items above expected-profit threshold
   ↓
Email digest to operator with top 5-15 finds
   ↓
Operator replies "BID ON THRIFT-<id> AT $<amount>" or similar
   ↓
Email bridge parses reply, records intent, follows up post-close
   ↓
State store tracks: bid placed → won/lost → purchased →
                    received → listed → sold → profit realized
```

## Repo layout (current v0 scaffold)

```
thrift-arb/
├── .env                (gitignored; copy from .env.example)
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
├── config.json         (runtime config; template values in place)
├── docs/
│   └── scope.md        (this file)
├── thrift_arb/
│   ├── __init__.py
│   ├── config.py       (JSON config loader with dot-notation get())
│   ├── notify.py       (Gmail SMTP send)
│   ├── state.py        (JSON-file persistence with atomic writes)
│   ├── claude_client.py (Anthropic API wrapper, JSON parsing helper)
│   └── email_bridge.py (command grammar + parser; IMAP poll TBD)
├── state/              (gitignored)
└── logs/               (gitignored)
```

## Modules to build (v1)

### `thrift_arb/sources/shopgoodwill.py`
- Fetch listing-page HTML (respect robots.txt, 2-5s between requests)
- Parse item cards → dict with title, current bid, close time, item
  URL, photo URLs, category, seller
- Handle pagination
- Retry on transient failures
- **Feasibility risk:** JS-rendered content. Spike first.

### `thrift_arb/sources/goodwillfinds.py`
- Same shape as shopgoodwill but simpler (fixed-price, no auction
  timing)

### `thrift_arb/sources/ebay_pricing.py`
- Given item title + optional brand/model, return recent sold-listing
  prices
- Start: scrape eBay HTML with `_sop=13` (sold, sort by recent)
- Fallback: Claude estimate with wide confidence interval
- Cache aggressively (24hr TTL); same-query cost per day is a killer

### `thrift_arb/scorer.py`
- Batch Claude call: input list of items, output list of scored items
- Prompt asks: real find? est. market value low/mid/high? confidence
  1-5? reasoning 1-2 sentences
- Structured JSON response, validated
- Cost budget: ~100-200 items scored per run, $0.02-0.05/item, so
  $2-10/run

### `thrift_arb/profit.py`
- Given asking price + est. sold price, compute expected profit
- Deducts: Goodwill buyer's premium, inbound/outbound shipping, eBay
  final value fee, payment processing
- Returns: `{expected_profit_low, expected_profit_mid,
  expected_profit_high, breakeven_sale_price}`

### `thrift_arb/digest.py`
- Sort surviving items by expected profit
- Build HTML email with thumbnails, links, key numbers
- Rate-limited: max one digest per operator-configured cadence

### `thrift_arb/scanner.py`
- Main loop: for each source, fetch → dedupe → prefilter → score →
  verify → filter → digest
- State store wires dedup + operator-workflow tracking
- Fail-loud: any source error → email operator, don't silently drop

### `thrift_arb/state/` files
- `alerted_items.json`: hash → first-alerted timestamp (dedup)
- `bids.json`: operator's placed bids + outcomes (won/lost)
- `inventory.json`: purchased items, cost basis, list status, sale
  status
- `learnings.json`: over time, feed back "you said this was worth $X,
  it actually sold for $Y" so Claude improves

## Operator workflow (day in the life)

1. Morning: receives digest email with 8 top finds
2. Reviews the two auctions ending today, replies `BID ON THRIFT-4562
   AT $18`
3. Reviews the six fixed-price items, replies `BUY THRIFT-4589` on
   two of them
4. In v1, operator bids/buys manually via the Goodwill UI (bot
   records intent from the email reply but does not place the bid)
5. When boxes arrive, operator lists on eBay, replies
   `LISTED THRIFT-4589 AT $45`
6. When it sells, operator replies `SOLD THRIFT-4589 FOR $42`
7. State store builds up performance history over time; feedback
   loop improves Claude's estimates

**v1 does NOT auto-bid.** Operator bids manually via the
shopgoodwill UI. Auto-bidding is a v2 feature that adds a whole
class of risk (getting locked out of the Goodwill account, misfiring
bids). Keep the operator in the loop for the actual money-committing
step.

## Effort estimate

**Pre-build spike (2-3 hours):** Verify shopgoodwill is scrapable
without a headless browser. Verify eBay sold-listings HTML pattern
still works. Confirm approach before committing to full build.

**v1 build (15-25 hours):**

| Module | Hours |
|---|---|
| Spike results + architecture confirm | 1-2 |
| shopgoodwill scraper | 4-6 |
| goodwillfinds scraper | 2-3 |
| eBay pricing (scrape + cache) | 3-5 |
| Claude scorer prompt iteration | 3-5 |
| Profit calculator | 1-2 |
| Digest email builder | 2-3 |
| Email bridge IMAP poll + wiring | 2-3 |
| Cron wiring + state management | 1-2 |
| Testing + operator dry-run | 2-3 |

**v1.5 additions (post-launch, if working):** category learning
(state store tracks which categories actually made money),
notification tuning, auction-close reminder emails, LISTED/SOLD
workflow refinement.

**v2 possibilities:** auto-bidder, additional data sources (America's
Thrift, local Craigslist scrapers), image analysis via Claude Vision
for hallmark/brand detection from photos.

## Costs

**Monthly recurring:**
- Claude API for scoring: $50-150/mo (varies with scan cadence +
  volume)
- eBay pricing lookups: $0 (scrape) → $27/mo (Terapeak) if volume
  grows
- Fixed infrastructure: $0 (runs on the same machine as trading-bot
  cron, but as separate processes with separate cron entries)

**One-time:** nothing beyond build hours

**Capital deployed:**
- Recommended: $500-1,000 starting inventory float
- $2,000+ where the model starts compounding meaningfully

## Realistic expectations

Based on general resell-community reporting (not backtest data, so
grain of salt):

- **Months 1-3:** Learning phase. Break-even or small loss
  ($100-300) as you figure out which categories you actually have
  edge in and which alerts to trust.
- **Months 4-12:** $200-500/mo net if operator commits 5-10 hrs/week.
  Real money for the effort but not life-changing.
- **Steady state:** Plateaus around $500-1,500/mo without deeper
  specialization or hiring help. Supplement, not a replacement job.

Unit economics: buy at $10-40, sell at $30-100, net $10-40 per item
after fees + shipping. Volume matters. Claude's job is making sure
every $10 of operator time on an alert has a >50% chance of netting
$15+ profit.

## Risks + mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| Goodwill IP-blocks the scraper | Medium | Conservative rate limits (2-5s between requests), rotate user agents, run from personal residential IP |
| Goodwill TOS explicitly prohibits scraping | Unknown | Review TOS in the pre-build spike. If prohibited, use only Goodwill-provided RSS feeds or email alerts if available; or accept the risk for personal use |
| eBay blocks pricing scraper | Medium | Cache aggressively, throttle heavily, upgrade to Terapeak/API if volume warrants |
| Claude over-estimates value → operator overpays | High initially | Wide confidence intervals in v1, tighten as learning data accumulates |
| Category churn — what sold last year doesn't sell this year | Medium | State store tracks realized vs. estimated profit; feedback loop into scorer |
| Operator can't get to alerts fast enough (fixed-price items get sniped) | Medium | Cadence tuning; scan more often during known Goodwill drop windows |
| Cash flow tied up in slow-moving inventory | Medium | Discipline on hold time; add "list within 7 days" reminders; annual re-price |

## Open questions before v1 build

1. **Operator's target categories.** The scanner is 10x more effective
   with a tight category list. Options: vintage electronics, vintage
   video games, vinyl records, books, sports cards, kitchenware
   (Pyrex, cast iron), tools, designer clothing, jewelry,
   silverware, pottery/art, cameras. Pick 3-5 to start.
2. **Auction-heavy or fixed-price-only?** Auctions often have better
   value but require bid-timing discipline. Fixed-price (goodwillfinds)
   is simpler for a v1 pilot.
3. **Scan cadence.** Every 2 hours? Every 4? Only during business
   hours? Depends on when Goodwill drops new listings.
4. **Capital commit for the pilot phase.** $500? $1000?
5. **Time commit per week the operator is willing to put in.** 5 hrs?
   10 hrs? Determines whether the whole model even makes sense at
   the expected $/hour.
