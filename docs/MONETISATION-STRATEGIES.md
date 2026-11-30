# Monetisation strategies — pico-balloon data, LR2021 fleet

**Status:** working document, no decision taken
**Owner:** operator
**Last measured:** 2026-11-30

This collects every monetisation idea raised so far, filters them against what the
hardware can actually carry, and records the one genuinely novel idea (the data
escrow pool) properly rather than as a slogan.

**How to read the confidence markers.**

- `[MEASURED]` — computed on this project, reproducible from the scripts described.
- `[VERIFIED]` — sourced to primary legislation or a regulator's own published text, with
  a citation in §4.
- `[NOT VERIFIED]` — a specific open question with a named way to close it.
- `[ASSUMED]` — a placeholder that must be replaced with a real quote before use.

An earlier draft marked the entire legal section `[UNVERIFIED]`. It has since been
re-sourced against primary legislation, and **three of the four points changed**, one of
them materially (§4.4: the light-balloon threshold is 4 kg, not 2 kg, and the launch-state
authorisation applies to light balloons too).

---

## 1. The constraint that filters every strategy

`[MEASURED]` The payload target is **under 20 g total**. The flight board of record
(`hub_board_v11_stage1`) is **~29 g** at 57.75 cm² and 1.60 mm FR4, of which substrate is
17.09 g. **The board alone exceeds the entire payload budget by ~45%.**

And thinning the substrate does **not** rescue it. `[MEASURED]` Component mass alone is
**11.74 g** — and that 20 g is the *whole* balloon payload, which must also contain the
envelope, balloon film, antenna and solar cells. Realistically the board gets ~10–12 g.

| outline | thickness | substrate | parts | total     | vs ~11 g board budget |
|---------|-----------|-----------|-------|-----------|-----------------------|
| 57.75 cm² | 1.6 mm | 17.09 g | 11.74 g | 28.93 g | **2.6× over** |
| 38.6 cm²  | 1.6 mm | 11.41 g | 11.74 g | 23.25 g | **2.1× over** |
| 38.6 cm²  | 0.8 mm | 5.71 g  | 11.74 g | 17.45 g | **1.6× over** |

**The wall is the parts, not the PCB.** Even at 0.8 mm on the reduced outline, the
49-part board is 17.45 g — it misses the board budget by ~60%. Substrate thinning is a
one-way saving of ~11 g; after that the only lever left is **deleting components**, which
is the same conclusion the "essential parts only" thread reached from a different
direction. A 49-part flight computer is not a sub-20 g instrument regardless of stackup.

That single fact reorders the whole document: no data product is sellable from a
platform that cannot fly. The mass budget is the gate, not the business model.

`[MEASURED]` Reaching 20 g requires both levers, roughly:

| outline            | thickness | substrate | est. total |
|--------------------|-----------|-----------|------------|
| 57.75 cm² (v11)    | 1.6 mm    | 17.1 g    | ~29 g      |
| 38.6 cm²           | 1.6 mm    | 11.4 g    | ~24 g      |
| 38.6 cm²           | 0.8 mm    | 5.7 g     | ~17–18 g   |

`[MEASURED]` The thin-substrate option costs nothing in routing work — it is a stackup
and fab-option decision.

---

## 2. The telemetry budget — what can a 20 g balloon actually record?

This is the section that kills most of the exciting ideas, so it goes before them.

`[MEASURED]` Assumptions: 8 MB SPI NOR flash (~0.05 g), ~40 h of daylight logging
between downlink opportunities, 14 h night.

### Raw I/Q is not viable at this mass

The `SAMS0N1TE/lr2021-sdr` project (MIT, real, verified) demonstrates 100 MHz–2.74 GHz
continuous receive with 16-bit I/Q at up to 500 ksps, or 8-bit at up to 800 ksps.

| mode                | rate       | 8 MB holds |
|---------------------|------------|------------|
| 16-bit @ 500 ksps   | 1000 kB/s  | **8 s**    |
| 8-bit @ 800 ksps   | 800 kB/s   | **10 s**   |

A 1–30 MHz band survey at 200 kHz resolution needs ~150 sweeps ≈ 120 MB — **15× over the
8 MB budget** for a *single* survey. Raw I/Q capture is a ground-lab tool, not a flight
instrument at 20 g. Anyone selling "SDR spectrum capture from the stratosphere" on a
sub-20 g platform is selling something they cannot deliver.

### Derived metrics fit comfortably

