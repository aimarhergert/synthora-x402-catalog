"""Offline checks. All HTTP responses are synthetic, with no wallet or sockets."""
import base64
from email.message import Message
import json
from pathlib import Path
import shlex
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))
import quote

SAVED = json.loads((ROOT / "examples" / "requests.json").read_bytes())


def fixtures(name):
    example = SAVED["examples"][name]
    option = {**SAVED["terms"], "amount": example["amount"]}
    sample = {"body": example["body"], "type": "http", "method": "POST", "bodyType": "json"}
    common = {"accepts": [option], "extensions": {"bazaar": {"info": {"input": sample}}}}
    entry = {**common, "resource": example["url"]}
    manifest = {"x402Version": 2, "resources": [entry]}
    challenge = {**common, "x402Version": 2, "resource": {"url": example["url"]}}
    return (Message(), json.dumps(manifest).encode()), challenge


def response(challenge):
    raw = json.dumps(challenge).encode()
    headers = Message()
    headers["PAYMENT-REQUIRED"] = base64.b64encode(raw).decode("ascii")
    return headers, raw


class QuoteTests(unittest.TestCase):
    def test_examples_and_price_units(self):
        for name, price in zip(quote.PRODUCTS, ("0.03", "0.01", "0.0095"), strict=True):
            manifest, challenge = fixtures(name)
            with self.subTest(name=name), patch.object(quote, "request", side_effect=[manifest, response(challenge)]) as send:
                result = quote.quote(name)
                self.assertTrue(result["terms_match"])
                self.assertFalse(result["payment_sent"])
                self.assertEqual(result["usdc"], price)
                first, second = send.call_args_list
                self.assertEqual(first.args, (quote.MANIFEST,))
                self.assertEqual(second.args[0], quote.API + "/v1/" + name)
                self.assertEqual(json.loads(second.args[1]), SAVED["examples"][name]["body"])

    def test_readme_command_matches_the_weather_contract(self):
        example = SAVED["examples"]["historical-weather"]
        command = (ROOT / "README.md").read_text().split("```bash\n", 1)[1].split("\n```", 1)[0]
        words = shlex.split(command.replace("\\\n", " "))
        self.assertEqual(words[:-1], ["curl", "-i", "-X", "POST", example["url"],
                                     "-H", "Content-Type: application/json", "--data"])
        self.assertEqual(json.loads(words[-1]), example["body"])

    def test_drift_rejected(self):
        for key in (*SAVED["terms"], "amount", "resource", "maxAmountRequired"):
            manifest, challenge = fixtures("pago-seguro")
            challenge["accepts"][0][key] = "changed"
            with self.subTest(field=key), patch.object(quote, "request", side_effect=[manifest, response(challenge)]):
                with self.assertRaises(ValueError):
                    quote.quote("pago-seguro")

    def test_unpublished_or_duplicate_offer_blocks_post(self):
        for count in (0, 2):
            (_, raw), _ = fixtures("defi-yields")
            doc = json.loads(raw)
            doc["resources"] *= count
            with patch.object(quote, "request", return_value=(Message(), json.dumps(doc).encode())) as send:
                with self.assertRaises(ValueError):
                    quote.quote("defi-yields")
                send.assert_called_once_with(quote.MANIFEST)

    def test_missing_header_or_conflicting_body(self):
        manifest, challenge = fixtures("historical-weather")
        headers, raw = response(challenge)
        for bad in [(Message(), raw), (headers, b'{"amount":"1"}')]:
            with patch.object(quote, "request", side_effect=[manifest, bad]):
                with self.assertRaises(ValueError):
                    quote.quote("historical-weather")

    def test_changed_example_and_duplicate_headers(self):
        manifest, challenge = fixtures("defi-yields")
        challenge["extensions"]["bazaar"]["info"]["input"]["method"] = "GET"
        with patch.object(quote, "request", side_effect=[manifest, response(challenge)]):
            with self.assertRaisesRegex(ValueError, "example has changed"):
                quote.quote("defi-yields")
        headers, raw = response(challenge)
        headers["PAYMENT-REQUIRED"] = headers["PAYMENT-REQUIRED"]
        with patch.object(quote, "request", side_effect=[manifest, (headers, raw)]):
            with self.assertRaisesRegex(ValueError, "duplicate"):
                quote.quote("defi-yields")

    def test_only_an_unsigned_post_can_leave_the_checker(self):
        with patch("urllib.request.OpenerDirector.open", side_effect=TimeoutError) as op:
            with self.assertRaises(TimeoutError):
                quote.request(SAVED["examples"]["defi-yields"]["url"], b"{}")
            op.assert_called_once()
            sent = op.call_args.args[0]
            self.assertEqual(sent.get_method(), "POST")
            self.assertEqual(sent.headers, {"Accept": "application/json", "Content-type": "application/json"})
            self.assertIsNone(quote.NoRedirect().redirect_request(sent, 302, "", {}, "https://example.org"))


if __name__ == "__main__":
    unittest.main()
