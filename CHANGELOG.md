# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## v0.5.0 (2026-12-17)

### Transaction history

- Search by reference, daily transaction ID, customer details, total or metadata with `search_transactions()`.
- Fetch a date range with `transaction_report()`. Both methods require the private token and return a list of `TransactionRecord` objects.

### Changes for existing users

- Python 3.11, HTTPX 0.28.1 and Pydantic 2.11 are the new minimum versions.
- Payment expiry must be 120 to 600 seconds. Payment totals, subtotals, order taxes and refunds reject fractional cents.
- After a read timeout, check the payment status before retrying a write. The SDK no longer retries writes with an uncertain outcome.
- Webhook subscription responses omit merchant tokens. Set `simulated=False` to disable test events.
- Assigning a phone number to a ticket that already has one raises `TransactionError` with code `BTRA_0041`.

### Fixes

- Include nullable item fields in checkout requests and count request time when polling.
- Accept both spellings of daily transaction IDs and preserve the original webhook dictionary.

[Full comparison](https://github.com/django-athm/athm-python/compare/v0.4.1...v0.5.0)

## v0.4.1 (2025-12-10)

### Refactor

- **exceptions**: improve ValidationError with structured field errors

## v0.4.0 (2025-12-01)

### Feat

- **webhooks**: add webhook support for transaction notifications

### Fix

- sync version to 0.3.0 across all version files

### Refactor

- simplify models and consolidate error code mappings

## v0.3.0 (2025-11-24)

### Fix

- use ErrorCode enum and make items parameter explicit
- **docs**: correct PaymentResponse field access in documentation

## v0.2.0 (2025-11-19)

### Fix

- **client**: improve validation error message formatting

## v0.2.0b0 (2025-11-19)

### Feat

- implement ATH Móvil Python SDK with full API support

### Fix

- **docs**: add missing pymdown-extensions dependency for MkDocs
- **docs**: address API documentation inconsistencies

### Refactor

- **docs**: convert API reference to clean markdown format
- consolidate CI workflows and improve project documentation
