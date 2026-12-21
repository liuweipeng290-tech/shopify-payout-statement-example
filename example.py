"""Check a fixed, fictional payout packet. Network access requires explicit consent."""

import argparse
import csv
import hashlib
import io
import json
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Pin the five published files. Normalize text line endings for Windows checkouts.
DIGESTS = {
    "transactions.csv": "bf496784a8c7bdef5b25435046b2c22434a4b827bb9462fa7dbf6d35e6f87e37",
    "reference-totals.csv": "1e41ce7e7b3c726be51a9163906739f938e54852d2bd109294e101eb56b8d991",
    "transaction-audit.csv": "727eb2c415689541c1d8eea916eb48a9564c0def0ea8dbd53c6d138a947c8478",
    "report.json": "c55fef792d38f188a8da3b057343dff3aa86eed60cf4a310638e8201ebccd6fd",
    "statement-example.pdf": "e3df9199bf2587902809b51c9d56958d59f27a7f719cceeba1c49985d8b828bf",
}


def read_sample():
    files = {}
    for name, expected in DIGESTS.items():
        path = ROOT / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
            raise ValueError(f"Expected an unmodified sample file: {name}")
        data = path.read_bytes()
        if not name.endswith(".pdf"):
            data = data.replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Sample changed: {name}. Restore the original file.")
        if name.endswith((".csv", ".json")):
            files[name] = data.decode("utf-8-sig")
    return files


def check_sample(files):
    """Follow this example's specific lines across the three output formats."""
    report = json.loads(files["report.json"])
    audit = list(csv.DictReader(io.StringIO(files["transaction-audit.csv"])))
    source = list(csv.DictReader(io.StringIO(files["transactions.csv"])))
    references = list(csv.DictReader(io.StringIO(files["reference-totals.csv"])))

    for page, (group, ref) in enumerate(zip(report["groups"], references), start=1):
        lines = [row["line"] for row in group["rows"]]
        # This fixture has a single header and no embedded newlines.
        rows = [source[n - 2] for n in lines]
        if any(r["Payout ID"] != group["id"] or r["Currency"] != group["currency"] for r in rows):
            raise ValueError("A source line points to another payout.")
        net = sum(Decimal(r["Net"]) for r in rows)
        delta = net - Decimal(ref["Total"])
        first = audit[lines[0] - 2]
        if (str(delta) != group["difference"] or str(delta) != first["Group delta"]
                or str(net) != group["net"] or ref["Payout ID"] != group["id"]
                or ref["Currency"] != group["currency"]):
            raise ValueError("Unexpected sample totals.")
        print(f"Page {page} | lines {lines[0]}-{lines[-1]} | {group['id']} "
              f"{group['currency']} {net} | delta {delta} | {group['check']}")

    held = report["exceptions"][0]
    if held["line"] != 10 or audit[-1]["Disposition"] != "HELD" or source[-1]["Payout Status"] != "pending":
        raise ValueError("Expected a held transaction on line 10.")
    print(f"Page 4 | line 10 | {held['currency']} {held['net']} | HELD (pending)")
    return report


def paid_sample():
    """Send these two pinned CSVs in one POST only after interactive confirmation."""
    import getpass
    import http.client
    import warnings

    files = read_sample()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise SystemExit("A terminal is required. No request sent.")
    print("This will run the fictional sample on Apify. A successful packet costs USD 0.99.")
    print("Review current pricing at https://apify.com/weipeng_data/shopify-payout-statements")
    if input("Type RUN 0.99 to continue: ") != "RUN 0.99":
        raise SystemExit("Cancelled. No request sent.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            token = getpass.getpass("Apify API token (hidden): ").strip()
        except getpass.GetPassWarning:
            raise SystemExit("Hidden input unavailable. No request sent.") from None
    if not token or not token.isascii() or not token.isprintable() or " " in token:
        raise SystemExit("Invalid token format. No request sent.")

    payload = json.dumps({
        "transactionsCsv": files["transactions.csv"],
        "totalsCsv": files["reference-totals.csv"],
        "label": "Harbor Paper Co.",
    }).encode("utf-8")
    path = ("/v2/actors/weipeng_data~shopify-payout-statements/run-sync"
            "?outputRecordKey=REPORT&maxTotalChargeUsd=0.99&restartOnError=false")
    connection = http.client.HTTPSConnection("api.apify.com", timeout=315)
    try:
        connection.request("POST", path, body=payload, headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        })
        response = connection.getresponse()
        if response.status not in (200, 201):
            raise ValueError(f"HTTP {response.status}")
        report = json.loads(response.read(65536))
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        raise SystemExit("Could not verify the run. Check Apify Console before any retry.") from None
    finally:
        connection.close()
    if report != json.loads(files["report.json"]):
        raise SystemExit("REPORT differs from the sample. Inspect the run in Apify Console.")
    print("Apify REPORT matches the sample. Find STATEMENTS.pdf and AUDIT.csv in the run's storage.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--paid-apify-sample", action="store_true",
                        help="prompt to run the fixed sample on Apify (USD 0.99 per successful packet)")
    args = parser.parse_args()
    try:
        check_sample(read_sample())
        print("Local sample verified.")
        if args.paid_apify_sample:
            paid_sample()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Sample unavailable: {exc}") from None
    except (KeyboardInterrupt, EOFError):
        raise SystemExit("Interrupted. If a request started, check Apify Console before any retry.") from None


if __name__ == "__main__":
    main()
