# T09. Explain CAP without “always pick two”

**Public candidate report:** lower-level Backend L4 R1, S08. Not exact Lead Search evidence.

## 1. Definition

Under a network partition, a distributed system cannot guarantee both linearizable consistency and availability for every relevant request. CAP availability means every request to a nonfailed node receives a response under the model, not merely a monthly SLO.

## 2. How it works

Separated replicas cannot safely acknowledge conflicting writes as one real-time ordered history while each remains independently available. A system may block/reject some operations to protect authority, or accept divergent data under a declared conflict/eventual-consistency model.

## 3. Why it is needed

It forces explicit failure behavior and consistency boundaries. “Partition tolerance” is not a feature you can ignore when a real network partitions. Quorum intersection alone is not a complete linearizability proof: leadership/epochs, read/write protocol and concurrency behavior matter.

## 4. Example

### Design walkthrough

![Operation-specific authority, safe stale reads and partition recovery](../diagrams/cap-consistency-detailed.png)

[Editable diagram](../diagrams/cap-consistency-detailed.svg).

**Mental model: two offices cannot both promise they sold the last unique item if they cannot contact each other.** Some operations need one agreed authority; other operations can safely use an older copy.

The first lane is an authoritative operation, such as editing one logical review with an expected state version. The request reaches a fenced write owner backed by the required coordination/replication protocol. If a partition prevents safe ownership or the promised commit condition, refuse or delay that write rather than acknowledge conflicting changes.

The second lane is a safe derived read. A regional index/cache can show public product descriptions under its declared staleness contract even while replication is interrupted. That preserves useful service, but is not linearizable latest-data reading. A permission check or hard takedown cannot simply inherit the same stale-read policy.

The third lane restores the topology. Establish one valid write owner/epoch, fence former owners, replay/replicate compatible changes, reconcile versions/deletes and reopen operations after the required checks. If the system intentionally allowed divergent writes, it needs an explicit merge/conflict policy; replay alone cannot resolve every conflict.

**Concrete split:** regions A and B lose contact. A owns review writes and can still meet its commit protocol within its valid authority group, so some writes may continue there. B cannot safely make itself another unfenced owner. B may continue safe public reads, but refuses conflicting review edits. This is a partition scenario with operation-specific behavior, not "the whole service is AP".

If a policy check depends on unreachable current authority, fail closed for protected data. A cached positive answer from before revocation is not proof of present permission. If the business permits a bounded policy lease, explicitly model its duration and revocation trade-off rather than assuming one.

**Read-after-write example:** a user gets an acknowledged review edit from authority and immediately reads an asynchronous regional projection. It may still show old state. Route that user's status read to authority or use a documented version/watermark protocol if read-your-writes is required. Saying "we use replicas" does not provide that guarantee.

CAP consistency here means a real-time ordered single-copy view, not merely "eventually no data is corrupt". Availability is the model's response property, not a 99.9% monthly success metric. Normal-operation coordination latency remains a separate trade-off.

**Check the design:** partitioned writers do not both gain valid ownership; stale reads are limited to permitted data; accepted-write durability matches actual replication; failover fences the former owner; cache does not invent current authorization.

Catalog/search projection can serve stale public descriptions under an agreed freshness contract. Permission revocation must not be ignored to improve availability; an authoritative check may fail closed. Review identity/conditional edits reject conflicting authority writes, while public summaries can lag.

## 5. Trade-offs

Stronger authority often reduces availability during partitions and adds latency. Eventual reads improve resilience but require precise staleness/conflict and safety contracts. A system is not one uniform “CP” or “AP” label.

## 6. Alternatives

Discuss operation-specific consistency, single fenced write ownership, consensus-backed conditional writes and regional read projections. PACELC adds the normal-operation latency/consistency trade-off, but do not use a slogan instead of a failure policy.

## 7. Interview answer

“CAP constrains consistency and availability during partitions. I choose per operation: preserve authoritative ownership/permissions with appropriate coordination or refusal, while allowing safe stale public projections where the product permits it. I state what fails and what stays usable.”

**Follow-ups:** Replica = backup? No; corruption/deletion can replicate. Split-brain prevention? Fenced ownership/consensus and epochs. Can cache make unsafe authority available? It cannot create current permission evidence.
