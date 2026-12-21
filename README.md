# Shopify Payments payout statements by payout ID

Two USD payouts settled on November 4 in this fictional export. Only one matched its reference. Grouping by date would hide which payout was short.

[Open the four-page PDF](statement-example.pdf) · [Trace each row in the audit CSV](transaction-audit.csv) · [View the JSON report](report.json)

All five sample files are public. You can inspect them without an account or a paid run.

## Trace the USD 15.00 difference

Count the header in [transactions.csv](transactions.csv) as line 1. Compare each payout with [reference-totals.csv](reference-totals.csv). The signed difference is the included net minus the reference.

| PDF page | CSV lines | Payout ID | Currency | Included net | Reference | Difference | Result |
| ---: | ---: | --- | --- | ---: | ---: | ---: | --- |
| 1 | 2–5 | `000481` | USD | 177.00 | 177.00 | 0.00 | MATCH |
| 2 | 6–7 | `000482` | USD | 227.50 | 242.50 | −15.00 | DIFFERENCE |
| 3 | 8–9 | `000483` | EUR | 115.74 | 115.74 | 0.00 | MATCH |
| 4 | 10 | Missing | EUR | — | — | — | HELD |

On page 2, line 6 contributes USD 242.50 after fees. Line 7 reserves USD 15.00, leaving USD 227.50. Page 4 flags the pending EUR 28.80 on line 10 and excludes it from all totals. A match checks the supplied reference and cannot confirm a bank deposit.

For integrations, keep IDs as strings and use settlement **Currency**, even when **Presentment Currency** differs on line 3. Join by payout ID, currency and business entity when present. The audit protects leading zeros with an apostrophe. Its `Group delta` appears once per payout. In JSON, `groups[].rows[].line` and `exceptions[].line` refer to the source CSV.

## Verify locally

Download and extract this repository. From its folder, run the following with Python 3.9+ and the standard library.

```sh
python3 -I example.py
```

The [example](example.py) checks the five fixed files by checksum, compares the CSV amounts with the audit and JSON, and prints the four results above. It reads local files only. The PDF checksum verifies the published copy without parsing or generating a PDF.

## Optional paid run on Apify

[Payout Folio on Apify](https://apify.com/weipeng_data/shopify-payout-statements) costs **USD 0.99 per successful report packet**, including this sample. Check the current price before running. One packet supports up to 3,000 transaction rows and 150 payout groups.

```sh
python3 -I example.py --paid-apify-sample
```

The script requires interactive confirmation and a hidden [Apify API token](https://docs.apify.com/api/v2) prompt. It sends only the two verified synthetic CSVs and a fictional label in [one synchronous POST](https://docs.apify.com/api/v2/actor-run-sync-post), requests a USD 0.99 run cap and compares the returned `REPORT` with the saved JSON. Find `STATEMENTS.pdf` and `AUDIT.csv` in the run’s default key-value store. If the connection fails, check Apify Console before retrying. Another run can incur another charge.

Keep tokens and real exports out of this repository and public issues. Apify stores run inputs and outputs. Protect access to those records and remove them when no longer needed.

This independent tool and example were developed with AI assistance. Shopify has no affiliation with this project and does not endorse it.
