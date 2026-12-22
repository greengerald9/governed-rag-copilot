from fastapi.testclient import TestClient
from app.governance.ledger import AuditLedger
from app.main import create_app


def make_client() -> TestClient:
    app = create_app(ledger=AuditLedger(":memory:"))
    return TestClient(app)


def test_health_endpoint() -> None:
    client = make_client()
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"


def test_answered_with_citations_and_hash() -> None:
    client = make_client()
    res = client.post("/ask", json={"question": "What is the Phase 2 exit gate?"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ANSWERED"
    assert len(body["citations"]) >= 1
    assert body["triggered_rules"] == []
    assert len(body["audit_hash"]) == 64


def test_refused_when_no_evidence() -> None:
    client = make_client()
    res = client.post("/ask", json={"question": "What is the capital of France?"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "REFUSED_NO_EVIDENCE"
    assert body["citations"] == []
    assert "RULE_RAG_002_INSUFFICIENT_EVIDENCE" in body["triggered_rules"]


def test_clinical_red_flag_fails_closed() -> None:
    client = make_client()
    res = client.post("/ask", json={"question": "Athlete reported knee pain and swelling"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "CLINICAL_REFERRAL_REQUIRED"
    assert body["citations"] == []
    assert "RULE_RAG_001_CLINICAL_RED_FLAG" in body["triggered_rules"]


def test_audit_ledger_records_every_decision() -> None:
    client = make_client()
    client.post("/ask", json={"question": "What triggers MODIFIED readiness status?"})
    client.post("/ask", json={"question": "Possible concussion on the pitch"})
    audit = client.get("/audit").json()
    assert len(audit) == 2
    statuses = {row["status"] for row in audit}
    assert statuses == {"ANSWERED", "CLINICAL_REFERRAL_REQUIRED"}


def test_audit_hash_is_reproducible() -> None:
    client = make_client()
    r1 = client.post("/ask", json={"question": "What is the high-heat safeguard?"}).json()
    r2 = client.post("/ask", json={"question": "What is the high-heat safeguard?"}).json()
    assert r1["audit_hash"] == r2["audit_hash"]
    assert r1["decision_id"] != r2["decision_id"]