| product                                              | B/record | per 40 h | % of 8 MB |
|------------------------------------------------------|----------|----------|-----------|
| GNSS C/N0 + position, 1/min                          | 80       | 192 kB   | 2.4%      |
| + 32-bin noise floor per band                        | 208      | 499 kB   | 6.2%      |
| + peak list (8 peaks × 8 B × 4 bands)                | 464      | 1114 kB  | 13.9%     |

So the flyable data product is **derived metrics, computed on-board, logged compactly** —
GNSS signal quality, noise floor, peak lists, position/wind, temperature/pressure. That
is a real dataset. It is not a spectrum analyser.

### Downlink time is the other half of the constraint

`[MEASURED]` Emptying a 1.1 MB buffer:

| mode                        | bitrate    | time @100% | @20% util |
|-----------------------------|------------|------------|-----------|
| LR-FHSS (long range)        | 2.6 kbps   | 57 min     | 4.8 h     |
| LoRa SF7 / 125 kHz          | 5.47 kbps  | 27 min     | 2.3 h     |
| FLRC 260k (near gateway)    | 260 kbps   | 34 s       | 2.9 min   |
| FLRC 2.6M (ideal)           | 2.6 Mbps   | 3.4 s      | 20 s      |

**Implication for product design:** high-resolution datasets are only deliverable when a
balloon passes near a gateway with FLRC. Long-range LR-FHSS can only carry summaries.
Either the product is low-bandwidth by design, or the value depends on gateway density —
which is exactly the chicken-and-egg problem the operator already identified.

---

## 3. Strategy catalogue

### 3.1 Weather / atmospheric observations

Sellable observations are **profiles**, not single-altitude drift. `[UNVERIFIED]` The
distinction matters commercially: national met agencies and defence buyers purchase
vertical soundings (surface→25 km), not isopycnic float tracks.

A constant-altitude pico fleet cannot produce vertical profiles without ballast/venting,
which at 20 g is not available. What it *can* produce is continuous Lagrangian wind tracks
and temperature/pressure at one level across regions with no ground stations — genuinely
useful for trajectory validation and model training, not for operational assimilation.

| buyer segment                  | what they buy                                  | status |
|--------------------------------|------------------------------------------------|--------|
| National met agencies (NOAA, DWD, EUMETSAT) | DaaS into operational NWP        | Needs WMO-grade calibration; unlikely for a pico fleet |
| AI weather modelers            | bulk trajectory data for training/validation    | Plausible; lower bar than operational NWP |
| Aviation / jet-stream analytics| real-time upper-air wind vectors                | Latency-sensitive; see downlink constraint |
| Academic                       | free and open (Pico Balloon Archive model)      | No revenue, high credibility value |

`[UNVERIFIED]` Reported commercial benchmarks: USAF ceiling contract to WindBorne
Systems, and a Series B round. Treat as market-existence evidence only — the specific
figures came from a search summary and must be sourced from filings before any use.

**Honest verdict:** the calibration bar for paid *weather* data is high (unshielded
thermistors read 10–20 °C warm in daylight at altitude — `[UNVERIFIED]` but physically
plausible and consistent with the sensor literature). GPS-derived wind is the exception:
it needs no calibration, and it is the strongest thing this platform can honestly sell.

### 3.2 Passive RF / GNSS interference monitoring

**The best fit for the hardware, with one hard legal caveat (§4).**

GNSS C/N0 monitoring fits in 80 B/record. It is receive-only, so it costs no transmit
energy. Drift is an advantage: the balloon goes where you cannot put a receiver.

Buyers: maritime insurers, aviation security, spectrum regulators, defence analysts.
`[UNVERIFIED]` as to whether they currently pay for this from balloon platforms.

### 3.3 NTN / satellite link testing (hosted payload)

Fly a partner's waveform or firmware on flights already happening; sell the link-budget
data (Doppler, SNR, packet loss). No end-user traffic, no SLAs, no telecom licence for
carried data.

`[UNVERIFIED]` Suggested pilot pricing €5k–15k per campaign. Plausible for R&D budgets.
**This is the shortest path to first revenue** because the buyer's risk is low and the
deliverable is a report, not a service commitment.

### 3.4 IoT data muling / store-and-forward

Technically attractive (LoRaWAN native) but commercially weak at this scale: needs
S-band airtime agreements and uptime guarantees, and the customer must accept
"read when a balloon happens to drift overhead". Defer.

### 3.5 FLRC burst imaging

Camera adds mass, needs attitude stabilisation, needs a tracking ground station to catch
a burst. At 20 g this is not a serious option. Defer.

