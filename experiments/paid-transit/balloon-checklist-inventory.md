# Balloon checklist inventory

## Experiment-scope update (2026-12-04)

Implementation is now authorized for the small standalone paid-transit arithmetic
experiment in this directory. Four unittest methods pass; quotes.py has 100%
statement/branch coverage (12 statements, 6 branches). See REPORT.md for evidence.
This supersedes the inventory-only authorization below solely for this arithmetic
slice. All 20 source checklist items and five illustrations remain pending; nothing
beyond arithmetic is established. No Cashu settlement, real FIPS integration,
hardware execution, commercial decision or whole-checklist completion is claimed.
The original inventory below is preserved as a historical snapshot, including its
then-current authorization and verification statements.

Inventory only; all entries pending. No implementation, spec audit, hardware test or prototype readiness established. Dependencies and evidence below are proposed inventory annotations, not quoted decisions or approved defaults. Current authorization covers this inventory only.

Sources fetched in full on 2026-12-04:
- https://felixfelix-bot.github.io/fips-paid-exit-thoughts/balloon-payments.html
  - HTML SHA-256: `4eacc5896cf81d22c587c4f9c533bff3eb792ef0b0d559bae491283a2eecfd9b`
- https://felixfelix-bot.github.io/fips-paid-exit-thoughts/shared-radio-bridge.html
  - HTML SHA-256: `11b9b2ead69c458f40512354f5dbb0ae759673a52d93bfa60780b4825a3c2708`

Completeness: 20 unchecked items: 9 payment checkboxes, 6 bridge checkboxes (A0–A5), and 5 literal `- [ ]` items in the bridge approval paragraph. Quoted item text is verbatim rendered text, with HTML markup removed and entities decoded; source punctuation and spacing inside text retained. Diagram subitems below expand the existing checklist, not additional source checkboxes.

## Payment article — Approval gate and pending payment/spec roadmap

### P1
- [ ] Decide the billable unit, including retransmits, duplicates and failed delivery; done when examples reconcile counters, charges and refunds. Undecided.
- Status: pending
- Dependency: Commercial decision by operator; P5 coverage review informs it.
- Evidence needed: Approved unit and worked retransmit, duplicate, failed-delivery and pass-end examples reconciling meter, charge and refund.

### P2
- [ ] Decide quote scope, expiry and repricing consent; done when path/direction changes cannot silently increase the accepted price. Undecided.
- Status: pending
- Dependency: Commercial decision; P1 and P5 inform scope.
- Evidence needed: Accepted quote schema and examples for expiry, path/direction changes and explicit repricing consent, including mesh-only versus egress.

### P3
- [ ] Decide payment risk, credit windows and loss limits versus atomicity; done when interrupted-hop examples state who can lose how much. Undecided.
- Status: pending
- Dependency: Commercial decision; P1–P2 and P5.
- Evidence needed: Interrupted-hop ledger showing prefunding/credit/atomicity assumptions, distinct proofs per neighbor and maximum loss/refund responsibility.

### P4
- [ ] Decide reverse-direction traffic and ACK pricing; done when request/reply examples identify every payer without accidental duplicate charges. Undecided.
- Status: pending
- Dependency: Commercial decision; P1–P3 and P5.
- Evidence needed: Request/reply and ACK accounting examples identifying each payer and preventing duplicate charges.

### P5
- [ ] Audit existing OpenTollGate/tollgate specs and open PRs for these provisions; only missing coverage should become focused spec PRs. This separate authorized research/spec work is not performed by this blog correction and does not approve code.
- Status: pending
- Dependency: Separate research/spec task; inventory is not that audit.
- Evidence needed: Pinned OpenTollGate/tollgate specs and dated open-PR list; provision-by-provision coverage matrix for P1–P4, links and gaps; focused PRs only for missing coverage, no code authorization.

### P6
- [ ] Choose direct, radio-relayed or mesh-only topology independently of tethering; verify routing, CGNAT overlap, MTU/fragmentation, uplink terms and abuse responsibility.
- Status: pending
- Dependency: Chosen deployment and topology, independently of tethering; approval for subsequent live tests.
- Evidence needed: Routing and NAT/return-path logs including 100.64.0.0/10 overlap; IPv4/IPv6 encapsulation MTUs, MSS and loss/reassembly traces; uplink terms and named abuse owner. For relays, data/ACK timing, duplicates, loops and half-duplex scheduling evidence for the selected R1/R2/R3 candidate.

### P7
- [ ] After explicit execution approval, test Linux plus ESP32 companion separately from any standalone ESP32 port; prove delivery, reboot recovery and bounded loss.
- Status: pending
- Dependency: Separate explicit execution approval; P1–P4, P6 and safe lawful test setup under P8. Shared crate is not prerequisite.
- Evidence needed: Pinned Linux daemon/host/ESP32 firmware and board IDs; end-to-end delivery and distinct neighbor-payment traces; power-cut/reboot persistence, grant and refund reconciliation with bounded losses. Standalone ESP32 assessed separately for RAM, flash, networking and power; not inferred from Linux success.

