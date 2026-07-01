from auditlens.db.ingest import LOANS_COLUMNS, transform_row

SAMPLE_ROW = {
    "emp_length": "3",
    "homeownership": "MORTGAGE",
    "annual_income": "90000",
    "verified_income": "Verified",
    "debt_to_income": "18.01",
    "delinq_2y": "0",
    "inquiries_last_12m": "6",
    "open_credit_lines": "10",
    "total_credit_limit": "70795",
    "total_credit_utilized": "38767",
    "public_record_bankrupt": "0",
    "loan_purpose": "moving",
    "loan_amount": "28000",
    "term": "60",
    "interest_rate": "14.07",
    "installment": "652.53",
    "grade": "C",
    "sub_grade": "C3",
    "loan_status": "Current",
    "paid_total": "27015.86",
    "paid_principal": "1999.33",
    "paid_interest": "1015.19",
}


def test_transform_row_maps_all_loans_columns():
    result = transform_row(SAMPLE_ROW, loan_id=1)
    assert set(result.keys()) == set(LOANS_COLUMNS)


def test_transform_row_direct_mappings():
    result = transform_row(SAMPLE_ROW, loan_id=42)
    assert result["loan_id"] == 42
    assert result["loan_amnt"] == 28000.0
    assert result["funded_amnt"] == 28000.0
    assert result["grade"] == "C"
    assert result["dti"] == 18.01
    assert result["loan_status"] == "Current"


def test_transform_row_computes_revol_util():
    result = transform_row(SAMPLE_ROW, loan_id=1)
    assert result["revol_util"] == round(100 * 38767 / 70795, 2)


def test_transform_row_leaves_unmapped_fields_none():
    result = transform_row(SAMPLE_ROW, loan_id=1)
    assert result["inq_last_6mths"] is None
    assert result["last_pymnt_d"] is None


def test_transform_row_handles_na_values():
    row = dict(SAMPLE_ROW)
    row["total_credit_limit"] = "NA"
    result = transform_row(row, loan_id=1)
    assert result["revol_util"] is None
