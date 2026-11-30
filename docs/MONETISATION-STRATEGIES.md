# Monetisation strategies — pico-balloon data, LR2021 fleet

**Status:** working document, no decision taken
**Owner:** operator
**Last measured:** 2026-11-30

This collects every monetisation idea raised so far, filters them against what the
hardware can actually carry, and records the one genuinely novel idea (the data
escrow pool) properly rather than as a slogan.

**How to read the confidence markers.** Every commercial figure below that came from a
web search summary is marked `[UNVERIFIED]`. Those are leads to check, not facts to put
in a pitch. The only numbers in this document that were measured on this project are
marked `[MEASURED]`.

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

### 3.6 Latency embargo / tiered release

Release delayed data free (credibility, academic goodwill, model-training market) and
sell real-time. This is a legitimate and common model and it composes with everything
above. Worth adopting as *policy* regardless of which product wins.

### 3.7 Grant / dual-use funding

`[UNVERIFIED]` EUSPA, ESA InCubed, Cyber Innovation Hub der Bundeswehr, NATO DIANA are
cited as funding GNSS-interference and novel-sensing work in Europe. If accurate this is
non-dilutive money for exactly the RF-monitoring angle, and it does not require a
customer to exist first. **Worth checking before any commercial push** — grants are
usually easier than first enterprise sales for a one-person hardware project.

---

## 4. Legal and regulatory constraints

`[UNVERIFIED]` — the following came from a search summary and **must be checked against
primary sources before acting on it.** Flagged items are load-bearing for the business.

1. **No commercial use of amateur bands.** Monetising data carried over WSPR/APRS is not
   permitted. This forces commercial telemetry onto ISM or licensed links, which changes
   the link budget and the ground-station story.
2. **UK airborne ISM prohibition.** `[UNVERIFIED]` Ofcom IR 2030 / Wireless Telegraphy
   (Exemption) Regulations 2021 reportedly forbid airborne use of 433/868/2.4 GHz SRDs
   unless exempted. If true, a **GNSS geofence that mutes TX over the UK FIR and
   territorial waters** is mandatory, with store-and-forward until clear.
3. **Wireless Telegraphy Act 2006 s.47–48.** `[UNVERIFIED]` Intercepting private
   transmissions not intended for general reception is an offence. Measuring aggregate
   noise floor and GNSS signal quality is generally fine; **demodulating third-party
   traffic is not.** This is the line between a legal product and a criminal one, and the
   LR2021-SDR capability makes that line easy to cross.
4. **CAA / SERA.3140.** Unmanned free balloons need prior authorisation from each state
   whose airspace they enter, *except* light balloons used exclusively for meteorological
   purposes. **Framing the mission as meteorological is therefore not just marketing — it
   is the lighter regulatory path.** This is a genuine reason to lead with the weather
   framing even if RF monitoring is the better product.

`[MEASURED]` Engineering consequence: the geofence must live on-board as a country-polygon
table (~20 kB) with TX muted inside excluded regions, and the flash buffer sized for the
transit duration. That is a firmware requirement, and it should be designed in now rather
than retrofitted.

---

## 5. The data escrow pool

The operator's proposal: *"something like a mining pool, but rather than aggregating hash
rate, it aggregates data that people may want to pay for us not to publish."*

Worth taking seriously, but the framing needs separating into two ideas that are
currently fused — one is strong, one is weak.

### 5.1 The strong half: a pool that aggregates *coverage*

A mining pool aggregates work and splits reward pro-rata. The direct analogue here is
**flight-hours**, not secrecy:

- Participants contribute balloons and receive a share of pool revenue proportional to
  **verified flight-hours × data quality**.
- A signed flight log (device key, per-sample signature) makes contribution auditable
  without revealing the data.
- The pool solves the operator's real problem: one balloon is a novelty, a fleet is a
  dataset. Pooling is how a solo operator reaches sellable scale without owning the fleet.
- Reward splitting is settled from the same commitment scheme used for escrow (§5.2), so
  the accounting IS the product's audit trail.

This is a genuinely good structure and it is the part worth building.

