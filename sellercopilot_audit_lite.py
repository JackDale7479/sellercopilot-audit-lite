#!/usr/bin/env python3
"""
SellerCopilot Audit Lite — free single-tool MCP server.
Local, dependency-free listing audit for eBay/Etsy/Amazon/Shopify sellers.
Full kit (rewrite + landed price + AI-search pack): https://sellercopilot.gumroad.com/l/sellercopilot-mcp-kit
Python 3.10+, standard library only, no network, no API key.
Run `python3 sellercopilot_audit_lite.py --demo`.
"""
from __future__ import annotations
import json, re, sys
from typing import Any
VERSION="0.1.0-lite"
SERVER_NAME="sellercopilot-audit-lite"

def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()

def _words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9+._/-]*", _clean(text).lower())

def _dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = _clean(item).lower()
        if key and key not in seen:
            seen.add(key)
            out.append(_clean(item))
    return out

def _truncate_words(text: str, limit: int) -> str:
    text = _clean(text)
    if len(text) <= limit:
        return text
    cut = text[: limit + 1].rsplit(" ", 1)[0].rstrip(" ,-|")
    return cut or text[:limit]

def audit_listing(args: dict[str, Any]) -> dict[str, Any]:
    """Score a marketplace listing and return concrete fixes."""
    title = _clean(args.get("title", ""))
    description = _clean(args.get("description", ""))
    keywords = [_clean(k) for k in args.get("target_keywords", []) if _clean(k)]
    features = [_clean(f) for f in args.get("features", []) if _clean(f)]
    price = args.get("price")
    marketplace = _clean(args.get("marketplace", "generic")).lower() or "generic"
    title_limit = {"ebay": 140, "etsy": 140, "amazon": 200, "shopify": 70}.get(marketplace, 140)

    issues: list[dict[str, str]] = []
    strengths: list[str] = []
    score = 100

    def deduct(points: int, issue: str, fix: str) -> None:
        nonlocal score
        score -= points
        issues.append({"issue": issue, "fix": fix, "points": f"-{points}"})

    if not title:
        deduct(30, "Title is empty.", "Lead with product type + key spec + who it fits.")
    else:
        if len(title) > title_limit:
            deduct(12, f"Title is {len(title)} characters; {marketplace} limit used here is {title_limit}.",
                   "Cut filler words first; keep product type, main spec and compatibility.")
        elif len(title) < 45:
            deduct(10, "Title is short and probably missing searchable specs.",
                   "Add size/count, material, compatibility and the buyer's use case.")
        else:
            strengths.append("Title length is in a useful range.")
        if title.isupper() and len(title) > 20:
            deduct(6, "Title is all caps, which reads as spam and hurts trust.",
                   "Use title case; keep only acronyms such as ISO, PBT or USB-C in caps.")
        repeated = [w for w in set(_words(title)) if _words(title).count(w) >= 3 and len(w) > 2]
        if repeated:
            deduct(8, f"Keyword stuffing detected: {', '.join(sorted(repeated)[:5])}.",
                   "Say each keyword once in the title; move variants into tags/description.")

    if keywords:
        haystack = f"{title} {description}".lower()
        missing = [k for k in keywords if k.lower() not in haystack]
        if missing:
            deduct(min(20, 5 * len(missing)),
                   f"Target keywords missing: {', '.join(missing)}.",
                   "Work the missing terms into the title or first two description lines naturally.")
        else:
            strengths.append("All target keywords appear in the listing.")
    else:
        deduct(5, "No target keywords supplied, so search coverage cannot be checked.",
               "List 3-8 phrases a buyer would actually type.")

    if len(description) < 300:
        deduct(15, "Description is under 300 characters; buyers cannot verify fit.",
               "Add: what is in the box, exact specs, compatibility, shipping/returns.")
    else:
        strengths.append("Description has enough length to verify fit.")
    desc_lower = description.lower()
    for label, needles in [
        ("compatibility / fit", ["compatib", "fits", "fit for", "compatible"]),
        ("what is included", ["includes", "in the box", "package", "you get"]),
        ("shipping or returns", ["shipping", "delivery", "returns", "refund"]),
        ("exact specs", ["mm", "cm", "kg", "g ", "size", "dimensions", "material"]),
    ]:
        if not any(n in desc_lower for n in needles):
            deduct(5, f"Description does not mention {label}.",
                   f"Add one explicit line covering {label}; unanswered fit questions kill conversion.")

    if len(features) < 3:
        deduct(8, "Fewer than 3 concrete features supplied.",
               "List at least 3 verifiable features (spec + benefit), not adjectives.")
    vague = [w for w in ("best", "amazing", "premium quality", "high quality", "perfect")
             if w in f"{title} {description}".lower()]
    if vague:
        deduct(min(9, 3 * len(vague)),
               f"Unverifiable claims: {', '.join(vague)}.",
               "Replace each claim with a number, material, test or warranty fact.")
    if price is None:
        deduct(4, "No price supplied; value framing cannot be checked.",
               "State the delivered price and what it includes (tax/shipping).")

    score = max(0, min(100, score))
    grade = "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 55 else "D"
    return {
        "score": score, "grade": grade, "marketplace": marketplace,
        "title_length": len(title), "title_limit_used": title_limit,
        "strengths": strengths, "issues": issues,
        "next_action": issues[0]["fix"] if issues else "Listing is structurally sound; test price and first image next.",
    }

