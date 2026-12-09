# MDX-1 delivery worker: runbook

## Configuration

| Variable | Meaning |
|---|---|
| `MEGHDUT_URL` | Meghdut's delivery endpoint |
| `MEGHDUT_TOKEN` | The bearer token for that endpoint |
| `DELIVERY_WORKERS` | How many invoices are sent at once (default 4) |

## Retries

The worker retries a failed delivery at 30 seconds, 2 minutes, and 10 minutes after the first try, then holds it (MDX-1 section 5.1). <!-- fact: settings.retry_waits -->

```
>>> from settings import retry_waits
>>> retry_waits()
[30, 120, 600]

```

## Held invoices

An invoice is held after its last retry, or at once on any 4xx answer other than 409.
At most 500 lines go in one document (MDX-1 section 4.1). <!-- fact: settings.MAX_LINES -->
To send held invoices again after fixing the cause, run `scripts/requeue_held.py`.