### 3.6 Latency embargo / tiered release — ADOPTED as the model

Release delayed data free (credibility, academic goodwill, model-training market) and sell
real-time. **This is the operator's chosen model** and it is the reasoning behind §5, so it
is worth stating why it is the right shape rather than merely a permitted one.

**It is what the established operators already do.** `[UNVERIFIED — to source from public
filings and programme documents]` Spire, WindBorne and Planet-style operators sell
low-latency access and allow a delayed or academic tier. The point of citing them is not
prestige: it is that the tiered structure has survived contact with commercial buyers, which
a novel structure has not.

**It solves the four problems in §5.2 by construction, not by mitigation:**

| problem with "pay me to stop publishing" | why the embargo does not have it |
|---|---|
| no price floor — non-payment just means publication | the buyer pays for a *window*, which has a computable value: how many decisions change in 14 days |
| adverse selection — only the guilty want suppression | everyone knows publication is coming, so wanting a head start carries no signal |
| commitments prove existence, not truth | provenance is still proven, but nothing rests on it being *secret* |
| conflicts with the meteorological exemption | publishing remains the default and the data is eventually open — the mission reads as observation, not surveillance |

**The one thing the embargo does that suppression cannot:** it monetises the *same* data
repeatedly instead of once. A suppressed record is sold once to one buyer and then has no
further value. An embargoed record is sold as a head start, then published free where it
builds the credibility and citation record that makes the *next* sale easier. Suppression
consumes the asset; embargo compounds it.

**Where it is genuinely weaker, stated plainly.** The revenue ceiling is lower. Suppression
could in principle extract a very large one-off payment from a highly motivated buyer; an
embargo cannot, because the buyer always has the free option. The embargo trades a small
chance of a large payment for a high chance of a modest, repeatable one. For a one-person
operation with unpredictable launch cadence, the repeatable one is the only financeable
shape — but it is a real trade, not a free win.

### 3.7 Grant / dual-use funding

`[UNVERIFIED]` EUSPA, ESA InCubed, Cyber Innovation Hub der Bundeswehr, NATO DIANA are
cited as funding GNSS-interference and novel-sensing work in Europe. If accurate this is
non-dilutive money for exactly the RF-monitoring angle, and it does not require a
customer to exist first. **Worth checking before any commercial push** — grants are
usually easier than first enterprise sales for a one-person hardware project.

---

## 4. Legal and regulatory constraints — sourced

Earlier drafts of this section were marked `[UNVERIFIED]`. They are now sourced to
primary legislation and to Ofcom's own published guidance. Three findings changed, and
one of them changes the design.

### 4.1 UK airborne ISM use is prohibited by statutory instrument — VERIFIED

**Source:** The Wireless Telegraphy (Exemption) Regulations 2021, reg. 4, as substituted
by the Wireless Telegraphy (Exemption) (Amendment) (No. 3) Regulations 2026
(**S.I. 2026/1133**), in force 10 November 2026.
<https://www.legislation.gov.uk/uksi/2021/493/regulation/4>

The regulation exempts SRD use from the licensing requirement **only if**:

> "(a) it does not cause or contribute to any undue interference to any wireless
> telegraphy; and (b) **in cases where the interface requirement does not state that
> airborne use is permitted, use is not airborne.**"

So the prohibition does not live in IR 2030 itself; it lives in the exemption
regulations, which is why it binds. **Default is no airborne use.** Permission exists
only where IR 2030 says so explicitly for that specific band and application.

Ofcom states the same rule in prose — SRDs "are not permitted to be used airborne, unless
otherwise stated in Interface Requirements".

`[NOT VERIFIED]` Which of the bands in use here (433 MHz, 868 MHz, 2.4 GHz) carry an
explicit airborne permission. IR 2030 could not be retrieved: `ofcom.org.uk` returns
**HTTP 403** to every automated request, including with a browser user-agent. This needs
a human with a browser, or an email to Ofcom. **Do not assume the answer either way.**

**Design consequence, unchanged in direction but now with a citation:** a GNSS geofence
that mutes TX inside the UK FIR and territorial waters is mandatory, with
store-and-forward to on-board flash until the balloon is clear. Because the rule is
"airborne", the geofence must key on **airborne state**, not merely on crossing a border
— a balloon that lands inside the UK is still airborne-restricted while descending.

### 4.2 Amateur bands cannot carry a commercial product — VERIFIED

