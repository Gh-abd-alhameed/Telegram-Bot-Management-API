# Project Strategy — [Project Name]

> This file belongs to this repository. Replace every placeholder. It is the project's source of truth, not a reusable global skill. Do not copy domain rules from another project without verifying they apply.

## 1. Status and ownership
- Status: Draft / Reviewed / Approved
- Last verified: YYYY-MM-DD
- Maintainer/decision owner: [role/team]
- Source of truth for unresolved decisions: [link/path]

## 2. Purpose and domain
- Problem solved:
- Primary users/actors:
- Core workflows:
- Out of scope:

## 3. Verified technology stack
| Area | Technology/version | Evidence/config path | Status |
|---|---|---|---|
| Python | | | |
| Web/API | | | |
| Persistence/ORM | | | |
| Database | | | |
| Migrations | | | |
| Authentication | | | |
| External services | | | |
| Tests/lint/type checks | | | |

## 4. Architecture and directory responsibilities
Document the actual request/job flow and each layer. Include a small diagram if useful. Mark planned folders/features as planned, not implemented.

## 5. Domain model and data rules
- Core entities and ownership:
- Relationships/cardinality:
- Unique/check constraints:
- Delete/retention behavior:
- Transactions and consistency:
- Migration/backfill policy:

## 6. API contract
- Versioning and route registration: (e.g., `/api/v1/` for public/general services and `/api/v1/admin/` for administrative services).
- Request/response schemas:
- Error format and HTTP status policy:
- Pagination/filter/sort conventions:
- Compatibility/deprecation policy:

## 7. Identity and authorization
- Authentication mechanism:
- Roles/permissions:
- Ownership/tenant/scope boundaries:
- Public versus protected routes:
- Deny-by-default and audit requirements:

## 8. Integrations and background processing
For each integration, document lifecycle, configuration, data ownership, retry/idempotency, failure behavior, and secrets handling.

## 9. Security and privacy
- Secrets/configuration policy:
- Validation and output encoding:
- Sensitive fields/logging:
- Rate limits/abuse cases:
- Data retention/privacy constraints:

## 10. Testing and quality gates
- Test commands:
- Required unit/integration/security tests:
- Lint/type checks:
- Safe test database and external-service assumptions:

## 11. Implementation conventions
Naming, async/sync policy, service boundaries, error handling, dependency injection, logging, and documentation rules.

## 12. Decisions and open questions
| ID | Decision/question | Status | Evidence/owner | Consequence |
|---|---|---|---|---|

## 13. Known issues and technical debt
| Issue | Evidence/path | Severity | Safe next step | Approval needed? |
|---|---|---|---|---|

## 14. Change protocol
1. Read this strategy and relevant source files before changing code.
2. Propose strategy changes when domain/architecture requirements change; do not silently drift.
3. Update this file when an approved change materially changes architecture or contracts.
4. Never run destructive data operations or production migrations without explicit authorization.
5. Report what was changed, what was tested, what was not tested, and remaining risks.
