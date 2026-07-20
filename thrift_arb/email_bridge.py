"""
thrift_arb/email_bridge.py

Inbound email command parser. v1 STUB: defines the intended command
grammar and the parse function but does not yet poll IMAP. Wire up
the IMAP poll loop in v1.5 when we're ready to accept operator
replies programmatically.

For v1 the operator can act on digest emails via manual
buy/bid in the Goodwill UI; this file exists so we don't hand-wave
the eventual two-way email flow.

Command grammar (from the scope doc):
  BID ON THRIFT-<id> AT $<amount>
  BUY THRIFT-<id>
  SOLD THRIFT-<id> FOR $<amount>
  LISTED THRIFT-<id> AT $<amount>
  SKIP THRIFT-<id>
"""
from __future__ import annotations

import re
from dataclasses import dataclass


CMD_BID = re.compile(
    r"\bBID\s+ON\s+THRIFT-(?P<id>\d+)\s+AT\s+\$?(?P<amount>[0-9]+(?:\.[0-9]+)?)",
    re.IGNORECASE,
)
CMD_BUY = re.compile(r"\bBUY\s+THRIFT-(?P<id>\d+)\b", re.IGNORECASE)
CMD_SOLD = re.compile(
    r"\bSOLD\s+THRIFT-(?P<id>\d+)\s+FOR\s+\$?(?P<amount>[0-9]+(?:\.[0-9]+)?)",
    re.IGNORECASE,
)
CMD_LISTED = re.compile(
    r"\bLISTED\s+THRIFT-(?P<id>\d+)\s+AT\s+\$?(?P<amount>[0-9]+(?:\.[0-9]+)?)",
    re.IGNORECASE,
)
CMD_SKIP = re.compile(r"\bSKIP\s+THRIFT-(?P<id>\d+)\b", re.IGNORECASE)


@dataclass
class Command:
    verb: str  # BID / BUY / SOLD / LISTED / SKIP
    item_id: str
    amount: float | None = None


def parse_command(body: str) -> Command | None:
    """Parse the FIRST recognized command out of an email body.
    Returns None if nothing matches."""
    m = CMD_BID.search(body)
    if m:
        return Command("BID", m["id"], float(m["amount"]))
    m = CMD_BUY.search(body)
    if m:
        return Command("BUY", m["id"])
    m = CMD_SOLD.search(body)
    if m:
        return Command("SOLD", m["id"], float(m["amount"]))
    m = CMD_LISTED.search(body)
    if m:
        return Command("LISTED", m["id"], float(m["amount"]))
    m = CMD_SKIP.search(body)
    if m:
        return Command("SKIP", m["id"])
    return None