**Source:** Ofcom, *Amateur Radio Licence — Guidance for licensees* (2017), §2.2–2.4.
The underlying licence condition is clause 1(1): the radio equipment is to be used
"(a) for the purpose of self-training in radio communications… and (b) as a leisure
activity and **not for commercial purposes of any kind**."

Ofcom's interpretation, verbatim:

> "Amateur Radio is an activity pursued by individuals for personal (or 'hobby')
> purposes, with no commercial, financial or profit aspect to it. The UK Amateur Radio
> Licence does not, therefore, authorise the use of Amateur Radio for business purposes."

The ITU Radio Regulations definition of the amateur service requires operation "solely
with a personal aim and **without pecuniary interest**".

**Consequence:** WSPR and APRS cannot carry telemetry for a monetised product, and this is
not a grey area — it is the purpose clause of the licence. Commercial telemetry must go
over ISM or licensed links, which changes both the link budget and the ground-station
story. Note the interaction: ISM is what §4.1 restricts airborne. **The two constraints
together mean there is no cheap legal air-to-ground link over the UK at all**, which makes
the geofence-and-buffer architecture a requirement rather than an optimisation.

### 4.3 Interception — the line between legal and criminal — VERIFIED

**Source:** Wireless Telegraphy Act 2006, s.48, as amended by the Investigatory Powers Act
2016. <https://www.legislation.gov.uk/ukpga/2006/36/section/48>

> "A person commits an offence if, without lawful authority — (a) he uses wireless
> telegraphy apparatus **with intent to obtain information as to the contents, sender or
> addressee of a message** … of which neither he nor a person on whose behalf he is acting
> is an intended recipient, or (b) he discloses information as to the contents, sender or
> addressee of such a message."

Liable on summary conviction to a fine not exceeding level 5 on the standard scale.

**The offence has two limbs, and the first is about *content*.** Measuring aggregate
energy — noise floor, occupancy, GNSS C/N0 — does not obtain the contents, sender or
addressee of a message. **Demodulating or decoding third-party traffic does.** Since the
LR2021-SDR work (verified: 100 MHz–2.74 GHz, up to 800 ksps I/Q) makes decoding trivially
possible, this is a capability that must be deliberately withheld, not merely avoided by
a note in a document. A firmware build that ships a demodulator has changed the legal
character of the product.

Also note the second limb: *disclosure* is separately an offence. Selling a dataset
derived from intercepted content would be the disclosure offence even if capture were
argued to be incidental.

### 4.4 Light-balloon threshold is 4 kg, not 2 kg — the summary was WRONG

**Source:** Commission Implementing Regulation (EU) No 923/2012 (SERA), Annex, Appendix 2,
§1.1 and §2.2. <https://www.legislation.gov.uk/eur/2012/923/annex/appendix/2/division/1>

> "**light**: an unmanned free balloon which carries a payload of one or more packages
> with a **combined mass of less than 4 kg** …"

> "2.2 An unmanned free balloon, **other than a light balloon used exclusively for
> meteorological purposes** and operated in the manner prescribed by the competent
> authority, shall not be operated across the territory of another State without
> authorisation from the other State concerned."

And §2.1: "An unmanned free balloon shall not be operated without authorisation from the
State from which the launch is made."

**Two corrections to the earlier draft.** First, the threshold is **4 kg**, not the 2 kg
the AI summary claimed — a sub-20 g payload is light by a factor of 200, so the
cross-border exemption is available on mass grounds essentially unconditionally. Second,
and more important: **§2.1 requires authorisation from the launch state even for a light
meteorological balloon.** The exemption in §2.2 is only about crossing *another* State's
territory. There is no "no authorisation needed anywhere" reading.

**Why 4.4 is arguably the most commercially significant item in this document.** The
cross-border exemption is conditional on the balloon being "used exclusively for
meteorological purposes". A product whose primary revenue is RF interference monitoring,
or a data-escrow market, is not obviously "exclusively meteorological". The earlier draft
called the met framing "the lighter regulatory path"; that is true, but it is also a
**condition of use**, not a label. Building the business on an RF product while
describing the mission as meteorological is precisely the kind of mismatch that fails
when it is tested.

### 4.5 Engineering requirements that follow

`[MEASURED]` From §4.1–§4.2, the flight firmware needs:

1. **Airborne-state geofence**, keyed on barometric/GNSS altitude as well as position —
   not just a country polygon. ~20 kB of polygon table is the smaller half of this.
2. **Store-and-forward buffer** sized for the *transit duration*, not for a packet.
   Worst case is a long UK crossing; the buffer must hold derived metrics for it.
