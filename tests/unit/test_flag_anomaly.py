from auditlens.tools.flag_anomaly import flag_anomaly


def test_flag_anomaly_records_into_collector():
    collector = []
    result = flag_anomaly(1, "high_dti", "dti=45", "HIGH", collector)
    assert result == {"flag_id": 1, "status": "recorded"}
    assert len(collector) == 1
    assert collector[0]["flag_type"] == "high_dti"
    assert collector[0]["severity"] == "HIGH"


def test_flag_anomaly_assigns_incrementing_ids():
    collector = []
    flag_anomaly(1, "a", "e1", "LOW", collector)
    second = flag_anomaly(1, "b", "e2", "MEDIUM", collector)
    assert second["flag_id"] == 2
    assert len(collector) == 2


def test_flag_anomaly_rejects_invalid_severity():
    collector = []
    result = flag_anomaly(1, "x", "e", "SEVERE", collector)
    assert result["error"] == "invalid_severity"
    assert collector == []
