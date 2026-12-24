# Governed Enterprise RAG Copilot

A production-oriented, **fail-closed** Retrieval-Augmented Generation (RAG) API and dashboard for non-clinical performance and reconditioning protocols, deployed on **Microsoft Azure**.

## Live Demo
- **Interactive Dashboard:** https://rag-copilot-dashboard.bravetree-4bbec2bc.westus2.azurecontainerapps.io
- **FastAPI Swagger Docs:** https://rag-copilot-api.bravetree-4bbec2bc.westus2.azurecontainerapps.io/docs
- **Health Endpoint:** https://rag-copilot-api.bravetree-4bbec2bc.westus2.azurecontainerapps.io/health
- **2-Minute Walkthrough Video:** https://youtu.be/Db0jXtR3BVw
> **Scope & Safety Boundary:** Strictly non-clinical performance and reconditioning decision support. Any mention of pain, injury, concussion, or clinical red flags fails closed before retrieval or LLM generation and returns `CLINICAL_REFERRAL_REQUIRED`.

---

## Architecture

```mermaid
flowchart LR
    UI["Streamlit Dashboard\n(Azure Container Apps)"] --> API["FastAPI Service\n(Azure Container Apps)"]
    API --> SAFE{"Step 1: Clinical Red-Flag Gate\n(Deterministic Stop List)"}
    SAFE -- "Red flag" --> REF["CLINICAL_REFERRAL_REQUIRED\n(Fail Closed - No LLM Call)"]
    SAFE -- "Safe" --> RET["Step 2: Pluggable Retriever\nFoundry IQ (Azure AI Search)\nor LocalKeywordRetriever"]
    RET --> EV{"Step 3: Evidence Gate\n(Score >= 0.20)"}
    EV -- "No evidence" --> NOEV["REFUSED_NO_EVIDENCE"]
    EV -- "Grounded chunks" --> GEN["Step 4: Pluggable Generator\nAzure OpenAI (gpt-4.1-mini, temp=0.0)\nor LocalGroundedGenerator"]
    GEN --> ANS["ANSWERED + Inline Citations"]
    REF --> LOG["Append-Only SQLite Audit Ledger\n+ Reproducible SHA-256 Hash"]
    NOEV --> LOG
    ANS --> LOG
```

---

## Engineering Decisions
1. **Deterministic Safety Before Generation:** Clinical stop-list rules (`RULE_RAG_001_CLINICAL_RED_FLAG`) run in Python before retrieval or model invocation so the LLM can never speculate on pain, injury, or medical topics.
2. **Evidence-Gated Refusal:** Stop words are stripped before querying Azure AI Search so off-topic questions cannot match filler words; queries with no grounded support above `MIN_EVIDENCE_SCORE` return `REFUSED_NO_EVIDENCE` (`RULE_RAG_002_INSUFFICIENT_EVIDENCE`).
3. **Verifiable Audit Trail:** Every request is written to an append-only SQLite ledger (`rag_audit_log`) with a deterministic SHA-256 `audit_hash` derived from the question, ruleset version, status, triggered rules, and cited chunk IDs.
4. **Pluggable Cloud / Local Backends:** When `AZURE_SEARCH_*` and `AZURE_OPENAI_*` variables are set, the service runs on live Foundry IQ (Azure AI Search) and Azure OpenAI (`gpt-4.1-mini`); without them, it falls back to zero-cost local backends so `pytest` and GitHub Actions CI run in seconds with no secrets.

---

## Run Locally
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -v
uvicorn app.main:app --reload
```
Copy `.env.example` to `.env` and populate your Azure AI Search and Azure OpenAI values to run in live cloud mode, then index the protocol documents with `python -m app.retrieval.ingest`.
