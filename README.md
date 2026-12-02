# Capital Markets Automation

A lightweight transaction operating system for finance teams managing debt, equity and compute infrastructure commitments. It turns structured deal records into an auditable daily operating brief, prioritizing closing blockers, lender follow-ups and reported covenant exceptions.

The aim is to answer three questions: **what is blocked, who owns the next action, and what needs escalation today?**

All counterparties, deal amounts and terms are synthetic. Nothing in this repository describes an actual financing, customer or lender.

## Quick start

Python 3.8+; no third-party packages or API keys.

```sh
python3 dealdesk.py
python3 -m unittest -v
python3 dealdesk.py --input examples/deals.json --as-of 2026-12-01 --out examples/output
```

## Example decision queue

From five synthetic transactions, the tool identifies $79M of active financing face value, $8M of closed financing face value, and two critical exceptions.

| Priority | Workstream | Finding | Next step |
|---|---|---|---|
| Critical | GPU equipment facility | Overdue legal diligence and unresolved closing conditions | Resolve equipment security documentation |
| Critical | Existing equipment loan | Reported DSCR 1.18x against 1.25x minimum | Validate measurement and review with counsel |
| Attention | Capacity purchase agreement | Action due within two days | Validate minimum volume and termination terms |
| Normal | Growth equity | Current action not yet due | Circulate updated forecast |
| Normal | Alternative leasing | On hold | No active action |

See the [generated daily brief](examples/output/daily_brief.md), [action queue](examples/output/action_queue.csv) and [machine-readable report](examples/output/report.json).

## Workflow

1. Import normalized financing records with transaction IDs, ownership, dates, diligence evidence and covenant measurements.
2. Validate identifiers, stages, amounts, dates, evidence states and covenant direction.
3. Apply transparent rules to identify exceptions and sort by criticality and action due date.
4. Export a Markdown decision brief, a CSV action queue and JSON for downstream reporting.
5. Have the deal owner validate terms and source evidence before communicating or making a decision.

## Alert logic

- **Critical:** reported covenant breach, missed close target, or unresolved standard diligence requirements at documentation stage.
- **Attention:** overdue/due-soon actions, missing next action, overdue diligence, missing evidence or covenant ratio within 10% of threshold.
- **Covenant monitoring:** compares measured minimum or maximum ratios to thresholds, records signed headroom, and flags measurements older than 90 days or dated in the future.
- **On hold:** excluded from active face value and not automatically flagged for missing follow-ups.

Diligence requirements are example templates, not legal conditions precedent. Covenant thresholds and definitions must be sourced from signed documents and verified by finance/legal teams. A flagged measurement is not independently verified proof of a contractual default. Face value aggregates proposed transactions of different types, not funded capital or expected cash proceeds.

## Production extension

A future version could ingest approved CRM and data-room exports, link each extracted field to its source, track dated changes and send a reviewable queue for approval. An LLM can assist in extracting structured fields and drafting summaries, but contractual terms, ownership and financial calculations remain deterministic and human-approved. The current version deliberately sends nothing externally and does not require model access.

Built as an independent research prototype with AI-assisted development.
