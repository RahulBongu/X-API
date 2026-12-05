# Migration: evidence hierarchy (2026-12-05)

Database: `data\kb.sqlite3`. Rows preserved: 57. Added columns: none (already present).

| Tier | Rows | Rule |
|---|---:|---|
| A | 4 | Original/primary technical evidence (primary academic full text or abstract) |
| B | 18 | Full third-party mirrors of content attributed to the author; attribution not authenticated |
| C | 19 | Independent technical documentation, analysis, or public source code |
| D | 16 | Search snippets, incomplete extracts, unclassified |

Authenticity, completeness, date_certainty and verification_status are stored as separate fields. No record IDs changed; no rows were deleted. Re-running is idempotent.
