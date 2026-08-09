# Architecture Documents

## Script Class Tree

The Script Class Tree (`script-class-tree.yaml`) is the root contract every generated script must satisfy. It enforces:

- **Ledger logging**: every run writes an append-only ledger entry
- **Fail loud**: named failure on any error, no silent skips
- **Secrets**: runtime injection only, never inline
- **Skeleton**: hash-pinned, generation fills SLOT markers only
- **Verifier**: independent -- generator never verifies its own output
- **Lint**: AST + secret scan + egress scan
- **Sandbox**: first 3 runs in class sandbox tier
- **Promotion**: receipt-gated, requires harness PASS

The "Law of the Tree": a child node may only NARROW its parent. Sets are subsets, temps are lower, forbidden stays forbidden, required stays required. Any widening is a P1 defect.

## Pattern Registry

Locked patterns that have been proven through real use. A pattern not in the registry does not exist. Pattern-bypass (re-solving from scratch a problem that has a locked pattern) is a P2 violation.

## Doctrine Index

The Hermes knowledge base contains 200+ documents encoding the operating doctrine, decisions, and lessons learned. Key categories:

- **Constitution** -- binding rules and their amendments
- **Handoffs** -- transaction records between agents
- **Canon** -- canonical definitions and specifications
- **Lessons** -- failure-driven knowledge capture
- **Directives** -- operator instructions and their execution records
