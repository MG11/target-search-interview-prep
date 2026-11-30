# B07. How do you know your work was impactful?

**Official impact sample, S03/S04.** Fact-safe STAR; use actual measurements.

Evaluated: business linkage, baseline/counterfactual, engineering guardrails and sustained adoption. Big numbers alone are not evidence.

## 1. Situation

“The workflow had [measured cost/latency/error/customer issue]. The baseline was [measurement/window], relevant because [business impact].”

## 2. Task

“I aimed to improve [metric] while preserving [correctness/reliability/quality]. My ownership was [scope].”

## 3. Action

“I designed [actual change], instrumented [method], compared [equivalent workloads or control], and checked [guardrails]. I separated [estimated savings] from [observed savings] and tracked rollout/adoption before extrapolating. Partner teams verified [contribution].”

For latency, identify mean versus percentile and query cohort. For cost, distinguish removed operations, utilization and actual billable savings; clarify time window and normalization. Do not claim causal impact from an uncontrolled before/after without caveats.

## 4. Result

“We observed [defensible result] over [period], with [guardrail outcome]. Confidence is limited by [confounder/measurement gap]. Next I would improve [measurement].”

Follow-ups: How calculated? Traffic changed? Infra changed? Countermetric worsened? Long-term adoption? Weak signals: invented metrics, no baseline, company-scale figures unrelated to personal scope and optimizing speed while losing correctness.
