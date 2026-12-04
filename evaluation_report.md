# QANUN-VAR Evaluation Report

**Owner:** Mowafy  
**Date:** 2026-12-02  
**Scope:** Mowafy datasets, case analysis, evaluation harness, and defense materials

## Executive summary

The initial benchmark demonstrates strong retrieval rank quality for the 5 in-domain sample legal questions: Recall@3 and Recall@5 are 100%, Recall@1 is 80%, and mean reciprocal rank is 0.8667. Citation verification is 100% and out-of-domain abstention is 100% for the available benchmark. Answer faithfulness, measured with the repository's lexical/sequence approximation, is 40.51% and should not be presented as an external Ragas score.

## Quantitative metrics

| Metric | Result | Interpretation |
|---|---:|---|
| Recall@1 | 80.00% | One commercial-code target was outside rank 1 |
| Recall@3 | 100.00% | Every benchmark target was in the top 3 |
| Recall@5 | 100.00% | Every benchmark target was in the top 5 |
| MRR | 0.8667 | Strong average first-hit rank |
| Citation verification accuracy | 100.00% | Citations passed the available verifier path |
| Faithfulness approximation | 40.51% | Conservative lexical/sequence comparison, not external Ragas |
| Abstention on out-of-domain | 100.00% | Traffic-law scope case abstained correctly |
| Mean retrieval latency | 3.09 ms | Only the local sample benchmark environment |

## Dataset coverage

- 50 Q&A reference entries in `evaluation/test_datasets/qa_reference.jsonl`.
- 15 labeled synthetic contracts in `evaluation/test_datasets/labeled_contracts.jsonl`.
- 30 synthetic case summaries in `evaluation/test_datasets/case_rulings.jsonl`.
- Specialist review notes in `evaluation/legal_specialist_review.md`.

## Failure cases and fixes

1. **Commercial-law article 537 ranked third, not first.**  
   Retrieved ranks began with unrelated article 2 and a parsing artifact. Fix: improve Arabic article parsing and commercial-law query expansion; rerun the benchmark after Ali's amended KB ingestion.

2. **Faithfulness approximation is low.**  
   Token coverage is sensitive to phrasing. Fix: run the full Ragas pipeline with an available LLM endpoint and ground-truth passages; retain the lexical metric as a no-API baseline.

3. **Risk precision/recall is not fabricated.**  
   The implementation provides the metric helper, but labels require contract-review predictions and a specialist-approved ground truth. Real values remain `null` until that pipeline is connected.

4. **Sample laws cover only part of the 50-QA reference set.**  
   A 50-item reference dataset can exceed the small sample corpus. Fix: ingest official Civil, Labor, and Commercial law article sets and rerun all 50 queries.

## Case-analysis implementation

Feature 3 now:
- extracts facts, parties, and common legal issues;
- retrieves source articles through the local retrieval service;
- generates `likely`, `undetermined`, or source-insufficient outcomes;
- adds a mandatory non-binding disclaimer;
- refuses with verifier notes if no article is retrieved.

## Applied fixes

- Added focused tests for refusal and disclaimer behavior.
- Added precision/recall/F1 contract-risk metric helpers.
- Added 7 passing Mowafy-focused tests.
- Added benchmark rank and metric output in `evaluation/results.json`.

## Limitations

The case summaries and contracts are synthetic and must not be presented as real judgments or client cases. External Ragas execution, risk human labels, and specialist sign-off require credentials and human review. These dependencies are recorded rather than hidden behind invented metrics.
