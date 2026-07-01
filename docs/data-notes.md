# Data source notes

The PRD (section 1) assumes reuse of an existing cleaned LendingClub SQLite
database (~887K records) from a prior "Banking Analytics Dashboard" project.
That project/dataset was not found in this environment, and the full Kaggle
LendingClub dataset requires Kaggle API credentials that weren't available.

**Substitute used:** [`loans_full_schema.csv`](https://www.openintro.org/data/csv/loans_full_schema.csv)
from OpenIntro — 10,000 real LendingClub loan records, 55 columns, publicly
downloadable with no login/auth required. Real data, smaller volume.

## Column mapping (source → PRD schema)

| PRD field | Source column | Notes |
|---|---|---|
| `loan_id` | *(generated)* | Source has no ID column; assigned as row order, 1-based |
| `loan_amnt` | `loan_amount` | |
| `funded_amnt` | `loan_amount` | Source has no separate funded amount; all loans in this set are fully funded, so `loan_amnt` is reused |
| `term`, `int_rate`, `installment`, `grade`, `sub_grade` | same name (renamed) | direct mapping |
| `emp_length` | `emp_length` | |
| `home_ownership` | `homeownership` | |
| `annual_inc` | `annual_income` | |
| `verification_status` | `verified_income` | |
| `loan_status`, `purpose`→`loan_purpose` | | direct mapping |
| `dti` | `debt_to_income` | |
| `delinq_2yrs` | `delinq_2y` | |
| `inq_last_6mths` | *(none)* | Source only has `inquiries_last_12m`; left `NULL` rather than approximated |
| `open_acc` | `open_credit_lines` | |
| `pub_rec` | `public_record_bankrupt` | Source field counts bankruptcies specifically, not all public records — narrower than PRD's original meaning |
| `revol_bal` | `total_credit_utilized` | Closest available proxy; not a pure revolving balance |
| `revol_util` | *(computed)* | `100 * total_credit_utilized / total_credit_limit` |
| `total_pymnt`, `total_rec_prncp`, `total_rec_int` | `paid_total`, `paid_principal`, `paid_interest` | direct mapping |
| `last_pymnt_d` | *(none)* | Not present in source; left `NULL` |

If the real ~887K-record Kaggle dataset becomes available later (e.g. by
supplying `~/.kaggle/kaggle.json` credentials), swap the ingestion source in
`src/auditlens/db/ingest.py` — the `loans` table schema and downstream tools
are written against PRD field names and don't depend on the OpenIntro source
specifically.
