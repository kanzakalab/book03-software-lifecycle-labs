# Billing conventions (skill: billing-conventions)

Use when writing or changing code under `billing/` (in the labs: `shared/invoicing/`).

1. Money is `Decimal`, never `float`. Round once per the governing rule, with an explicit rounding mode.
2. Dates on invoices are Asia/Dhaka calendar dates. Never call `datetime.now()` without a time zone.
3. Outbound HTTP goes through the shared client, passed in as `transport`. Do not import HTTP libraries.
4. Waiting is injected as `sleep`. Business code does not import `time`.
5. MDX-1 delivery: retry after 30 s, 2 min, 10 min, then hold. A 409 means delivered. Any other 4xx: hold, no retry.
6. Every write that must happen once is guarded in the database, not by reading first and writing later.
