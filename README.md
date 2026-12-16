
# QANUN-VAR

Intelligent Arabic legal assistant for Egyptian lawyers and startups (DEPI Agentic & Gen AI track).
Four features — Legal Q&A with citations, Contract Review, Case Analysis, Contract Generation —
coordinated by a LangGraph Orchestrator over a shared, source-grounded legal knowledge base.

## Repo rules (all members)
1. `main` is protected. Work on feature branches, merge via peer-reviewed PR.
2. Import shared services ONLY: LLM from `shared/llm_service.py`, search from
   `shared/retrieval_service.py`, file parsing from `shared/document_service.py`.
3. Agents speak `shared/schemas.py` (AgentRequest -> AgentResponse) via `run_agent`.
4. Never send client/case data to free-tier APIs — public legal texts only.
5. Run `pytest` and `ruff check` before every PR.

## Quick start
```bash
cp .env.example .env   # fill in free-tier keys (Gemini, Groq, OpenRouter)
pip install -r requirements.txt
uvicorn api:app --reload        # API on :8000
cd frontend && npm install && npm run dev   # UI on :5173
# or: docker-compose up --build   # API + UI on :8000
```

## OCR for scanned contracts
Install the Tesseract OCR engine with Arabic (`ara`) language data and make the
Tesseract executable available on `PATH`. `pytesseract` calls this local engine.
Scanned PDFs and image uploads always require human confirmation before review;
the reported mean OCR confidence is an engine score, not a probability that the
recognized text is correct. If Tesseract or Arabic data is unavailable, the
upload endpoint returns an error instead of silently skipping OCR.
The demo API keeps confirmation state in memory, so a server restart requires
the document to be uploaded and confirmed again.

## Contract-review status
The checklists in `checklists/` are unsigned drafts pending review by a legal
specialist. Until signed off, contract-review responses are marked `degraded`;
their structural flags and suggested text are not legal advice or validated
legal conclusions.

## F2 risk-label evaluation
After a legal specialist supplies labeled contracts, run:
```bash
python -m evaluation.risk_metrics evaluation/test_datasets/contract_risks.jsonl
```
Each JSONL record contains `text`, optional `contract_type` and `party_role`, and
`labels`, mapping detected clause numbers to expected `high`, `medium`, or `low`
labels. The script runs F2 and writes precision/recall metrics to
`evaluation/results.json`. No labeled contract dataset is currently present, so
no metrics are reported or inferred here.

## Sprint gates
| Day | Gate |
|-----|------|
| 2 | KB indexed + all 4 mock agents route end-to-end |
| 4 | Feature 1 end-to-end with Citation Verifier |
| 7 | All four features integrated |
| 9 | Evaluation report with failure cases |
| 10 | docker-compose delivery + defense readiness |
