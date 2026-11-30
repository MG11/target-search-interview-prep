# T09. Explain CAP without “always pick two”

**Public candidate report:** lower-level Backend L4 R1, S08. Not exact Lead Search evidence.

## 1. Definition

Under a network partition, a distributed system cannot guarantee both linearizable consistency and availability for every relevant request. CAP availability means every request to a nonfailed node receives a response under the model, not merely a monthly SLO.

## 2. How it works

Separated replicas cannot safely acknowledge conflicting writes as one real-time ordered history while each remains independently available. A system may block/reject some operations to protect authority, or accept divergent data under a declared conflict/eventual-consistency model.

## 3. Why it is needed

It forces explicit failure behavior and consistency boundaries. “Partition tolerance” is not a feature you can ignore when a real network partitions. Quorum intersection alone is not a complete linearizability proof: leadership/epochs, read/write protocol and concurrency behavior matter.

## 4. Example

Catalog/search projection can serve stale public descriptions under an agreed freshness contract. Permission revocation must not be ignored to improve availability; an authoritative check may fail closed. Review identity/conditional edits reject conflicting authority writes, while public summaries can lag.

## 5. Trade-offs

Stronger authority often reduces availability during partitions and adds latency. Eventual reads improve resilience but require precise staleness/conflict and safety contracts. A system is not one uniform “CP” or “AP” label.

## 6. Alternatives

Discuss operation-specific consistency, single fenced write ownership, consensus-backed conditional writes and regional read projections. PACELC adds the normal-operation latency/consistency trade-off, but do not use a slogan instead of a failure policy.

## 7. Interview answer

“CAP constrains consistency and availability during partitions. I choose per operation: preserve authoritative ownership/permissions with appropriate coordination or refusal, while allowing safe stale public projections where the product permits it. I state what fails and what stays usable.”

**Follow-ups:** Replica = backup? No; corruption/deletion can replicate. Split-brain prevention? Fenced ownership/consensus and epochs. Can cache make unsafe authority available? It cannot create current permission evidence.
