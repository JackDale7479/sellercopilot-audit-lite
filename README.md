# SellerCopilot Audit Lite (free)

One local MCP tool for independent and cross-border sellers: `audit_listing`
scores an eBay / Etsy / Amazon / Shopify listing 0–100 and returns concrete
fixes — title length and keyword stuffing, missing buyer keywords, fit /
specs / shipping gaps, unverifiable claims.

- Runs on your computer. No network calls, no API key, no account.
- Python 3.10+, standard library only.

## Try it

```bash
python3 sellercopilot_audit_lite.py --demo
```

## Use with an MCP client

Point your client (Claude Code, Cursor, etc.) at:

```json
{
  "mcpServers": {
    "sellercopilot-audit-lite": {
      "command": "python3",
      "args": ["/absolute/path/to/sellercopilot_audit_lite.py"]
    }
  }
}
```

Then ask: "Audit this listing: title …, description …, target keywords …"

## Full kit

The paid SellerCopilot MCP Kit adds `rewrite_listing`, `landed_price`
(CNY cost + shipping + fees → break-even and suggested price) and
`ai_search_pack` (FAQ / schema / llms.txt, no ranking guarantees).
One-time purchase, no subscription:
https://sellercopilot.gumroad.com/l/sellercopilot-mcp-kit