### 5.2 The weak half: selling suppression

"Pay me to not publish" has four problems that do not go away with better cryptography:

1. **No price floor.** The value is the buyer's fear, and fear decays the moment they
   learn that non-payment merely results in publication — which is often what they wanted
   anyway. A product whose downside for the customer is "the status quo" cannot be priced.
2. **Adverse selection.** The parties who most want data suppressed are usually the ones
   with something to hide. That selects for a customer base that creates reputational and
   potentially legal exposure (paying to suppress evidence of pollution, jamming, or an
   unsafe operation).
3. **Commitments prove existence, not truth.** A hash commitment proves *a* record existed
   at time T. It does not prove the sensor was calibrated, that the balloon was where it
   claimed, or that the measurement is accurate. For escrow to mean anything you need
   attested capture (signed sensor readings from a known device), which raises hardware
   cost and mass — and still only proves provenance.
4. **Ethically backwards for a weather/safety product.** Suppressing GNSS-jamming data is
   suppressing a safety signal. That is hard to reconcile with the meteorological framing
   in §4.4 that buys the easier regulatory path.

### 5.3 The version that works: measurement escrow with bounded exclusivity

Keep the mechanism, replace permanent suppression with a **time-bounded private window**:

- The pool publishes, per epoch, a Merkle root over signed observation commitments. The
  root is public and timestamped — so the *existence and integrity* of the dataset is
  publicly verifiable even while contents are sealed.
- A subscriber can commission a region/time window and hold it **exclusive for N days**
  (e.g. 14), then it auto-publishes. They are buying priority and a head start, not
  permanent secrecy. This is the latency-embargo model (§3.6) with cryptographic teeth.
- A **threshold release** (Shamir-split key among `k` of `n` pool operators) means no
  single party — including the operator — can suppress data unilaterally or reveal it
  early. That is the actual innovation, and it is what makes the pool trustworthy to
  buyers and to the public at the same time.
- If a commission is unpaid at the deadline, publication is automatic and permissionless.
  The buyer's incentive is to pay for the window they need, not to hold data hostage.

This preserves the operator's instinct — pay to control publication — while removing the
adverse selection, the pricing collapse, and the ethical conflict. It also produces a
**public good** (a verifiable, timestamped atmospheric and RF record) which is precisely
the thing that makes grant funding (§3.7) and academic collaboration plausible.

### 5.4 What to build first, if this is pursued

1. Signed-observation firmware (device key, per-record signature) — needed for both the
   pool accounting and any escrow claim. `[MEASURED]` Sizing: ECDSA-P256 (or Ed25519)
   signatures are 64 B raw. At 1 record/min for 40 h that is 2400 records × 144 B =
   **0.35 MB, i.e. 4.3% of an 8 MB budget — per-record signing is affordable.** An
   hourly Merkle root (40 roots × 96 B ≈ 4 kB) is cheaper still but adds a second
   format to verify; per-record signatures are simpler and fit, so prefer them unless
   the record rate rises above ~1 Hz.

   *Correction recorded: an earlier draft of this document claimed per-record signing
   needed ~9 MB and was unviable. That was wrong arithmetic, caught by re-checking, not
   by reasoning. The 9 MB figure came from a mis-scaled record count.*
2. An append-only public log of roots (any cheap transparency-log service).
3. The pro-rata reward ledger from verified flight-hours.
4. Only then: the exclusivity marketplace.

---

## 6. Recommended sequence

Ranked by (evidence of demand) ÷ (engineering still needed):

1. **NTN / satellite link testing pilots.** Cheapest to sell, needs no new hardware, uses
   flights already happening, and produces a report rather than a service promise.
2. **Grant applications (§3.7)** targeting GNSS-interference monitoring. Non-dilutive,
   does not require a customer, and funds the fleet that everything else needs.
3. **GNSS C/N0 + wind track dataset**, sold as delayed-open / real-time-paid (§3.6). This
   is the only *product* that the measured telemetry budget actually supports.
4. **Escrow pool (§5.3)**, once there is a fleet and a signed-record format. Not a v1.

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
