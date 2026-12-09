# ADR-014: Store lookups for MDX-1 delivery

Status: proposed
Date: (draft)
Decider: (none)

## Context
Each MDX-1 document needs the Meghdut store's code and name from Meghdut's store directory.

## Options considered
- C. shared Redis cache, 24 h

## Decision
Use a shared Redis cache with a 24-hour TTL in front of the directory. Publish store changes as
events on Kafka and rebuild the cache with event sourcing, so every lookup is replayable.

## Components
- Redis: fast shared cache
- Kafka topic `stores.changed`: event-driven updates
- Event store: full history of store changes

## Claims
- hit rate: 0.95
- added p95 latency (ms): 5
- directory calls in the busiest minute: 10

## Consequences
Lookups are fast and the design scales to any number of stores.
