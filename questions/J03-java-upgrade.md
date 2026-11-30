# J03. How would you upgrade Java 8 to Java 17?

**Public L4 R1 report, S08.** Original proposed plan, not a historical claim.

## 1. Definition

A JVM upgrade changes runtime/toolchain compatibility, library behavior and operational characteristics; changing a version number is not sufficient.

## 2. How it works

Inventory services, JDK distributions, bytecode targets, build/test plugins, Spring/framework versions, agents, drivers and native dependencies. Identify deprecated/removed APIs and reflection/module-access assumptions. Some Java EE modules formerly bundled with older JDKs must be explicit dependencies where used.

Upgrade dependency/tooling compatibility in controlled stages. Compile/test under the intended runtime and run representative integration/load tests: GC pauses, heap/native memory, CPU, startup, TLS/certificates, serialization, timezones and client compatibility.

Do not assume default GC/runtime options remain identical or all JVM flags are supported. Temporary `--add-opens` workarounds need ownership/removal plans, not permanent unexplained blanket access.

## 3. Why it is needed

Runtime-compatible compilation does not prove production behavior or ecosystem compatibility. A failed dependency can affect authentication, telemetry or serialization despite green unit tests.

## 4. Example

Roll out one low-risk service, shadow/canary representative traffic, compare errors/p99/GC/CPU and partner contracts, then expand cohorts. Keep runtime/config/dependency artifacts for rollback; avoid mixing an irreversible data schema change into the same rollout.

## 5. Trade-offs

Broad simultaneous migration saves calendar steps but complicates diagnosis/rollback. Gradual migration costs coordination. New language features are optional and should not expand the initial runtime-upgrade scope.

## 6. Alternatives

Use an intermediate compatibility stage only when dependencies require it. Framework upgrades may be prerequisite; decide using support matrices rather than pretending every old library works unchanged.

## 7. Interview answer

“I treat Java 8-to-17 as compatibility and operational migration: inventory dependencies and removed APIs, update tooling, run contracts/load tests, canary and retain compatible rollback. I separate necessary runtime work from optional syntax rewrites.”

**Follow-ups:** Compile on 17 but deploy on 8? Bytecode/API target must match; runtime support is not implied. Rollback after schema change? Ensure backward compatibility or separate rollout. Benefit measurement? Supported/security baseline plus measured performance, not a guaranteed speedup.
