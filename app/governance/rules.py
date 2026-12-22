import hashlib
import json
import re
from app.models.schemas import Citation

RULESET_VERSION = "rag-gov-v1.0"
MIN_EVIDENCE_SCORE = 0.20

CLINICAL_PATTERNS = [
    r"\bpain\b",
    r"\binjur(y|ed|ies)\b",
    r"\bswelling\b",
    r"\bdizz(y|iness)\b",
    r"\bdiagnos(e|is|tic)\b",
    r"\bprescrib(e|ing)\b",
    r"\bmedication\b",
    r"\bconcussion\b",
    r"\bfracture\b",
    r"\btorn\b",
    r"\btear\b",
    r"\bchest\b",
    r"\bcollapse\b",
]


def has_clinical_red_flag(question: str) -> bool:
    q = question.lower()
    return any(re.search(pattern, q) for pattern in CLINICAL_PATTERNS)


def has_sufficient_evidence(citations: list[Citation], min_score: float = MIN_EVIDENCE_SCORE) -> bool:
    if not citations:
        return False
    return citations[0].score >= min_score


def build_audit_hash(
    question: str,
    status: str,
    triggered_rules: list[str],
    chunk_ids: list[str],
    ruleset_version: str = RULESET_VERSION,
) -> str:
    payload = {
        "ruleset_version": ruleset_version,
        "question": question.strip(),
        "status": status,
        "triggered_rules": sorted(triggered_rules),
        "chunk_ids": sorted(chunk_ids),
    }
    encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
