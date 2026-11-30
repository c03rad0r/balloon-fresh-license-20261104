# Legal footing for a commercially-operated pico balloon fleet crossing UK airspace

> **STATUS: SOURCED WORKING NOTES — NOT LEGAL ADVICE.**
> Every claim below is anchored to a primary instrument fetched on the access date named in the
> method line. Nothing here is a substitute for a specialist; §6 says exactly which questions to
> put to one.

**Date:** 2026-11-30 · **Access date for every URL: 2026-11-30**
**Lens:** what the law actually says, for a **German-launched**, commercially-operated, sub-20 g
free balloon that may drift over the UK and other states.
**Supersedes:** the `[UNVERIFIED]` legal section of `docs/MONETISATION-STRATEGIES.md` (PR #641).

**Marker convention.** `[V]` = verified against the primary instrument, quoted. `[D]` = derived from
a verified instrument by arithmetic or cross-reference, with the working shown. `[UNVERIFIED]` =
could not be confirmed against a primary source; do not rely on it.

---

## 0. What the sources actually decide

1. **[V] The UK airborne radio rule is a *regulation*, not a convention — and it is broader than
   "ISM bands".** The Wireless Telegraphy (Exemption) Regulations 2021, reg. 4, conditions the whole
   licence exemption on two things: no undue interference, **and** *"in cases where the interface
   requirement does not state that airborne use is permitted, use is not airborne."* So the default
   is **no airborne use of any licence-exempt SRD**, and permission must be found in IR 2030 for the
   specific row. Ofcom's own wording: *"SRDs are not permitted to be used airborne, unless otherwise
   stated in IR 2030."*
2. **[V] The aviation exemption is narrower than the pasted summary claimed, and it protects the
   *overflown* State only.** SERA Appendix 2 §2.1: *"An unmanned free balloon shall not be operated
   **without authorisation from the State from which the launch is made**."* §2.2 exempts *"a light
   balloon used exclusively for meteorological purposes"* from the permission of **another State
   whose territory is crossed** — not from the launch State's authorisation. **The exemption cannot
   help a German launch.** Germany requires a permit with no mass de-minimis.
3. **[V] "Under 20 g" buys nothing in the aviation rules.** The class threshold counts **payload
   mass**: light = payload under **4 kg**. There is no 20 g, 100 g or 500 g payload threshold. A 20 g
   payload is light by a factor of 200. Every saving below 4 kg is engineering, not law.
4. **[V] The 230 N figure the pasted summary did not mention is a *heavy*-balloon criterion**, and
   at our scale irrelevant — but it is the one mass-adjacent number that could surprise you if the
   payload is packaged oddly: a package of **2 kg or more** with area density **> 13 g/cm²** is
   reclassified heavy. Our payload is grams.
5. **[D] The commercial framing is what costs you the exemption, and it is the only lever that
   does.** §2.2's exemption attaches to *"a light balloon used **exclusively for meteorological
   purposes**"*. Declare a different mission and the exemption is gone for every overflown State.
   This is not a marketing choice; it is the operative condition.
6. **[V] Recording is not the risk; *intercepting* is.** WTA 2006 s.48(1) offences require *intent to
   obtain information as to the contents, sender or addressee of a message* of which you are not an
   intended recipient. **Energy/occupancy measurement carries no such intent** and is outside s.48.
   Decoding payloads is squarely inside it.

---

## 1. Method

The claim under test came from a pasted AI summary which had flagged its own legal section as
unverified. I did not accept any of it. For each rule I fetched the primary instrument:

| rule | instrument | URL | quote used |
|---|---|---|---|
| airborne SRD ban | The Wireless Telegraphy (Exemption) Regulations 2021, reg. 4 | legislation.gov.uk/uksi/2021/493/regulation/4 | §2 below |
| Ofcom's own statement | Ofcom, *Short-range devices* (last updated 4 June 2026) | ofcom.org.uk/spectrum/radio-equipment/short-range-devices | §2 |
| balloon classification + overflight | UK SERA (Reg. (EU) 923/2012), Annex I Appendix 2 | regulatorylibrary.caa.co.uk/923-2012-pdf/PDF.pdf (CAA, Aug 2024 ed.) | §3 |
| interception offence | Wireless Telegraphy Act 2006, s.48 | legislation.gov.uk/ukpga/2006/36/section/48 | §5 |

The SERA PDF was fetched with `curl` and parsed with `pdftotext -layout`; Appendix 2 begins at line
9951 of the extracted text. Quotes are verbatim from that extraction.

---

## 2. UK radio: licence-exempt SRDs may not be airborne

**Reg. 4 of SI 2021/493 [V]:**

> "The establishment, installation and use of wireless telegraphy stations and wireless telegraphy
> apparatus complying with an interface requirement which forms part of the publication **'IR 2030
> – UK Interface Requirement 2030, Licence Exempt Short Range Devices (SRDs)', published by OFCOM in
> April 2026**, is exempt from the provisions of section 8(1) of the Act, if— (a) it does not cause or
> contribute to any undue interference to any wireless telegraphy; and **(b) in cases where the
> interface requirement does not state that airborne use is permitted, use is not airborne.**"

**Ofcom, SRD page [V]:** *"A short-range device (SRD) is a general term applied to various radio
devices designed to operate usually on a licence-exempt basis, over short range and at low power
levels. **SRDs are not permitted to be used airborne, unless otherwise stated in Interface
Requirement 2030 (IR2030)** and are only permitted to operate on a non-protected/non-interference
basis."*

**What this means operationally [D]:**

- The permission is **row-specific**. It is not enough that 433.92 MHz or 2.4 GHz has an SRD row;
  the row must *state that airborne use is permitted*. Our 433 MHz and 2.4 GHz telemetry rows are
  not airborne-permitted rows, so transmitting over UK territory is outside the exemption.
- Transmitting without the exemption means transmitting **without a licence**, which is an offence
  under the WTA 2006 — Ofcom's model-control page quotes *"fines of up to £5000 and/or six months'
  imprisonment"* for unauthorised use [V, same page family].
- **The geofence is therefore load-bearing, not a courtesy.** It must cover UK territory **and**
  territorial waters if the flight could transmit from them.
- **Recording while muted is not covered by reg. 4 at all** — reg. 4 governs *establishment,
  installation and use* of radio apparatus; a passive logger that is not transmitting does not need
  the exemption for its transmissions. [D — the instrument is silent on passive logging, which is
  the correct reading: it regulates transmission, not the possession of data.]

**UNVERIFIED:** whether IR 2030's own tables contain *any* airborne-permitted row that a sub-GHz or
2.4 GHz LoRa/FLRC telemetry device could rely on. I did not read the full IR 2030 PDF table by table.
It is 921 KB of rows and the answer is specific to the exact band and power. **This is the single
most valuable thing to check before the first commercial flight, because if such a row exists the
whole mute-over-UK design becomes unnecessary over the UK too.**

---

## 3. Aviation: what SERA actually grants, and to whom

**Appendix 2 §1.1 (classification) [V]:**

> "(a) **light**: an unmanned free balloon which carries a payload of one or more packages with a
> combined mass of **less than 4 kg** …"

**Appendix 2 §2.1 [V]:**

> "An unmanned free balloon shall not be operated **without authorisation from the State from which
> the launch is made**."

**Appendix 2 §2.2 [V]:**

> "An unmanned free balloon, **other than a light balloon used exclusively for meteorological
> purposes** and operated in the manner prescribed by the competent authority, shall not be operated
> across the territory of another State without authorisation from the other State concerned."

**Three findings from those three sentences [D]:**

1. **Every launch needs authority from the launch State, with no mass exception.** For a German
   launch that is LuftVO § 20 Abs. 1 Nr. 6 with no de-minimis — the same conclusion the repo's
   German bank already records. Sub-20 g changes nothing.
2. **The meteorological exemption is an *overflight* exemption.** It relieves you of *other* States'
   authorisation. It cannot cure a missing launch-State permit. The pasted summary read it as a
   general relief; it is not.
3. **It is conditional on purpose AND on manner**: *"used exclusively for meteorological purposes
   **and** operated in the manner prescribed by the competent authority."* Both limbs. A balloon
   that also happens to collect commercial RF data is not "exclusively" meteorological unless the
   declared mission and the prescribed manner still describe what it does.

**§3 applies to heavy balloons only [V]** — flight-termination redundancy, radar reflectors,
transponders, lighting. At light class none of §3 binds. **Do not quote §3.3's two-termination-device
requirement at a light balloon; it does not apply.** (The pasted summary did not make this error, but
it is the most common one in hobbyist reading of Part 101-alikes.)

**230 N, §1.1(c)(4) [V]:** a payload suspension requiring **≥ 230 N** to separate makes a balloon
*heavy*. Irrelevant at gram scale, recorded so nobody re-derives it.

---

## 4. The consequence for the business model

This is the part that changes the plan rather than describing it.

- **[D] "Frame it as meteorological" is not a marketing trick, and it is not free.** It is the
  operative condition of §2.2. If the business is *"we sell RF-interference intelligence"*, that is
  the declared purpose, and the exemption does not describe the mission.
- **[D] The compatible structure is: meteorological mission, commercial derivative.** Fly and
  declare an atmospheric observation mission; sell products derived from *that* mission's data
  (wind, pressure, GNSS C/N0, link telemetry). Do not fly a separate mission whose purpose is the
  commercial product.
- **[D] The measurement-escrow model (§ the business model doc) is compatible with this**, because
  it sells *timing* of meteorological observations, not a different mission. That is a genuine
  advantage of the escrow design over "sell jamming maps": the product is a publication schedule for
  meteorological data, which keeps the §2.2 description true.
- **[D] Suppression-as-a-product would break it directly.** Selling permanent secrecy over
  interference data is (a) a non-meteorological purpose and (b) suppressing a safety signal while
  claiming the meteorological exemption. Two independent reasons the escrow/bounded-exclusivity
  version is the only one that survives.

---

## 5. Recording vs intercepting (WTA 2006 s.48)

**s.48(1) [V]:**

> "A person commits an offence if, without lawful authority — (a) he uses wireless telegraphy
> apparatus **with intent to obtain information as to the contents, sender or addressee of a
> message** … of which neither he nor a person on whose behalf he is acting is an intended
> recipient, or (b) he discloses information as to the contents, sender or addressee of such a
> message."

**What this permits [D]:** the offence turns on **intent to obtain the contents/sender/addressee**.
Measuring **occupancy, energy, noise floor, channel busy-time, or GNSS C/N0** is not obtaining the
contents of a message and is outside s.48. A derived-metrics dataset (which is what the 8 MB budget
supports anyway — see the telemetry budget) sits comfortably outside it.

**What this forbids [D]:** demodulating and storing payload contents — P25 voice, pager text,
utility telemetry. The `lr2021-sdr` project demonstrates exactly these capabilities (P25 Phase 1
voice decode, BLE advertising, pager), so the *hardware* can reach the forbidden side easily. The
line is intent and content, not capability.

**Also note [D]:** s.48(2) makes *disclosure* a separate offence even where the obtaining was
lawful. So publishing decoded content is its own exposure, independent of how it was captured.

---

## 6. What needs a human specialist, and what to ask

`UNVERIFIED — ask a specialist`. These are the questions no amount of document reading settles:

1. **Does IR 2030 contain an airborne-permitted row** usable by a sub-GHz or 2.4 GHz LoRa/FLRC
   telemetry device? (If yes, the UK mute design is unnecessary over the UK.)
2. **Is a German-launched balloon's drift over the UK "operation across the territory of another
   State"** under §2.2 in the CAA's practical interpretation, and does the CAA accept a
   meteorological-declared light balloon under §2.2 without notification?
3. **Does "exclusively for meteorological purposes"** survive a commercial derivative product, in
   the view of the competent authority — or does any commercialisation defeat it?
4. **What does "operated in the manner prescribed by the competent authority"** require in practice
   for a light balloon (notification? tracking? nothing?)? The instrument does not say; the
   authority does.
5. **German side:** whether a paid data product changes the LuftVO § 20 permit assessment, and
   whether the Land authority treats commercial operation differently from a hobby flight.

**Ask these in writing, from your own mailbox, to the CAA (reglibrary@caa.co.uk is the library, not
the policy desk — use the enquiries route) and to the zuständige Luftfahrtbehörde des Landes.** Keep
the replies; they are the defensible record, and item 2 in particular is the difference between a
compliant flight and an unauthorised one.

---

## 7. Sources

Grouped by tier, all accessed **2026-11-30**.

**Primary instruments**
- The Wireless Telegraphy (Exemption) Regulations 2021, SI 2021/493, reg. 4 —
  `https://www.legislation.gov.uk/uksi/2021/493/regulation/4`. Page header confirms no outstanding
  effects for that section on the access date.
- Wireless Telegraphy Act 2006, s.48 —
  `https://www.legislation.gov.uk/ukpga/2006/36/section/48`.
- UK Regulation (EU) No 923/2012 (UK SERA), Annex I Appendix 2 — CAA published edition, August 2024,
  `https://regulatorylibrary.caa.co.uk/923-2012-pdf/PDF.pdf`. Appendix 2 extracted at p. 227f.
- CAA regulatory library, SERA.3140 —
  `https://regulatorylibrary.caa.co.uk/923-2012/Content/Regs/00720_SERA3140_Unmanned_free_balloons.htm`.

**Official guidance (administrator's own words)**
- Ofcom, *Short-range devices*, published 20 July 2010, **last updated 4 June 2026** —
  `https://www.ofcom.org.uk/spectrum/radio-equipment/short-range-devices`.
- Ofcom, *Radio-controlled models* (for the offence-and-penalty wording) —
  `https://www.ofcom.org.uk/spectrum/radio-equipment/Radio-controlled-models`.

**Not fetched / not relied on**
- IR 2030 full PDF (921 KB) — referenced by reg. 4 but **not read row by row**; see §6 item 1.
- Any EU/DW or German instrument **not** re-derived here; the German position is carried from the
  repo's own bank (`german-aviation-and-radio-law-sources.md`, which records LuftVO § 20 Abs. 1
  Nr. 6 with no mass de-minimis and cites the Land authorities' "**immer**" wording).

---

## 8. Differences from the pasted AI summary

Recorded because the summary was persuasive and wrong in ways that would have cost real money.

| summary claim | what the instrument says |
|---|---|
| "light-balloon exemption covers cross-border transit" | **Partially.** It exempts the *overflown* State's permission (§2.2) — never the launch State's (§2.1). |
| implies sub-20 g gives regulatory advantage | **No aviation effect.** Light class is **< 4 kg payload**. 20 g is light by 200×; nothing changes. |
| "UK ISM ban" as a general ISM statement | **Broader and more precise:** reg. 4(b) bans airborne use of **any** licence-exempt SRD unless the IR row *states* airborne use is permitted. |
| passive logging "allowed" | **Correct in effect, wrong in reasoning.** Reg. 4 regulates transmission, not data logging; s.48 regulates interception of *message contents*, not energy measurement. |
| (omitted) purpose condition | **Decisive:** §2.2 requires "used **exclusively** for meteorological purposes **and** operated in the manner prescribed". Commercialisation can defeat it. |
| (omitted) penalty | Unauthorised use: up to **£5,000 and/or six months** (Ofcom's own wording). |

---

## 9. Reproduce

```bash
# reg. 4 of the exemption regulations
curl -sL https://www.legislation.gov.uk/uksi/2021/493/regulation/4 | sed 's/<[^>]*>//g' | grep -A2 'airborne'

# SERA Appendix 2
curl -sL -A 'Mozilla/5.0' https://regulatorylibrary.caa.co.uk/923-2012-pdf/PDF.pdf -o /tmp/sera.pdf
pdftotext -layout /tmp/sera.pdf /tmp/sera.txt
sed -n '9951,10040p' /tmp/sera.txt
```
