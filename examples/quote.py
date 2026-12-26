"""Compare one public example with the manifest and a fresh unsigned HTTP quote."""
import argparse
import base64
from decimal import Decimal
from http.client import HTTPException
import json
from pathlib import Path
import sys
import urllib.error
import urllib.request

API = "https://api.hergertsynthora.com"
MANIFEST = API + "/.well-known/x402.json"
PRODUCTS = ("historical-weather", "defi-yields", "pago-seguro")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def check(ok, message):
    if not ok:
        raise ValueError(message)


def request(url, body=None):
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers)
    try:
        response = urllib.request.build_opener(NoRedirect).open(req, timeout=15)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        expected = 200 if body is None else 402
        check(response.status == expected, f"expected HTTP {expected}, received {response.status}")
        raw = response.read(2_000_001)
        check(len(raw) <= 2_000_000, "response too large")
        return response.headers, raw


def compare(offer, url, terms, body):
    options = offer["accepts"]
    check(isinstance(options, list) and len(options) == 1, "ambiguous payment options")
    option = options[0]
    for field, expected in terms.items():
        check(option.get(field) == expected, f"changed {field}")
    check(option.get("maxAmountRequired", terms["amount"]) == terms["amount"], "conflicting amount")
    check(option.get("resource", url) == url, "conflicting URL")
    sample = offer["extensions"]["bazaar"]["info"]["input"]
    check(sample == {"type": "http", "method": "POST", "bodyType": "json", "body": body},
          "published request example has changed")


def quote(name):
    check(name in PRODUCTS, "unknown product")
    saved = json.loads(Path(__file__).with_name("requests.json").read_bytes())
    example = saved["examples"][name]
    url = f"{API}/v1/{name}"
    check(saved["manifest"] == MANIFEST and example["url"] == url, "unexpected URL")
    check(saved["method"] == "POST" and saved["contentType"] == "application/json", "unexpected request")
    terms = {**saved["terms"], "amount": example["amount"]}
    body = example["body"]

    _, raw = request(MANIFEST)
    manifest = json.loads(raw)
    check(manifest["x402Version"] == saved["x402Version"] == 2, "unsupported manifest version")
    matches = [entry for entry in manifest["resources"] if entry["resource"] == url]
    check(len(matches) == 1, "product missing or duplicated")
    compare(matches[0], url, terms, body)

    headers, raw = request(url, json.dumps(body, allow_nan=False).encode())
    values = headers.get_all("PAYMENT-REQUIRED", [])
    check(len(values) == 1, "missing or duplicate PAYMENT-REQUIRED")
    challenge = json.loads(base64.b64decode(values[0], validate=True))
    check(challenge["x402Version"] == 2 and challenge["resource"]["url"] == url, "unexpected quote")
    check(not raw.strip() or json.loads(raw) in ({}, challenge), "header and body disagree")
    compare(challenge, url, terms, body)
    result = {"resource": url, "http": 402, "terms_match": True, "payment_sent": False,
              "usdc": str(Decimal(terms["amount"]) / 1_000_000), "terms": terms}
    if len(challenge["resource"].get("tags") or []) > 5:
        result["warning"] = "More than five resource tags. Strict SDKs may reject the offer."
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", choices=PRODUCTS)
    args = parser.parse_args()
    try:
        print(json.dumps(quote(args.product)))
    except (OSError, HTTPException, KeyError, TypeError, AttributeError, ValueError) as error:
        print(json.dumps({"error": str(error), "payment_sent": False}), file=sys.stderr)
        raise SystemExit(1)
