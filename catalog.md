# SYNTHORA buyer guide

The [live manifest](https://api.hergertsynthora.com/.well-known/x402.json) lists each URL under `resources[].resource` and the seller's payment options under `accepts`. Directory listings can lag behind changes. Use [the three request examples](examples/requests.json) to request a quote. Send only the chosen example's `body` to its `url` with `Content-Type: application/json`. Each `amount` is in millionths of a USDC.

## Historical weather

Use `{"place":"Casablanca","date":"2026-08-01"}` to look up a day in the Open-Meteo archive. The service uses the first geocoder match. Compare the returned coordinates and calendar day with your intended location. Recent dates can have gaps. Daily highs, lows, precipitation and peak wind are modeled values where available.

## DeFi yields

Start with `{}` for up to 15 selected pools. To narrow the snapshot, try `{"red":"Base","activo":"USDC"}`. The `red` field selects the chain, `activo` matches a symbol token and `protocolo` selects a project. A filter can return zero matches. For stored history, supply `pool_id` and optionally `historial_dias` from 1 to 90. Check coverage and capture times. Reported APY and TVL describe the sample and cannot predict returns.

## Pago seguro

Use the [fictional supplier example](examples/requests.json) to compare a new IBAN (`iban_nuevo`) with the previous one (`iban_anterior`). Put the supplier name in `proveedor.nombre`. This service screens a change and returns risk signals. Account ownership remains unverified. Confirm any change through a trusted channel before transferring money.

Leave `acepta_parcial` at its default of `false`. Setting it to `true` permits charging even if sanctions coverage is partial or unavailable. A possible match can still be chargeable. Review coverage and timestamps. Even an unsigned quote sends the request body to the service. Keep real account numbers and private email headers out of demos.

## Purchase checks

1. Compare a fresh HTTP 402 with the current manifest. Decode `PAYMENT-REQUIRED` using [`x402HTTPClient.getPaymentRequiredResponse`](https://github.com/x402-foundation/x402/tree/main/typescript/packages/core). Check the resource URL, `exact` scheme, Base network `eip155:8453`, USDC contract, amount, recipient and authorization timeout. Stop on any discrepancy. The [saved terms](examples/requests.json) are a dated comparison point.
2. Use your approved buyer with [`@x402/core` and `@x402/evm`](https://github.com/x402-foundation/x402/tree/main/typescript/packages/mechanisms/evm). Enforce the recipient and spending limit before signing. Some clients pay automatically. Once you authorize the exact offer, the client sends the same URL, method and body with `PAYMENT-SIGNATURE`. Keep signing keys in the buyer.
3. Check the HTTP result, application status and data coverage. Decode `PAYMENT-RESPONSE` with `getPaymentSettleResponse` and reconcile the reported transaction with your payment records. If the response is missing or interrupted, check settlement before another attempt. [HTTP transport specification](https://github.com/x402-foundation/x402/blob/main/specs/transports-v2/http.md)

**Compatibility.** The HTTP client in `@x402/core` 2.35.0 decoded all three offers captured on December 25, 2026. Its strict schema rejected extra `resource.tags` on the weather and supplier examples. The [Bazaar specification](https://github.com/x402-foundation/x402/blob/main/specs/extensions/bazaar.md) allows up to five tags. If your client rejects an offer, stop and request a corrected quote. The sample checker only compares terms and input examples. It cannot prove settlement or delivery.

Use the [OpenAPI schemas](https://api.hergertsynthora.com/openapi.json) when changing inputs. The [older manifest example](openapi/well-known.x402.example.json) is archived for compatibility and must stay out of payment decisions.
