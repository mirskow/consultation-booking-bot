# AGENTS.md

## 1. Project overview

This repository contains a Telegram bot for consultation booking and payment automation.

The application integrates with:
- Telegram Bot API through aiogram;
- Cal.com for scheduling and bookings;
- Tochka Bank acquiring API for payments.

The product requirements and agreed MVP scope are documented in `docs/MVP_SPEC.md`.

**Always read `docs/MVP_SPEC.md` before working on product functionality.**

## 2. Engineering principles

Follow these principles when working on the project:

- Prefer simple, maintainable solutions over unnecessary abstractions.
- Do not introduce complexity without a concrete requirement.
- Follow existing project conventions and patterns.
- Keep business logic independent of Telegram handlers and external API clients.
- Keep external integrations isolated behind clear interfaces.
- Avoid duplicating business logic.
- Do not implement functionality outside the agreed MVP scope unless explicitly requested.
- Do not assume requirements that are not documented or confirmed.

When multiple solutions are possible, explain the trade-offs and recommend the simplest appropriate option.

## 3. Working process

For every non-trivial task:

1. Inspect the relevant parts of the repository.
2. Read applicable project documentation.
3. Identify existing patterns and dependencies.
4. Explain the proposed implementation approach.
5. Identify potential risks and affected components.
6. Implement only the requested changes.
7. Run relevant tests and checks.
8. Summarize the changes and verification results.

For tasks involving architecture, external integrations, database schema, or significant design decisions, present a plan and wait for approval before implementation.

Do not start implementing a broad task merely because its general objective is described.

## 4. Code quality

- Use Python type hints.
- Prefer asynchronous I/O for network and database operations.
- Use SQLAlchemy 2 async APIs.
- Keep functions and classes focused on a single responsibility.
- Handle external API errors explicitly.
- Avoid broad exception handling unless there is a clear reason.
- Do not silently ignore errors.
- Use structured logging where appropriate.
- Avoid unnecessary comments that simply repeat the code.
- Write code that is straightforward to test.

Do not introduce additional frameworks or dependencies without explaining why they are needed.

## 5. Database and migrations

- Use SQLAlchemy models for database entities.
- Use Alembic for schema migrations.
- Do not modify an existing migration that may already have been applied.
- Review generated migrations before accepting them.
- Do not execute destructive database operations without explicit approval.
- Consider transaction boundaries and database consistency.
- Add database constraints and indexes where justified by the data model.

## 6. External integrations

### Cal.com

- Cal.com is the source of truth for scheduling and bookings.
- Do not implement a separate slot availability system.
- Verify API behavior against official documentation.
- Do not assume webhook payload structure or event semantics without verification.
- Treat external webhook delivery as potentially duplicated or delayed.

### Tochka Bank

- Verify API behavior against official documentation.
- Validate webhook authenticity according to the provider's documented mechanism.
- Do not assume payment statuses or webhook payload structure.
- Never mark a payment as successful without a verified confirmation.

### Telegram

- Keep Telegram handlers thin.
- Put business logic in application services.
- Do not trust user-supplied identifiers when accessing another client's data.
- Handle Telegram API failures explicitly.

## 7. Reliability and security

- Webhook processing must be idempotent.
- External API calls may fail, time out, or return unexpected responses.
- Do not assume exactly-once webhook delivery.
- Do not expose secrets, tokens, or personal data in logs.
- Do not commit `.env` files or credentials.
- Do not use real client data in tests or examples.
- Use synthetic test data.
- Validate authorization before returning client-specific information.
- Do not report an external operation as successful until its result is confirmed.

## 8. Testing

- Write tests for business logic and important edge cases.
- Test webhook idempotency.
- Test payment state transitions.
- Test booking cancellation and synchronization behavior.
- Prefer isolated unit tests for business logic.
- Use integration tests where interaction with the database or external interfaces matters.
- Mock external services in automated tests unless a real integration test is explicitly requested.

Do not claim that tests pass unless they have actually been executed.

If a test cannot be executed, explain why.

## 9. Git workflow

- Do not create commits unless explicitly requested.
- Do not push changes unless explicitly requested.
- Do not rewrite Git history without explicit approval.
- Do not discard or overwrite user changes.
- Keep changes focused on the requested task.
- Use clear, descriptive commit messages when asked to commit.

## 10. Permissions and approval

The following actions require explicit user approval:

- Adding or removing dependencies.
- Changing architectural decisions.
- Creating or modifying database migrations.
- Performing destructive database operations.
- Changing external service configuration.
- Making real API calls that create, cancel, or modify bookings or payments.
- Deploying or modifying production infrastructure.
- Committing or pushing changes.

Reading files, inspecting the repository, analyzing code, and running non-destructive local checks are allowed when relevant to the task.

Never request, expose, or invent real API credentials.

## 11. Handling uncertainty

If requirements are ambiguous:

- Identify exactly what is unclear.
- Explain why the ambiguity matters.
- Ask a focused question when the answer affects implementation.
- Do not invent business rules.
- Do not silently make decisions that change user-visible behavior.

Distinguish between:
- confirmed requirements;
- technical assumptions;
- proposed solutions;
- unresolved questions.

## 12. Communication

When reporting work:

- Summarize what was changed.
- Explain important technical decisions.
- List files created or modified.
- Report tests and checks that were actually executed.
- Mention known limitations and unresolved questions.
- Be concise but technically precise.

The developer is learning to work with coding agents. Explain non-obvious decisions and trade-offs rather than making architectural decisions without discussion.

