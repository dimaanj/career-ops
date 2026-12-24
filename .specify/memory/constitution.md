# Job Search Mini App Constitution

## Core Principles

### I. Human-in-the-Loop (NON-NEGOTIABLE)

Every external action (email, application form, Telegram message, LinkedIn message) MUST
require explicit user approval. The approval MUST be recorded in an immutable audit log and
MUST bind to a specific artifact version. The system MUST NOT auto-submit an application or
send a message without a recorded decision.

### II. Spec-Driven Development

Each feature MUST start from a specification in `specs/`. Implementation MUST trace to
functional requirements (`FR-*`) and success criteria (`SC-*`). Plans and task lists MUST be
updated before scope changes.

### III. Local-First and Privacy

User data MUST stay on the local machine by default. Storage MUST use SQLite on MVP.
The system MUST NOT send analytics, CV text, or contacts to third parties without explicit
consent. Secrets MUST come from environment variables or macOS Keychain, never from git.
Logs MUST NOT contain full message bodies or personal contact data.

### IV. Secure by Default

Every `/api/v1` request MUST validate Telegram `initData` with HMAC-SHA256 and check
`auth_date`. The backend MUST NOT trust `initDataUnsafe` for authorization. Access MUST be
limited to allowed Telegram user IDs. CORS MUST be restricted to configured origins.
Destructive or external actions MUST be idempotent and rate-limited.

### V. Simplicity and Testability

The implementation MUST stay small and modular. The backend MUST be FastAPI with Pydantic
schemas and SQLAlchemy over SQLite. The frontend MUST be React and TypeScript built with
Vite. Each API endpoint and approval transition MUST be covered by automated tests.

## Security and Privacy Constraints

- The Mini App MUST run behind HTTPS in any non-local environment.
- The frontend MUST send `X-Telegram-Init-Data` on every API request.
- The backend MUST reject invalid signatures, expired `auth_date`, and users outside the
  allowlist.
- Artifact access MUST use authenticated API endpoints. Public file URLs are forbidden.
- External sends MUST pass through executor adapters with approval checks and idempotency keys.
- Logs MUST record action type, user ID, artifact version, and timestamp without message text.

## Development Workflow

Feature work follows the Spec Kit flow: constitution, specify, plan, tasks, implement, and
converge. Backend verification uses `pytest`. Frontend verification uses `npm run typecheck`
and `npm run build`. Each feature review MUST check constitution compliance before merge.

## Governance

This constitution supersedes other project practices. Amendments require a documented reason
and an update to the version line. Versioning follows semantic versioning: MAJOR for
incompatible principle changes, MINOR for new principles, PATCH for clarifications.
Every feature MUST be checked against this constitution before implementation.

**Version**: 1.0.0 | **Ratified**: 2026-12-24 | **Last Amended**: 2026-12-24
