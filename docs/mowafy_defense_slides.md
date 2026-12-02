# QANUN-VAR Defense Slides — Mowafy Workstream

## 1. Problem
Egyptian lawyers and startups need fast, source-grounded legal answers and structured case analysis. Free-tier LLMs must not hallucinate or expose confidential client data.

## 2. QANUN-VAR System
Four features: Legal Q&A, Contract Review, Case Analysis, and Contract Generation. Public-law content is retrieved and every answer is checked against available article text.

## 3. Mowafy Scope
- Feature 3 case analysis
- 50-question reference dataset
- 15 labeled contract cases
- 30 case/ruling-style test summaries
- Evaluation metrics and failure analysis
- Defense report and slides

## 4. Case Analysis Flow
Facts → parties/issues extraction → legal retrieval → source grounding → strengths/weaknesses → likely/likely not/undetermined outcome → mandatory disclaimer.

## 5. Evaluation Dataset
- 50 Q&A reference entries
- 15 synthetic labeled contracts
- 30 synthetic case summaries
- Public-law and synthetic labels are explicitly identified

## 6. Measured Results
- Recall@1: 80%
- Recall@3: 100%
- Recall@5: 100%
- MRR: 0.8667
- Citation verification: 100%
- Abstention: 100%
- Lexical faithfulness approximation: 40.51%
- Mean retrieval latency: 3.09 ms

## 7. Failure Cases
- Commercial article 537 ranked third instead of first
- Lexical faithfulness underestimates fluent paraphrases
- Full Ragas and human risk recall/precision require real specialist review
- Small sample law corpus does not contain every reference article

## 8. Fixes Applied
- Added article-rank logging
- Added refusal and disclaimer tests
- Added precision/recall/F1 contract metric helpers
- Kept unavailable metrics explicit instead of inventing numbers
- Added public-law benchmark, synthetic datasets, and review notes

## 9. Safety and Ethics
- No real client/case data used
- Every case result carries a non-binding disclaimer
- Unsupported cases refuse rather than inventing a legal rule
- Specialist sign-off is required before deployment

## 10. Future Work
- Official full-law ingestion with amendment history
- Real Ragas pipeline and API credentials
- Licensed specialist review
- Anonymized real case and contract dataset
- Better commercial-law retrieval and Arabic parsing
