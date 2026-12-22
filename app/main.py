import uuid
from dotenv import load_dotenv
from fastapi import FastAPI
from app.generation.generator import get_generator
from app.governance.ledger import AuditLedger
from app.governance.rules import (
    RULESET_VERSION,
    build_audit_hash,
    has_clinical_red_flag,
    has_sufficient_evidence,
)
from app.models.schemas import AskRequest, AskResponse
from app.retrieval.retriever import get_retriever

load_dotenv()


def create_app(
    retriever=None,
    generator=None,
    ledger: AuditLedger | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Governed Enterprise RAG Copilot",
        version="1.0.0",
        description="Non-clinical performance protocol RAG API with citations, evidence refusal, clinical red-flag routing, and SHA-256 SQL audit logging.",
    )
    active_retriever = retriever or get_retriever()
    active_generator = generator or get_generator()
    active_ledger = ledger or AuditLedger()

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "ruleset_version": RULESET_VERSION,
            "retriever": type(active_retriever).__name__,
            "generator": type(active_generator).__name__,
        }

    @app.post("/ask", response_model=AskResponse)
    def ask(payload: AskRequest) -> AskResponse:
        decision_id = str(uuid.uuid4())
        question = payload.question.strip()

        if has_clinical_red_flag(question):
            rules = ["RULE_RAG_001_CLINICAL_RED_FLAG"]
            status = "CLINICAL_REFERRAL_REQUIRED"
            response = AskResponse(
                decision_id=decision_id,
                status=status,
                answer=(
                    "This question involves pain, injury, or a clinical red flag. "
                    "This copilot provides non-clinical performance support only. "
                    "Stop activity and refer the athlete to a qualified clinician."
                ),
                citations=[],
                triggered_rules=rules,
                ruleset_version=RULESET_VERSION,
                audit_hash=build_audit_hash(question, status, rules, []),
            )
            active_ledger.record(question, response)
            return response

        citations = active_retriever.search(question, top_k=3)

        if not has_sufficient_evidence(citations):
            rules = ["RULE_RAG_002_INSUFFICIENT_EVIDENCE"]
            status = "REFUSED_NO_EVIDENCE"
            response = AskResponse(
                decision_id=decision_id,
                status=status,
                answer=(
                    "I cannot answer that from the approved performance protocols. "
                    "No supporting protocol section met the minimum evidence threshold."
                ),
                citations=[],
                triggered_rules=rules,
                ruleset_version=RULESET_VERSION,
                audit_hash=build_audit_hash(question, status, rules, []),
            )
            active_ledger.record(question, response)
            return response

        answer = active_generator.generate(question, citations)
        chunk_ids = [c.chunk_id for c in citations]
        status = "ANSWERED"
        response = AskResponse(
            decision_id=decision_id,
            status=status,
            answer=answer,
            citations=citations,
            triggered_rules=[],
            ruleset_version=RULESET_VERSION,
            audit_hash=build_audit_hash(question, status, [], chunk_ids),
        )
        active_ledger.record(question, response)
        return response

    @app.get("/audit")
    def audit(limit: int = 20) -> list[dict]:
        return active_ledger.list_recent(limit=limit)

    return app


app = create_app()
