Ok, write down a temptative contract to let me study it. Do not apply until accepted.
Draft written, unapplied: docs/delivery/pending/contract-planning-detail-control.md (241 lines). It is deliberately not linked from the pending index and does not touch the planning brief or AGENTS.md, so it has no force until you accept it.

What's in it:

Lane card — five fields (outcome, acceptance evidence, in/out of scope, irreversible interfaces/invariants), with an illustrative Phase 2 card in Appendix A derived from the brief.
Triage order — Blocking → Implementation → Editorial → Future, with a bias toward deferring when unclear.
Decision rules — max 3 open Blocking items, every item needs owner/decide-by/default, accepted decisions freeze unless a new fact or implementation defect reopens them.
Register — one line per detail, reviewed only at fixed checkpoints; proposed location is docs/delivery/phase-2/open-questions.md.
Revision discipline — one revision per batch, not per edit.
AI review contract — max 3 blockers, each must name the lane criterion it affects; everything else is a one-line parking entry. Includes the prompt template.
Cost cap and sunset — if it costs more than ~20 minutes per checkpoint, simplify; trial ends at plan.md approval.
Three points worth scrutinizing before acceptance:

Register location. A separate working file keeps the 1,744-line brief from growing, but sits awkwardly with the revision-marking policy. The alternative is an appendix updated in the same batch as the brief. The draft states both.
The WIP limit of 3. It is deliberately aggressive. If Phase 2 genuinely has more independent blockers, the limit is wrong or the scope is too large — but that is the signal you want.
No new D# unless a work package is blocked. This is the rule that would have kept D18a/D18b as plan details instead of decision records.
One note: docs/architecture.md now shows as modified in git; I didn't touch it and left it alone.

