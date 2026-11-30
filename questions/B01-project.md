# B01. Explain your most relevant project and architectural decisions

**Project screen reported at adjacent Senior level, S07; official general preparation S03/S04.** Use a real indexing/search project. No resume details or invented internals are included in this repository.

Evaluated: depth, personal ownership, correctness, alternatives, cross-team boundaries, rollout and measured outcome. Allow five minutes, then interviewer-driven depth.

## 1. Situation

“The system supported [actual user workflow]. The problem was [measured latency/cost/correctness issue], with [real scale/time window]. The existing path was [brief before-flow].”

Define authority versus projections, access patterns and the actual failure/cost mechanism. Do not repeat company-wide traffic as traffic you personally owned.

## 2. Task

“I owned [specific design/implementation/rollout scope]. Success meant [measured target] while preserving [critical invariant]. Partner teams owned [contracts].”

Distinguish personal decisions from team/platform contributions.

## 3. Action

Explain the actual before/after representation and flow. Show one alternative and why it lost under the constraints. Detail the hardest correctness boundary: permission changes, stale updates, live/backfill races or rollout compatibility, **only if actually applicable**.

Describe how you aligned partners, validated assumptions, tested and shadowed/canaried, defined rollback and measured adoption. Label any hindsight proposal as a future improvement, not historical behavior.

## 4. Result

“We observed [supported outcome] over [period], measured by [method/baseline]. [Guardrail] stayed within [actual result]. The limitation was [honest uncertainty]. I learned [specific decision/process improvement].”

If no defensible quantitative metric exists, use verified qualitative outcome and explain missing measurement.

## Follow-ups to rehearse

What broke? Why this representation? Where is authority? How did revocations/deletes propagate? How know rollout was complete? How calculate impact? What did you reject? What would you change now? Who disagreed and why?

Weak signals: resume recitation, “we” without personal scope, unverified scale, no rollback and no concrete failure mechanism. Strong signal: precise invariant plus a real decision and outcome.