3. **A build without any demodulator**, and a way to prove it is absent — the same
   discipline as the board gates elsewhere in this repo: the claim must be checkable by
   something other than the author's assurance.
4. **TX off means TX off**, verifiable by the receiver: the mute must be confirmable from
   the ground, not merely intended in firmware.


---

## 5. Proposed business model: bounded-exclusivity measurement escrow

**Status:** proposal, for decision. Not yet built.
**Supersedes:** the earlier "sell suppression" framing in this document.

The operator's original idea was *"something like a mining pool, but rather than
aggregating hash rate, it aggregates data that people may want to pay for us not to
publish."* That instinct is right about the mechanism and wrong about the product, and
this section states the corrected model in enough detail to build from.

### 5.1 What is actually being sold

**Not secrecy. Priority.**

A subscriber buys a **time-bounded head start** on a defined region and time window. At
the end of the window the data publishes automatically, to everyone, for free. The
subscriber is buying the interval in which they know something the market does not.

This is the latency-embargo model already used by commercial Earth-observation and
weather-data operators, with one addition: the embargo is **cryptographically enforced
rather than promised**.

### 5.2 Why permanent suppression does not work

Recorded here because it is the reason for the change, not as an aside.

1. **No price floor.** The value of suppression is the buyer's fear. Fear collapses the
   moment the buyer understands that non-payment results in publication — which is often
   the status quo they were content with. A product whose worst case for the customer is
   "nothing changes" cannot be priced.
2. **Adverse selection.** The parties most motivated to suppress atmospheric or RF data
   are those with something to hide. That is a customer base that creates legal and
   reputational exposure — paying to bury evidence of jamming, pollution or an unsafe
   operation.
3. **A commitment proves existence, not truth.** A hash proves a record existed at time T.
   It does not prove the sensor was calibrated or that the balloon was where it claimed.
4. **It conflicts with the only regulatory path this platform has.** §4.4: the cross-border
   exemption requires the balloon be "used exclusively for meteorological purposes".
   Selling suppression of a safety signal sits badly with that claim, and the mismatch is
   exactly what fails under scrutiny.

Bounded exclusivity removes all four. There is a price (a head start has a computable
value), no adverse selection (everyone eventually gets the data), no truth claim beyond
provenance, and publishing remains the default.

### 5.3 The mechanism

**Per flight epoch:**

1. The payload signs each observation (Ed25519 or ECDSA-P256, 64 B).
   `[MEASURED]` at 464 B/record + 64 B signature, 2400 records over 40 h = **1.27 MB**,
   which is 16% of an 8 MB budget. Per-record signing fits.
2. At the end of each epoch the payload publishes a **Merkle root** over that epoch's
   records, plus the record count and the epoch's region cell. Root only — no contents.
3. The root goes into a **public append-only log** with a timestamp. From that moment the
   dataset's existence, size and integrity are publicly verifiable and cannot be
   retroactively denied or altered. This is the part that makes the pool trustworthy to a
   buyer *and* to the public simultaneously.
4. The epoch's symmetric content key is **Shamir-split `k`-of-`n`** across independent
   pool operators. No single party — including the founder — can open the data early or
   suppress it.
5. A subscriber commissions a window and receives the shares needed to decrypt
   **at the end of the embargo**, or earlier only if the threshold agrees.
6. **Publication is the default and requires no action.** At embargo expiry, shares are
   released permissionlessly and the data is public. Non-payment costs the buyer nothing
   except the head start they did not buy.

The critical property: **suppression requires positive cooperation from a threshold of
independent parties; publication requires none.** That asymmetry is what removes the
adverse selection, and it is the whole design.

### 5.4 The pool: who contributes and who is paid

This half of the original idea survives intact and is the commercially important part.

- Participants contribute balloons and are paid **pro-rata on verified flight-hours ×
  data quality**, not on secrecy sales.
- A signed flight log makes contribution auditable **without revealing content** — the
  same commitment scheme as §5.3, so pool accounting and product audit are one artefact.
- This is how a solo operator reaches sellable scale: one balloon is a novelty, a fleet is
  a dataset, and a pool is a fleet without owning it.

Reward weight should be a published formula. An unpublished split is a reason not to join.

### 5.5 Unit economics — and what they say about the sequence

`[MEASURED]` One flight yields **1.11 MB** of derived metrics (464 B/record, 1/min, 40 h).

`[ASSUMED — must be replaced with real quotes]` balloon EUR 60, launch EUR 40, 30% loss
rate → **EUR 143 per flight that returns usable data**.

