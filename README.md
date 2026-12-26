# SYNTHORA x402 Catalog

Request historical weather, compare DeFi pool data or review a supplier's bank details. Each API takes a JSON POST and quotes an exact price in USDC on Base. **You can request a quote without a wallet.**

[Live manifest](https://api.hergertsynthora.com/.well-known/x402.json) · [OpenAPI](https://api.hergertsynthora.com/openapi.json) · [Agent card](https://api.hergertsynthora.com/.well-known/agent-card.json) · [JSON examples](examples/requests.json)

## Try a quote

What would it cost to get weather data for Casablanca on August 1, 2026?

```bash
curl -i -X POST https://api.hergertsynthora.com/v1/historical-weather \
  -H 'Content-Type: application/json' \
  --data '{"place":"Casablanca","date":"2026-08-01"}'
```

Expect **HTTP 402 Payment Required**. The `PAYMENT-REQUIRED` header contains the offer. This request sends no payment and returns no weather observations. The quote observed on December 25, 2026 was `30000` atomic units, or 0.03 USDC.

## Choose the data you need

| Question | POST path | USDC per call¹ | What to check in the result |
| --- | --- | ---: | --- |
| What were conditions on a particular day? | [`/v1/historical-weather`](catalog.md#historical-weather) | 0.03 | Coordinates, date and coverage of modeled temperature, precipitation and wind |
| Which pools match my asset or chain? | [`/v1/defi-yields`](catalog.md#defi-yields) | 0.01 | Capture times, APY, TVL and missing matches |
| Did a supplier change bank details? | [`/v1/pago-seguro`](catalog.md#pago-seguro) | 0.0095 | IBAN format, change signals and incomplete checks |

¹ Published offers observed on December 25, 2026. Check the current terms before approving a purchase.

From the repository root, use Python 3.10+ to compare one sample with the live manifest and its HTTP quote. Each command prints JSON and stops before signing. The supplier example uses the public demo data.

```bash
python3 -I examples/quote.py historical-weather
python3 -I examples/quote.py defi-yields
python3 -I examples/quote.py pago-seguro
```

Look for `"terms_match": true` and `"payment_sent": false`. A mismatch stops the check. A warning flags possible SDK incompatibility even when prices agree. Run `python3 -I tests/test_quote.py` to test the checker offline.

## Get the data

**From an MCP client**, use the [local Synthora adapter](https://github.com/aimarhergert/synthora-mcp/blob/d6c2f45c9840e1483a5a071ec612d24fb0368b17/docs/X402_BRIDGE.md). It starts in quote-only mode. Search for `historical weather`, `defi yields` or `pago seguro`. The client can forward an approved payment only when the buyer enables signed requests and uses an x402-capable wallet.

Use an [x402 HTTP client](https://github.com/x402-foundation/x402/tree/main/typescript/packages/core) to approve the exact offer, repeat the same POST with the authorization and reconcile the delivery with its receipt. [Follow the purchase checks](catalog.md#purchase-checks) before enabling automatic payments.

The [payment host](https://pay.hergertsynthora.com) lists discovery links. Send requests to the product URLs in the live manifest. The [August 2026 snapshot](openapi/well-known.x402.example.json) is historical and contains obsolete payment details. Never use it to select a recipient.