### P8
- [ ] Verify band legality separately from measured goodput; no arithmetic is a legal result.
- Status: pending
- Dependency: Jurisdiction, band, waveform, bandwidth, power and channel-access choice; approved hardware measurement task.
- Evidence needed: Authoritative applicable rules and compliance assessment, separate from measured bidirectional application goodput including ACK/retry overhead; no duty arithmetic or partial 2.4 GHz delivery promoted to legality or throughput proof.

### P9
- [ ] Embed all four planned illustrations inline and verify rendered HTML/mobile; illustrations are pending, not delivered by this text-only stage.
- Status: pending
- Dependency: Four diagram scopes below; accurate unresolved-decision labels.
- Evidence needed: All four inline assets and captions in published HTML, with desktop/mobile screenshots demonstrating legibility, no clipping and correct service boundaries.

## Bridge article — Candidate shared-library work

### B-A0
- [ ] A0. Verify reuse terms and scope. Root LICENSE exists; check third-party provenance and agree with Aljaz on dependency/publication and host/no_std boundaries.
- Status: pending
- Dependency: Reuse/scope review and Aljaz agreement; B-G1 before implementation.
- Evidence needed: Pinned root license and third-party provenance matrix, documented dependency/publication agreement and host/no_std boundaries.

### B-A1
- [ ] A1. lora-bridge-core at reference/fips-lr2021/lora-bridge-core/, modelled on rnode-modem-core: frame (our A5 5A | type | len | payload | CRC16-CCITT), modem (multi-session, same Fed shape), profiles, stats. Wire protocol stays byte-identical — this is a refactor of codec and routing, not a protocol change, so current firmware keeps working.
- Status: pending
- Dependency: B-A0 and B-G1 approval choosing reuse versus extraction; B-A3 baseline. Candidate conflicts with preference not to fork must be resolved, not silently implemented.
- Evidence needed: Pinned reviewed refactor diff, codec/session tests and byte-exact old/new wire fixtures proving current firmware compatibility; no third bridge protocol.

### B-A2
- [ ] A2. Port the boards onto it, one at a time: esp32-bridge/main/main.cpp (473 lines), then rp2040-bridge/src/main.cpp (535 lines). Gate each on the hardware acceptance scripts, not on compilation.
- Status: pending
- Dependency: B-G1, B-A1 and baseline B-A3; ESP32 first, RP2040 second.
- Evidence needed: Per-board pinned firmware, hardware IDs and complete acceptance-script logs; configure/TX/RX/status, payload bounds and regression evidence. Compilation alone insufficient; preserve known LR2021 register/FIFO behavior.

### B-A3
- [ ] A3. Host tests green before and after: tests/host/run_mock_e2e.sh (20/20) and the frame codec’s loss / reorder / duplicate / timeout cases.
- Status: pending
- Dependency: Pinned pre-change host/core revisions; approved test execution; rerun after each approved change.
- Evidence needed: Before/after run_mock_e2e.sh full logs showing 20/20 plus explicit codec loss, reorder, duplicate and timeout cases and exact commands.

### B-A4
- [ ] A4. Design compatibility before opcodes. Inventory RNode and RNodeMulti allocations; 0x70+ is not a safe unused range. Specify negotiation and unknown- command behavior. Balloon HELLO_ACK is a different protocol, not RNode negotiation. Done when old LoRa hosts and boards pass unchanged and extension cases are tested.
- Status: pending
- Dependency: Pinned RNode/RNodeMulti allocation audit before opcode selection; B-G2 decision before implementation.
- Evidence needed: Allocation table, negotiated capability and unknown-command specification, unchanged old-LoRa host/board acceptance, extension and end-to-end payload-limit tests; no conflation with HELLO_ACK.

### B-A5
- [ ] A5. Specify future FLRC airtime accounting. Not a current FLRC bug claim. Done when calculation and lock tests agree with measured airtime and reviewed rules.
- Status: pending
- Dependency: Selected FLRC configuration, reviewed applicable rules under P8 and approved physical measurement setup.
- Evidence needed: Documented FLRC airtime model and measured TX airtime matched to calculation/lock tests with stated tolerances; legality reviewed independently. No claim of an existing FLRC bug.

## Bridge article — Approval gate and pending decisions

### B-G1
- [ ] Approve scope, board targets and reuse versus extraction before implementation.
- Status: pending
- Dependency: B-A0 review; operator scope decision.
- Evidence needed: Explicit approval naming board targets, reuse/extraction choice and execution boundaries; inventory authorization is not this approval.

