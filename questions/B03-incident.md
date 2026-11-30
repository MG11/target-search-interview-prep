# B03. Describe a production incident you owned

**Role-based synthesis, S01.** Use actual severity and role; do not relabel an incident P0 to match a posting.

Evaluated: restoration, evidence-driven diagnosis, communication, delegation and systemic prevention. STAR spoken answer 3-5 minutes; hypothetical technical drills are in T08.

## 1. Situation

“At [actual time/context], [service/workflow] showed [symptom]. Impact was [supported affected-user/request scope], and severity was [actual level].”

## 2. Task

“I was [on-call/incident lead/component owner]. My first objective was restoration and protection of [correctness/security invariant], while [other owner] handled [role].”

## 3. Action

“I assessed impact and recent changes, assigned owners and communicated status. We mitigated with [actual safe rollback/throttle/failover]. After restoration, I used [traces/metrics/logs] to distinguish [hypotheses]. Evidence showed [root mechanism]. I drove [durable fix], regression/failure tests, rollout and runbook/alert improvements.”

State timestamps only if known. Describe uncertainty and why an action was reversible. Separate root cause from proximate trigger; avoid blame. A restart without explanation is not a durable fix.

## 4. Result

“Service recovered in [verified interval or qualitative outcome]. We verified [correctness/data repair]. Prevention included [specific owner/due date/guardrail]. I learned [lesson].”

Follow-ups: What did you do before root cause was known? Why rollback safe? Were data repaired? What would you automate? What alert was missing? Weak signals: no user impact, random retries, confidentiality leakage and prevention consisting only of “be more careful.”
