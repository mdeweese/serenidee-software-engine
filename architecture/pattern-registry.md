# PATTERN REGISTRY — single source of truth for locked patterns

**Born from:** DELEGATION-CHARTER §3.3 (binding 2026-07-04)
**Status:** INITIAL SCAFFOLD — first entry logged
**Owner:** Hermes
**Citation form:** "per <pattern-name> v<N> §<N>"
**Discipline:** A pattern not in this registry does not exist.

---

## How to use this registry

1. Before solving a problem, **search this registry** for a matching pattern.
2. If a pattern matches, **cite it inline** in your task packet:
   "per agent-rescope-template v1.0 §3" (same enforcement as Rule 34 §c).
3. If a pattern does NOT match and you're solving a novel problem, you are
   **building a new pattern**. The lifecycle:
   - DRAFT-UNPROVEN → written while the first case executes
   - PROVEN → first case closes successfully OR pattern survives first reuse
   - v1.0 FROZEN → versioned, changes only via version bump with changelog
4. After the case closes, **register the new pattern here** with: name,
   version, state, proving-case card ID, last-used date, owner department.
5. Pattern-bypass (re-solving from scratch a problem that has a locked
   pattern) = P2 violation, logged in rule_violations.jsonl class
   pattern-bypass. Per DELEGATION-CHARTER §3.5.

---

## Registered patterns

| Name | Version | State | Proving-case card | Last-used | Owner | Path |
|------|---------|-------|-------------------|-----------|-------|------|
| agent-rescope-template | 0.1.0-DRAFT | DRAFT-UNPROVEN | william-rescope-2026-07-02 + c-rollback-declared-20260704T153812Z | 2026-07-04 | governance | ~/.hermes/knowledge/agent-rescope-template.md |
| delegation-charter | 0.1.0 | ACTIVE (standing law) | delegation-charter-20260704T155124Z | 2026-07-04 | governance | ~/.hermes/knowledge/delegation-charter-lock-in-law-2026-07-04.md |
| rule-35-draft | 0.1.0-DRAFT | DRAFT-UNPROVEN | delegation-charter-20260704T155124Z | 2026-07-04 | governance | ~/.hermes/knowledge/rule-35-draft-2026-07-04.md |
| delegation-best-practices | 1.0.0 | PROVEN (6 principles from Mel 2026-07-04) | delegation-charter-20260704T155124Z | 2026-07-04 | governance | ~/.hermes/knowledge/delegation-best-practices-2026-07-04.md |
| agent-inventory-2026-07-04 | 1.0.0 | PROVEN (truth-audit of current state) | delegation-charter-20260704T155124Z | 2026-07-04 | governance | ~/.hermes/knowledge/agent-inventory-2026-07-04.json |
| script-class-tree | 1.0.0 | PROVEN (DATA-TRANSFORM end-to-end; 5 deferred) | 2026-07-09-script-class-tree-deferred-classes-decision-card | 2026-07-09 | governance | ~/.hermes/knowledge/SCRIPT-CLASS-TREE.yaml |

---

## Patterns in the back-capture queue (per §3.6)

Per DELEGATION-CHARTER §3.6: "Existing proven work gets back-captured.
Standing queue, low priority, one per day: walk the done column and the
shipped systems (walk-receipt G-2, taint sidecars, the batch-reconciliation
procedure, the handoff format, the atomic-rescope shape, canonical-email-sender
flow) and register each as a locked pattern."

Back-capture queue (in priority order):
- [ ] walk-receipt G-2 (signed artifact attestation)
- [ ] taint sidecar format
- [ ] batch-reconciliation procedure (rule batch + addendum)
- [ ] handoff format (5-artifact transaction)
- [ ] atomic-rescope shape (4-layer cut + backup + rollback)
- [ ] canonical-email-sender flow
- [ ] kanban lane discipline (NO CARD IS EVER DELETED)
- [ ] rule-34-citation discipline (per Rule 34 §c)
- [ ] rule-34-question-taxonomy (3 question types)
- [ ] capability-gate probe (12-test CRM-block + marketing-pass + edge-cases)

**One per day**, lower priority than operational work.

---

## When this registry is consulted (per §3.3, §2.1)

Per DELEGATION-CHARTER §3.3: "The registry is the first thing checked
at routing time." Per §2.1: route-first is intake step 1.

So the intake flow is:
1. Receive task.
2. Search PATTERN-REGISTRY.md for matching pattern.
3. If match: cite the pattern, route to the owning department/operator,
   follow the pattern.
4. If no match: log "novel pattern candidate" on the task card, route
   to the appropriate department, and at close, decide whether the
   solution is pattern-worthy (if yes, register here; if no, leave as
   one-off with the reason).
5. Pattern-bypass (skipping step 2-3) = P2 violation.

---

## Versioning (per DELIVERY-SPEC §0)

| Bump | Meaning | Required action |
|------|---------|-----------------|
| patch | clarification, no semantic change | note in changelog |
| minor | additive, backward-compatible | note in changelog |
| major | breaking, requires migration | note in changelog + migration guide |

**Current spec version:** v1.0.0 (initial)

---

## Cross-references

- DELEGATION-CHARTER: ~/.hermes/knowledge/delegation-charter-lock-in-law-2026-07-04.md
- Rule 35 draft: ~/.hermes/knowledge/rule-35-draft-2026-07-04.md
- Best practices: ~/.hermes/knowledge/delegation-best-practices-2026-07-04.md
- Agent inventory: ~/.hermes/knowledge/agent-inventory-2026-07-04.json
- Card: delegation-charter-20260704T155124Z
- Rule 22 (done = proven): see HERMES.md rule 22
- Rule 31 (attestation integrity): see HERMES.md rule 31
- Rule 34 §c (citation discipline): see Rule 34 addendum
| engine-promotion-doctrine | 1.0.0 | PROVEN (Fable counsel 2026-07-09, Lissa DECISIONS 1+2) | epd-20260709T225800Z | 2026-07-09 | governance | ~/.hermes/knowledge/ENGINE-PROMOTION-DOCTRINE-2026-07-09.md (2,792b, sha 0238264ae86a21d0) + ~/.hermes/knowledge/ARCHITECT-SEAT-2026-07-09.md (3,379b, sha db1f19e860b73439) | Q2 trim: shape_signature_v1.0.json + route() with 2-entry registry, deferred detection until 2-3 real engines; Architect-EXEMPT for 3 exact-hash real-provenance runs |
