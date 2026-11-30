# Business model proposal: measurement escrow with bounded exclusivity

> **STATUS: PROPOSAL — first pass under standing authority. Not a company formation, not a
> solicitation, no spend authorised.**
> The operator asked for this specific mechanism to be proposed as the business model
> (2026-11-30): *"measurement escrow with bounded exclusivity… publish a Merkle root per epoch…
> subscribers buy a 14-day private window, then auto-publish… Shamir-split the release key k-of-n…
> **NOTE: the 14-day default is corrected to 48 h below (§1.2). The operator's quoted words are
> left verbatim; the parameter changed when the precedents were sourced.**
> buyers pay for a head start, not permanent secrecy."* This document turns that into an operable
> design with prices, costs, failure modes and a build order.

**Date:** 2026-11-30 · **Depends on:** `docs/MONETISATION-STRATEGIES.md` (#641, merged `5a4e124c`),
`docs/analysis/legal-uk-airspace-radio.md` (this branch)
**Lens:** mechanism, unit economics, legal fit, build order. **Not covered:** company form, tax,
fundraising, or anything requiring a lawyer's signature.
**Reasoning + evidence for the embargo design:** `docs/latency-embargo-rationale.md` — why this
beats selling suppression, and the sourced precedents (Spire/NOAA 24 h, WindBorne 48 h).

---

## 0. The model in one paragraph

Every flight produces a signed dataset. At the end of each **epoch** (24 h) the operator publishes a
**Merkle root** over that epoch's observations, plus a **ciphertext** of the data. The dataset's
existence and integrity are therefore publicly verifiable from the moment of capture, and the data
itself is unreadable. Subscribers hold a **time-locked release key** giving them a private window
(default **48 h** — corrected from 14 days, see §1.2); at expiry the key material is published and
the dataset becomes open. The
release key is **Shamir-split k-of-n** across parties with conflicting interests, so no single party —
including the operator — can publish early or suppress permanently. Buyers pay for a **head start**,
never for secrecy.

**Why this is better than both alternatives it replaces:**

| alternative | how it fails |
|---|---|
| publish everything immediately | no revenue; and the data is worth little as a one-off |
| publish nothing, sell exclusivity | no price floor (non-payment = status quo the buyer wanted), adverse selection, and it cannot be resold as "complete" later |
| **bounded exclusivity (this proposal)** | priced, verifiable, auto-reverting, and the public record is guaranteed |

---

## 1. The three artefacts, precisely

### 1.1 The epoch commitment

For each epoch `t` the operator computes `root_t = MerkleRoot(H(o_1) … H(o_n))` where each `o_i` is a
canonical observation serialisation and `H` is SHA-256. It publishes:

```
{ "epoch": "<ISO-8601 day>", "root": "<hex>", "count": <n>,
  "ciphertext_uri": "<blossom/nostr blob address>", "cipher": "xchacha20-poly1305",
  "release_after": "<t + 48h>", "k": 3, "n": 5, "shard_custodians": [...] }
```

**[D] Why a Merkle root rather than a hash of the whole file:** it lets a subscriber verify that the
row they later receive was in the committed set, without the operator being able to swap a row after
the fact. A single file hash proves integrity but not *membership*, which is what the buyer is
actually buying.

### 1.2 The bounded exclusivity window

`release_after` is committed **at publication time**, before anyone pays. That ordering is the whole
mechanism: a buyer is not trusting a promise, they are trusting a timestamp. **If `release_after` were
set after the sale, the model would be ordinary exclusivity with extra steps.**

**[D] 48 h is chosen from evidence, and 14 days was wrong.** The earlier draft set 14 days and
justified it as *"long enough to be worth paying for inside a 1–6 h assimilation cycle"* — which
contradicts itself: if value decays inside 1–6 h, a 14-day window cannot be priced against it.
Sourced precedents (`docs/latency-embargo-rationale.md` §2, §4):

| operator | window | source |
|---|---|---|
| Spire / NOAA public tier | **24 h** | Office of Space Commerce, 13 Aug 2021 |
| WindBorne (stated intent) | **48 h** | WIRED, 9 Aug 2025 |
| this proposal, first draft | **14 days** | ← 7× the longest precedent |

**48 h is the longest documented precedent**, and WindBorne's CEO states on the record that a
48-hour delay already makes the data *"no longer useful to other forecasters"*. A longer window buys
nothing the market has shown it pays for, and costs public utility. **A 14-day archive tier remains
available as a separate, explicitly-priced product for training/validation licensees** — a different
product for a different buyer, which is what the first draft conflated.

### 1.3 The k-of-n split

The release key `K` is Shamir-split `k=3, n=5` across custodians chosen so that **no two share an
interest**:

| # | custodian | interest | can it collude with the operator? |
|---|---|---|---|
| 1 | operator | revenue | — |
| 2 | a subscriber (rotating) | early access | only with 2 more |
| 3 | an independent research institution | long-term open data | no — publication is its mission |
| 4 | a timestamping/notary service | neutrality | no commercial stake |
| 5 | a second operator in the pool (§4) | its own data integrity | no — it competes |

**[D] What this buys, and what it does not.** It makes *suppression* require 3 colluding parties and
*early release* require 3 colluding parties. It does **not** make the data un-forgeable — the operator
controls the sensors. Provenance is handled separately, in §3.

---

## 2. Unit economics

All prices are **labelled estimates**; none is a quote. The cost side is computed from this repo's
own measurements.

### 2.1 Cost per flight-hour

| item | cost | basis |
|---|---|---|
| payload (49-part board, 11.74 g parts + substrate) | see note | `docs/MONETISATION-STRATEGIES.md` §1 — **over the 20 g budget**, so this is the binding constraint before any business question |
| balloon envelope | €15–40 | ESTIMATE, 36–40 in latex, not quoted |
| helium fill | €5–15 | ESTIMATE, unverified |
| launch effort | ~2 h | ESTIMATE |
| downlink | €0 | licence-exempt ISM; no airtime cost — this is the structural advantage |

**[D] The reason this model can exist at all:** there is **no airtime cost**. Commercial weather
constellations pay for satellite capacity; a licence-exempt ISM fleet pays nothing to transmit. That
is the only genuinely favourable unit-economics fact in the whole venture, and it is why a
cheap-fleet data pool is even conceivable. (The claim that commercial operators *do* pay for their
uplink is general knowledge, not a cited figure — no per-operator airtime cost is quoted here.)

### 2.2 Price points (all ESTIMATE, none validated by a buyer)

| tier | what they get | price | confidence |
|---|---|---|---|
| Public | everything, at `release_after` | free | — |
| Research | bulk historical, API | €200–500/mo | ESTIMATE |
| Commercial | 48 h exclusive window, real-time API | €2,500–10,000/mo | ESTIMATE — **this is the number that decides the business and it is unverified** |
| Campaign | bespoke flight campaign + report | €5,000–15,000 | ESTIMATE, from the operator's earlier material |

**[D] Break-even arithmetic, so the shape is visible:** at €5,000/mo per commercial subscriber, one
subscriber covers roughly **125–330 launches** at the envelope+gas cost above. That is the real
message: **the model is not launch-cost-bound, it is subscriber-count-bound.** With zero subscribers
it loses money at any launch rate; with three it is viable at a modest rate. Everything in §5 is
therefore ordered by "how do we get the first subscriber", not "how do we cut launch cost."

---

## 3. Provenance: the part that decides whether anyone believes it

**[D] A signed dataset from a device the operator controls proves authorship, not accuracy.** The pool
model in `docs/analysis/legal-uk-airspace-radio.md` §4 and #641 §5.1 leans on signed flight logs, so
this has to be stated plainly: signatures make contribution **auditable**, not **trustworthy**.

What actually raises trust, in ascending order of value:

1. **Device-signed observations** — this repo already has Nostr identity; sign the epoch root with a
   device key. Cheap, and it makes the commitment non-repudiable.
2. **GNSS as the anti-spoof anchor** — position must be consistent with plausible drift. A balloon
   that teleports is a fabrication signal.
3. **Cross-balloon agreement** — two independent balloons in the same air mass agreeing is far
   stronger evidence than either alone. **This is where the pool stops being a cost and becomes the
   product.** It is also the reason a fleet beats a single balloon on *credibility*, not just volume.
4. **Third-party calibration** — the only route to selling *weather* data to a met agency. Expensive;
   not required for NTN link-testing or for an RF-occupancy product.

**[UNVERIFIED, and probably binding]** whether any met agency will ingest uncalibrated hobby
observations even pooled. **Ask one buyer before building anything.** This single question gates
tiers 3–4 of the revenue ladder.

---

## 4. The pool, and how it composes with escrow

The escrow model works for one operator; the pool makes it work for many.

```
operator A ─┐
operator B ─┼─→ pool service ─→ epoch roots (per operator) ─→ subscribers
operator C ─┘        │
                     └→ contribution scoring → pro-rata payout
```

- Each operator commits **their own** epoch roots; the pool publishes a **pool root** over them.
- Contribution is scored on **accepted** observations (completeness, sensor agreement with
  neighbours, drift plausibility) — never on flight-hours alone, or people will fly uselessly.
- Payout in sats by accepted-observation share. This stack already has Cashu/NWC rails.
- **[D] The escrow window and the pool are orthogonal and compose cleanly:** the pool decides *who
  gets paid*, the escrow decides *when the public sees it*. Keeping them separate is what stops the
  pool from becoming a cartel that suppresses.

**[D] The failure mode to design against:** if the pool lets members vote on `release_after`, it has
re-invented permanent suppression with extra steps. **The window must be a constant in the protocol,
not a parameter the pool can set.**

---

## 5. Build order (fastest revenue first)

| # | step | why first | effort |
|---|---|---|---|
| 1 | **Write the NTN link-testing report** from flights already planned | needs no new hardware, no fleet, no customer commitment; sells a *report*, not a service promise | days |
| 2 | **Publish signed epoch roots for your own flights** — even with zero subscribers | establishes the timestamping habit and the public record before there is money in it; costs nothing and is the thing that makes the escrow credible later | days |
| 3 | **Sell one 48 h window** to one subscriber | proves the mechanism has a price at all. This is the real experiment | weeks |
| 4 | Grant applications (EUSPA / ESA InCubed / DIANA) aimed at GNSS-interference monitoring | non-dilutive, no customer needed first | months |
| 5 | Open the pool to other operators | only makes sense once (3) has a price and (2) has a format | months |

**Do not** build the pool infrastructure before step 3. A pool with no price is a hobby with
paperwork.

---

## 6. Failure modes

| # | risk | severity | mitigation |
|---|---|---|---|
| 1 | **No price floor** — nobody pays, data publishes on schedule, model degenerates to "publish free" | HIGH | that is the acceptable failure: it degrades to a public good, not to a loss. The escrow design is deliberately one-sided in the *right* direction |
| 2 | **Adverse selection** — the only buyers are those who most want suppression | HIGH | the 48 h bounded window caps what they can buy. Permanent secrecy is not on the menu |
| 3 | **Commitment proves existence, not truth** | MEDIUM | §3; cross-balloon agreement is the real answer |
| 4 | **Legal: commercialisation vs the meteorological exemption** | **HIGH** | see `legal-uk-airspace-radio.md` §4 — sell *timing of meteorological data*, never a separate non-meteorological mission |
| 5 | **Operational: the payload does not fit 20 g** | **HIGH** | the binding constraint before any of this; see #641 §1 |
| 6 | Key-shard custodian goes dark | LOW | `k=3 of n=5` tolerates two losses by construction |
| 7 | A subscriber leaks the key during the window | LOW | they bought the window; leaking it early devalues their own purchase. Economic deterrence, not cryptographic |

---

## 7. What would change the answer

- **A met agency says it will ingest pooled observations.** Then §3 item 4 becomes worth funding and
  the pool moves up the build order.
- **No subscriber pays for a 48 h window.** Then the business is grants + NTN reports, and the
  escrow is a public-good policy rather than a revenue model. **Say so plainly rather than adding
  tiers.**
- **The payload cannot be got under ~20 g.** Then the vehicle changes class and the legal analysis
  reopens; nothing in this document survives a heavier, non-meteorological mission unchanged.

---

## 8. Open items

1. `[UNVERIFIED]` All prices. None is a quote; none has been tested against a buyer.
2. `[UNVERIFIED]` Whether a met agency ingests pooled uncalibrated data — **the binding question**.
3. `[UNVERIFIED]` Envelope and helium costs for a 36–40 in latex balloon at a German launch site.
4. `[TODO]` The observation serialisation and canonical ordering must be pinned before any Merkle
   root is meaningful — a root over an unspecified encoding proves nothing.
5. `[TODO]` Custodian identities are placeholders; naming a research institution is a conversation,
   not a design decision.