### B-G2
- [ ] Decide wire compatibility and negotiation only after opcode/allocation review.
- Status: pending
- Dependency: B-A4 allocation/design review phase.
- Evidence needed: Recorded wire compatibility and negotiation decision referencing pinned allocation inventory and legacy-host behavior.

### B-G3
- [ ] Approve test evidence: pinned host tests, unchanged LoRa acceptance, loss/reorder/ duplicate/timeout cases, FLRC configuration and measured airtime.
- Status: pending
- Dependency: Defined acceptance plan for B-A2–B-A5, followed by separately approved execution.
- Evidence needed: Operator-approved evidence criteria and pinned test reports covering every named category; approval of a plan is not a test pass.

### B-G4
- [ ] Embed the boundary illustration inline and verify desktop/mobile rendering later.
- Status: pending
- Dependency: Boundary diagram scope below and accurate distinction between balloon framing and RNode KISS.
- Evidence needed: Inline asset/caption and desktop/mobile render checks, with no clipping or claim of established compatibility.

### B-G5
- [ ] Keep deployment and commercial decisions in Balloon payments.
- Status: pending
- Dependency: P1–P9 retained as separate payment/deployment track.
- Evidence needed: Cross-linked decision records preserving ownership and all four unresolved commercial questions; bridge work does not silently settle them.

## Diagram expansion — all five pending (children of P9 / B-G4)

Titles and planned captions below are verbatim from the articles.

### D1: Pending illustration: topologies
> Planned inline caption: Direct and radio-relayed paths can reach an optional exit; mesh-only traffic has no exit fee. Tethering is an independent physical attribute.

- Status: pending
- Dependency: P9; preserve optional exits, independent tethering and unresolved payment/deployment choices.
- Evidence needed: Inline diagram and exact caption in published HTML, desktop/mobile screenshots confirming legibility and no clipping; factual review against the caption.

### D2: Pending illustration: Linux companion versus ESP32-only
> Planned inline caption: Linux owns the existing exit daemon and OS networking; ESP32 is its radio companion. A standalone ESP32 exit is a separate, unverified port.

- Status: pending
- Dependency: P9; preserve optional exits, independent tethering and unresolved payment/deployment choices.
- Evidence needed: Inline diagram and exact caption in published HTML, desktop/mobile screenshots confirming legibility and no clipping; factual review against the caption.

### D3: Pending illustration: inclusive costs
> Planned inline caption: Own costs A=2, B=3, C=1; quotes C=1, B=4, A=6; user pays A 6, A pays B 4, B pays C 1. No exit fee on mesh-only paths.

- Status: pending
- Dependency: P9; preserve optional exits, independent tethering and unresolved payment/deployment choices.
- Evidence needed: Inline diagram and exact caption in published HTML, desktop/mobile screenshots confirming legibility and no clipping; factual review against the caption.

### D4: Pending illustration: quote and payment flow
> Planned inline caption: Downstream quotes compose upstream; consent precedes neighbor payments. Expiry, repricing, delivery accounting and risk limits remain open.

- Status: pending
- Dependency: P9; preserve optional exits, independent tethering and unresolved payment/deployment choices.
- Evidence needed: Inline diagram and exact caption in published HTML, desktop/mobile screenshots confirming legibility and no clipping; factual review against the caption.

### D5: Pending illustration: protocol and driver boundaries
> Planned inline caption: Host stack → protocol/session core → board driver → radio; existing balloon framing and RNode KISS remain distinct until compatibility is proven.

- Status: pending
- Dependency: B-G4; preserve distinct protocols and host/core/driver/radio responsibilities.
- Evidence needed: Inline diagram and exact caption in published HTML, desktop/mobile screenshots confirming legibility and no clipping; factual review against the caption.

## Tiny proposed payment-experiment sequence — not implemented

1. Audit specs/open PRs (P5), then obtain explicit P1–P4 decisions and acceptance/loss limits; do not choose defaults implicitly.
2. After separate execution approval, exercise inclusive quotes with distinct neighbor funds/proofs: C=1, B=4, A=6; mesh-only has no exit fee. Record consent, scope, expiry and repricing.
3. Inject duplicate/retry/failed delivery, interrupted hops and power loss; reconcile meters, balances, grants/refunds and bounded loss against those decisions.
4. On an approved lawful direct-radio setup, test Linux plus ESP32 companion end to end, including reverse traffic/ACKs, MTU and reboot recovery. Evaluate relay and standalone ESP32 separately later; no shared-crate prerequisite.

## Inventory verification

Matched all 20 extracted source checklist strings exactly against the inventory; all 20 have pending status, dependency and evidence fields. Five planned illustration captions preserved. No spec/PR audit, hardware experiment, code, worktree or readiness claim produced. Full HTML was used because the web extractor returned only article beginnings.