| subscribers × price | gross/month | flights/month funded |
|---|---|---|
| 10 × EUR 250 | 2 500 | 17.5 |
| 30 × EUR 600 | 18 000 | 126 |
| 60 × EUR 600 | 36 000 | 252 |

**This table is the most useful thing in the document, and its message is the opposite of
the obvious one.** At EUR 18 000/month the pool could fund 126 flights a month. A single
operator launching 100 balloons in a year manages ~8/month.

**The binding constraint is launch capacity, not data price.** Which means:

- A subscription feed cannot be the first product, because there is not enough flight
  volume to make a feed worth subscribing to.
- The first product must be **sellable from a handful of flights** — a commissioned
  campaign or a validation report, which is what §3.3 (NTN link testing) already is.
- The pool and the escrow marketplace become relevant only once flight volume exists,
  and flight volume is what the *first* revenue has to buy.

So the escrow model is correct and is **stage 3, not stage 1**. Stating that plainly is more
useful than presenting it as the opening move.

### 5.6 What must be built, in order

1. **Signed-observation firmware** with per-record signatures. Needed for pool
   accounting *and* escrow; without it neither is auditable. `[MEASURED]` 1.27 MB/flight.
2. **Merkle root publication** to an append-only log. Small; no blockchain required.
3. **Reward ledger** from verified flight-hours, with a published formula.
4. **Threshold key custody** — Shamir split across at least three independent operators,
   with a documented release procedure. This is operational trust, not code, and it is the
   part most likely to be underestimated.
5. **The exclusivity marketplace** — last, and only after 1–4 run without the marketplace
   existing.

### 5.7 Honest risks

1. **Is there demand for a head start on this data at all?** The measured telemetry budget
   supports GNSS C/N0 and wind, not spectrum capture. Whether anyone pays for a 14-day
   head start on *that* is a hypothesis, not a finding. The pilot in §3.3 tests it cheaply.
2. **Threshold custody needs at least three parties willing to hold shares** for a
   one-person project. If they cannot be found, the model degrades to "trust the founder",
   which restores the adverse-selection problem it was designed to remove.
3. **The met-exemption conflict is unresolved.** §4.4 conditions the cross-border exemption
   on exclusive meteorological use. An escrow marketplace selling RF windows is a stretch
   for that description. This needs a decision, not a footnote.
4. **Nothing here has been discussed with a potential buyer.** Every price in §5.5 is
   assumed. The document should not be read as evidence of a market.

---
## 6. Recommended sequence

Ranked by (evidence of demand) ÷ (engineering still needed):

The sequence is driven by the finding in §5.5: **the binding constraint is launch
capacity, not data price.** A subscription product needs flight volume that does not exist
yet, so a feed cannot be the first thing sold.

1. **NTN / satellite link testing pilots (§3.3).** Sellable from a handful of flights —
   which is exactly what is available. No new hardware, uses launches already happening,
   delivers a report rather than an uptime promise. This is stage 1 because it is the only
   product that works at *current* flight volume.
2. **Grant applications (§3.7)** targeting GNSS-interference monitoring. Non-dilutive,
   needs no customer, and funds the fleet that everything after this needs. Run in
   parallel with 1, not after it.
3. **Signed-observation firmware (§5.6.1)** — build it now even though the marketplace is
   far off, because every flight without signatures is data that cannot later enter the
   pool or be sold with provenance.
4. **GNSS C/N0 + wind dataset** as delayed-open / real-time-paid (§3.6), once there are
   enough flights that a feed is worth subscribing to.
5. **Escrow pool and exclusivity marketplace (§5)**, last. Stage 3 by construction, not by
   preference.

Do **not** pursue: raw I/Q spectrum products, FLRC imaging, or IoT muling — all blocked
by mass, energy, or airtime economics as measured in §2.

---

## 7. Open questions

1. **Is the mission meteorological or commercial?** §4.4 — this decides the regulatory
   path and should be settled before firmware, not after.
2. **Which link carries the product?** Long-range LR-FHSS can only carry summaries;
   FLRC needs gateways. The gateway-density dependency may make the dataset unsellable
   until the base-station problem is solved — which is a hardware dependency on §3.
3. **Does the operator want to run a pool at all?** It requires being trusted by
   strangers and running multi-party key management. That is a different business from
   building boards.
4. **Calibration path for temperature/humidity.** Without a radiation-shield model the
   weather product is limited to wind and pressure. Is that enough for the AI-training
   market, or is a shield needed (mass cost)?
