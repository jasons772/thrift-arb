# thrift-arb

Online thrift-store to eBay resell scanner. Cron scans shopgoodwill
and goodwillfinds every N hours, Claude scores each listing for
collectible signal and estimated market value, digest email of the
top finds is sent to the operator, operator replies with bid/buy
commands via email.

**100% segregated from the trading-bot project.** No shared imports,
no shared state, no shared repo. The reusable infrastructure
modules (SMTP send, JSON state, config loader, Claude client) live
as fresh minimal copies under `thrift_arb/`, informed by trading-bot
patterns but not imported from it.

## Status

Skeleton scaffolded 2026-07-20. Scanner modules not yet built.
See `docs/scope.md` for the full design.

## Layout

```
thrift-arb/
├── .env                (gitignored; copy from .env.example)
├── .gitignore
├── README.md           (this file)
├── requirements.txt
├── docs/
│   └── scope.md        (full design doc)
├── thrift_arb/
│   ├── __init__.py
│   ├── config.py       (config loader)
│   ├── notify.py       (Gmail SMTP send)
│   ├── state.py        (JSON-file persistence)
│   ├── claude_client.py (Anthropic API wrapper)
│   └── email_bridge.py (IMAP poll + command parse; stub for v1)
├── config.json         (runtime config; empty template)
├── state/              (gitignored; runtime JSON files)
└── logs/               (gitignored)
```

## Setup

```
cd ~/thrift-arb
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env with real credentials
```

## Related

Split off from https://github.com/jasons772/trading-bot on 2026-07-20
after the trading bot's PEAD strategy sample looked thin (see the
trading bot's `docs/strategy_pivot_research_2026-07-20.md` and
`docs/guidance_enrichment_2026-07-20.md` for the reasoning that led
to this pivot).
