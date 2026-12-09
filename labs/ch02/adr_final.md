# ADR-014: Store lookups for MDX-1 delivery

Status: accepted
Date: Sunday of week three
Decider: Kolin (delivery lead), reviewed by Shamanta and Jasim

## Context
Each MDX-1 document needs the Meghdut store's code and name from Meghdut's store directory, which
takes about 300 ms a call and allows 100 calls a minute per supplier. There are 240 stores.

## Constraints
- added p95 latency (ms): 50
- directory calls in the busiest minute: 100
- worst staleness (hours): 24
- new infrastructure to run: 0

## Options considered
- A. call the directory per document
- B. in-process cache, 24 h
- C. shared Redis cache, 24 h
- D. nightly sync to a table

## Decision
D. Sync all 240 stores from the directory into the existing database every night at 02:00 Asia/Dhaka
(three paged calls), and read store details from that table. A store code missing from the table is
looked up once in the directory and added; the delivery is held if the directory is down.

## Components
- `meghdut_stores` table: because of new infrastructure to run (uses the existing database)
- nightly sync job: because of worst staleness (hours)

## Claims
- added p95 latency (ms): 0.5
- directory calls in the busiest minute: 0

## Consequences
A store renamed during the day shows its old name until the next night: within the 24-hour limit.
If the nightly sync fails, the alert goes to the delivery team, and yesterday's table stays in use.
