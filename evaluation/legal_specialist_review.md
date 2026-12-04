# Legal specialist review notes — Mowafy datasets

**Status:** Synthetic review draft pending licensed specialist sign-off.

## Reviewed items

- 50 Q&A reference entries: verify article numbers and remove inaccurate paraphrases before real deployment.
- 15 labeled contracts: labels cover balanced, missing clauses, high risk, and one-sided penalty patterns.
- 30 case summaries: synthetic, explicitly non-binding, and intended only for software testing.

## Required specialist actions
- Confirm public-law article accuracy against the final official text and amendment dates.
- Replace synthetic rulings with anonymized or public court summaries only where permitted.
- Approve the Arabic legal disclaimer and the wording for `likely`, `unlikely`, and `undetermined` outcomes.
- Review whether each contract label is precise enough for precision/recall scoring.

## Current safety note
The implementation refuses when no supporting article is retrieved and includes a non-binding disclaimer in every case-analysis result.
