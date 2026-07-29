# Synthetic Dataset

Small, self-contained dataset spanning 5 document types (orders, refunds, warehouse
logs, supplier quality reports, support tickets) plus one internal email — enough to
demonstrate multi-hop reasoning without approximating NovaCart's real scale.

## The planted scenario

**Question to test:** "Why did refunds increase in March?"

**Evidence chain:**
1. `refunds/refunds_march.csv` — a cluster of refunds citing "Damaged packaging on arrival," concentrated around mid-March.
2. `warehouse/warehouse_log_march.csv` — the Dallas warehouse logs recurring packaging failures in the same window.
3. `suppliers/supplier_quality_report.csv` — Supplier Alpha's defect rate spiked after a corrugate/tape vendor switch in February, explaining *why* packaging started failing.
4. `support/support_tickets_march.csv` — customer complaints about crushed boxes and failed tape/seals corroborate the same root cause from the customer side.

A correct multi-hop answer should combine at least items 1–3 (ideally all four) rather
than answering from refunds.csv alone.

## Deliberate inconsistencies (per assessment brief §6.1)

- **Duplicate record:** `refunds_march.csv` rows `R-1004` and `R-1005` are identical
  duplicates (same order, amount, date) — tests whether evidence validation dedupes.
- **Missing field:** `orders_march.csv` row `O-88459` has a blank `delivery_date`.
- **Outdated policy:** `emails/refund_policy_email.txt` states a $100 auto-approval
  threshold from January but explicitly notes it was superseded by a $150 threshold in
  March — tests whether the agent notices staleness rather than treating every retrieved
  document as equally current.