TOOLS: dict[str, dict[str, Any]] = {
    "audit_listing": {
        "description": "Score an eBay/Etsy/Amazon/Shopify listing 0-100 and return concrete fixes (title, keywords, fit, specs, shipping).",
        "inputSchema": {"type": "object", "properties": {
            "title": {"type": "string"}, "description": {"type": "string"},
            "target_keywords": {"type": "array", "items": {"type": "string"}},
            "features": {"type": "array", "items": {"type": "string"}},
            "price": {"type": "number"},
            "marketplace": {"type": "string", "enum": ["ebay", "etsy", "amazon", "shopify", "generic"]},
        }, "required": ["title"]},
        "fn": audit_listing,
    },
}

# ---------------------------------------------------------------- MCP stdio

def _send(obj: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()

def handle(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = msg.get("method", "")
    mid = msg.get("id")
    params = msg.get("params") or {}
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": params.get("protocolVersion", "2025-03-26"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": VERSION},
        }}
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": [
            {"name": n, "description": t["description"], "inputSchema": t["inputSchema"]}
            for n, t in TOOLS.items()]}}
    if method == "tools/call":
        name = params.get("name", "")
        arguments = params.get("arguments") or {}
        tool = TOOLS.get(name)
        if tool is None:
            return {"jsonrpc": "2.0", "id": mid,
                    "error": {"code": -32602, "message": f"Unknown tool: {name}"}}
        try:
            result = tool["fn"](arguments)
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text",
                             "text": json.dumps(result, ensure_ascii=False, indent=2)}],
                "structuredContent": result, "isError": False}}
        except Exception as exc:  # surface as tool error, never crash the server
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True}}
    if mid is None:
        return None
    return {"jsonrpc": "2.0", "id": mid,
            "error": {"code": -32601, "message": f"Method not found: {method}"}}

def demo() -> None:
    print(f"SellerCopilot Audit Lite v{VERSION} — demo (no network, no API key)\n")
    print(json.dumps(audit_listing({
        "title": "ISO-UK PBT Keycap Set 130 Keys Big Enter \u00a3 Key for UK Mechanical Keyboards",
        "description": "True ISO-UK layout. Includes 130 keycaps. Compatible with MX-style switches. Material: PBT, size fits 60%-100% boards. Shipping from Shenzhen, returns within 30 days.",
        "target_keywords": ["ISO-UK keycaps", "PBT keycap set", "big enter"],
        "features": ["130 keys", "PBT material", "\u00a3 key included"], "price": 89, "marketplace": "ebay",
    }), indent=2, ensure_ascii=False))

def main() -> int:
    if "--demo" in sys.argv:
        demo(); return 0
    if "--version" in sys.argv:
        print(VERSION); return 0
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(msg)
        if response is not None:
            _send(response)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
