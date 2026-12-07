# R03. Chat application

> **PUBLIC CANDIDATE REPORT; Medium.** [R2-M direct question](https://www.ambitionbox.com/interviews/question/describe-the-high-level-design-of-a-chat-application-KbOLbOAq)
> and [Senior report directory](https://www.ambitionbox.com/interviews/target-interview-questions/senior-engineer):
> named Senior Engineer report published 27 June 2024, explicit R2 HLD with
> first 20 minutes on projects. Interview/date asked, team/location and total
> duration unknown. Visible report/question metadata read by coordinator
> 7 December 2026; site's generated answers were not used. Only “chat HLD” is
> reported: WebSocket/groups/receipts below are chosen assumptions, not source
> constraints. Not confirmed Search-Team or Lead evidence.

**60-minute practice route:** 0-5 scope; 5-12 scale/model; 12-20 API/storage;
20-35 flows; 35-48 scaling/failures; 48-55 security/recovery; 55-60 follow-ups.
For the reported project-heavy format, spend 20 minutes on R02 and compress
this design to its core decisions; historical total duration is unknown.

## 1. Clarifying questions

One-to-one or groups? Maximum group size? Message history and multi-device sync?
Ordering per conversation or globally? Delivery/read receipts? Offline delivery,
edits/deletes, attachments, search and encryption? What privacy/residency rules?

Assume one-to-one and groups up to 100 members, persistent history, multi-device
sync and text, delivery/read cursors. No public million-member channels, calls or
attachments in MVP. Server-readable encrypted-at-rest messages for this practice;
true end-to-end encryption changes search, abuse and key management.

## 2. Functional requirements

Create conversations, authenticate membership, send retry-safe messages, deliver
online, retain offline history, sync by cursor, update read cursor and revoke
membership. Presence/typing are best effort and ephemeral. A server acceptance
acknowledgment is not device delivery or human reading.

Search extension must enforce current membership and retention; a stale index
does not grant access to removed members.

## 3. Nonfunctional requirements and SLOs

Assume durable send p99 <200 ms within region, online delivery p99 <500 ms for
connected healthy clients, 99.9% send availability and per-conversation order.
No global total order. Accepted messages survive the chosen durable replication
boundary; device notifications are at-least-once plus dedupe.

Backlogs and connection buffers are bounded. Privacy and no cross-conversation
disclosure dominate presence availability. Explicitly negotiate whether removed
members retain historical messages; assume current access required for server reads.

## 4. Capacity estimates with explicit calculations

Assume 1M daily active users x 50 sends/day = 50M messages/day; /86,400 =
579 average/s. A 10x peak is 5,790/s. At 1 KB message/envelope, raw writes are
50 GB/day; 30 days = 1.5 TB; three stored copies = 4.5 TB before indexes/backups.
Assume average four recipient devices => 23,160 device deliveries/s at peak.

200k concurrent connections x assumed 20 KB gateway state = 4 GB across fleet,
excluding runtime/TLS/socket buffers. Each node's safe connection count follows
measured memory, file descriptors, reconnect storms and network. Ten thousand
connections/node would need at least 20 nodes before redundancy/headroom.

## 5. Entities, invariants, state machines, and data model

`Conversation(id, owner_shard, next_sequence, membership_epoch)`,
`Membership(conversation_id, user_id, role, joined_seq, revoked_at)`,
`Message(conversation_id, sequence, sender, client_message_id, body, created_at)`,
`DeviceCursor(user, device, conversation, delivered_seq, read_seq)`.

Unique `(conversation_id, sender, client_message_id)` with payload hash prevents
retry duplication. Ordered sequence allocation and durable message insert occur
in the same authority transaction or equivalent single fenced partition owner.
Do not allocate numbers independently on every gateway.

Message: `ACCEPTED -> DELIVERED_TO_DEVICE -> READ_BY_USER` are distinct facts.
Multiple devices have independent delivery state; user read cursor merges by max
under policy. Deleted messages retain sequence markers so sync does not stall.

**Worked example:** sender retries client ID c9 after lost ack. First commit
assigned sequence 42; retry returns 42. A device receives 42 twice, stores once,
then asks after 41 and deduplicates again. A receipt at 44 may advance a contiguous
read cursor only if the client semantics really mean all through 44 were read.

## 6. API design and contracts

`POST /conversations/{id}/messages` with `client_message_id`, bounded body and
payload hash; authenticated membership checked transactionally against relevant
epoch. Return `message_id`, sequence and accepted status. Same ID/different body
409; unauthorized 403/404; oversized 413; overload 429/503.

WebSocket events carry conversation, sequence, stable event ID and type.
Reconnect `GET /conversations/{id}/messages?after_seq=41&limit=100` supplies
authorized ordered history. Expired retention cursor returns explicit reset/
history-expired, not a fictional complete empty history.
`PUT /.../read-cursor` is idempotent monotonic max with valid sequence bounds.
Presence has a separate ephemeral contract and is not authoritative membership.

## 7. Database choices, schemas, constraints, and indexes

Start with sharded relational authority by conversation for membership/message
transactions; primary key `(conversation_id, sequence)`, unique retry key above.
At much larger write/history volume use a wide-column log plus a proven sequencer/
fenced ownership protocol; do not casually remove atomic dedupe/order guarantees.

Outbox `(conversation_id, sequence, event_type)` is committed with message;
Kafka distributes delivery and indexing. Connection directory in Redis maps
user/device to gateway with short leases, but missed directory entries trigger
history sync, not message loss. Object archive handles older retained history.
Search index is derived and current membership filters every retrieval.

## 8. High-level architecture diagram

![Chat architecture with durable acceptance](../diagrams/chat-architecture.svg)

The durable message path is separate from ephemeral online routing.
Notification workers do not own message truth.

## 9. Explanation of every component

Gateway owns connection lifecycle, auth refresh and bounded device buffers;
conversation service owns membership/dedupe/order; authority stores history and
outbox; Kafka buffers delivery events; fan-out workers resolve destination
gateways; Redis presence/directory gives best-effort routing; sync API repairs
missed online deliveries; receipt handler stores monotonic cursors; search worker
builds derived searchable text if privacy policy permits; observability reports
durable acceptance and delivery separately.

JVM: event-loop threads must not block on DB/network; offload bounded blocking
work and propagate cancellation. Slow clients cannot create unlimited queued
ByteBuffers. Graceful gateway shutdown tells clients to reconnect and relies on
durable sync rather than waiting forever.

## 10. Critical request sequence diagram

![Chat send and reconnect sequence](../diagrams/chat-sequence.svg)

Gateway authenticates -> conversation authority checks membership/current epoch,
reserves retry identity, allocates sequence and writes message/outbox atomically
-> commit -> ack sender. Outbox relays to Kafka; delivery worker routes to online
devices; devices acknowledge/dedupe. Offset commits follow durable worker effects
or replay-safe delivery state, not just queue insertion into gateway memory.

Client reconnects with last persisted cursor and fetches missing history.
Online events can race sync; sequence/identity dedupe handles overlap. A worker
crash after sending can repeat delivery; exactly-once UI effect is a client
dedupe guarantee, not a transport claim.

## 11. Scaling, partitioning, hot keys, and regional strategy

Conversation key provides order and locality. A very large group is a hot
partition; keep group-size limit, then evolve to channel fan-out/read models
only with changed latency/cost contracts. Fan-out on write suits bounded groups;
fan-out on read suits huge channels at read complexity cost.

Home region/owner per conversation, regional gateways near devices. Region
promotion must fence old sequencer before allocating further sequences. Async
regional copies imply possible accepted-data loss unless acknowledgment waits
for chosen durable cross-region quorum. State RPO rather than claim both free
global latency and zero loss.

## 12. Caching, queues, retries, backpressure, and DLQs

Cache history pages by conversation, visibility/membership scope, sequence range
and data version. Reauthorize membership before cache return. Presence uses
short TTL/heartbeat and can be stale. Redis failure falls back to history sync
under bounded admission, not authorization bypass.

Queues are partitioned by conversation; delivery retries have stable event IDs,
bounded attempts/jitter and per-device quotas. Slow clients are disconnected
with explicit resume instructions after bounded buffering. Poison events are
quarantined with redacted metadata and repaired from authority; don't log message
bodies by default. Offline push notification failure does not invalidate message
acceptance; provider UNKNOWN must not be blindly retried as a new send.

## 13. Bottlenecks and failure scenarios

Lost ack: dedupe returns original sequence. Duplicate/reordered delivery: client
identity/sequence plus gap sync. Gateway crash: reconnect, replay history.
Directory outage: degrade real-time routing, not history durability. Membership
revocation races send: authority transaction/epoch defines linearization point.
Hot group: limit and isolate. Search lag: disclose freshness and enforce current
membership. Network split: reject unfenced authoritative writes.

Metrics: accepted/send latency, outbox age, delivery lag, reconnects, dropped
connection buffers, history gaps, dedupe conflicts, ACL violations and shard
skew. Tests include transaction/retry races, membership revocation, online/sync
overlap, slow clients, burst reconnect/load/soak and regional restore.

## 14. Replication, consistency, availability, and recovery

Per-conversation authority is ordered; presence and delivery are eventual.
Replicate messages/outbox consistently. Backups and tested replay are separate
from replicas. Assume RTO 30 minutes as a target requiring measured restore;
accepted-write RPO depends on acknowledgment policy.

Fence previous sequencer, restore history/dedupe/sequence state, replay outbox
and rebuild directory/search. Verify no duplicate sequence or missing accepted
message and enforce retained deletion markers. Client sync is anti-entropy,
not proof that source retention may be shortened arbitrarily.

## 15. Trade-offs, alternatives, and future evolution

Durable acceptance costs latency but prevents “sent” messages disappearing.
Conversation sharding simplifies order but cannot split one hot conversation
without changing protocol. E2EE protects content but changes search/moderation/
multi-device keys; do not claim server full-text search without an appropriate
cryptographic design.

Encrypt traffic/storage, scope access, minimize message logs and rate-limit
spam. Version event/client schemas, canary gateway releases, drain gracefully and
retain backward-compatible sync. Costs are fan-out, long retention, replicas and
connections; attachments/large channels require new budget.

**Follow-ups:** Exactly-once delivery? At-least-once transport with durable dedupe.
Why not timestamps for order? Skew and concurrency; authority assigns sequence.
Unread counts? Derive from last-visible sequence/read policy, accounting for
deleted and inaccessible messages rather than blindly subtracting every ID.
Removed member still has local text? Server revocation cannot erase an already
downloaded copy; state that boundary honestly.

**Closing:** “I separate durable ordered acceptance from online delivery and human
read state. A conversation authority atomically assigns sequence, deduplicates
client identity and writes an outbox. Real-time routing is best effort over a
durable history that repairs gaps after reconnect. The scaling boundary is the
conversation, and the correctness boundaries are membership, fenced sequencing
and explicit acknowledgment durability.”
