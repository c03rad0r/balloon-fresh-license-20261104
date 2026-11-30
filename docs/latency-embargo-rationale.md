# Why the latency embargo — the reasoning, and the evidence behind each claim

> **STATUS: DESIGN RATIONALE — supports `docs/business-model-measurement-escrow.md`.**
> Not a decision record; the window parameter is flagged for re-decision in §4.
> **Access date for every URL: 2026-11-30.**

**Date:** 2026-11-30
**Purpose:** record *why* the business is built on a latency embargo rather than on selling
suppression, and put a primary source behind every precedent. Operator instruction:
*"lets do that and lets explain the reasoning in our business model documentation."*

---

## 0. The one-paragraph version

Selling silence has no price floor, invites adverse selection, and destroys the only durable asset
(the dataset's completeness). Selling **time** does not have those properties, because time is
**finite by construction** — the public copy is contractually guaranteed to arrive, so the buyer is
purchasing an advantage that decays, not a permanent hole in the record. The mechanism is not novel:
it is how commercial Earth-observation and commercial weather data have been sold for years, and
**one of those transactions is documented in a US government procurement notice** (§2). That is the
reason to trust the model: it is not our invention, it is a priced precedent.

**And the evidence forced one change**: the 14-day window in the model document is **7× longer than
any documented precedent**. §4 says why that was wrong and what it should be.

---

## 1. The reasoning, step by step

The operator's original idea was to publish data and sell the *option not to publish*. The reasons
that fails are worth recording precisely, because "it felt wrong" is not an argument.

### 1.1 There is no price floor

If you publish and nobody pays you to stop, **the outcome is publication** — which for most data is
the status quo the buyer was already living with at zero cost. A buyer therefore has no reason to
bid above "nothing", and there is no mechanism to make the price rise. Compare: a head start has a
floor, because the alternative (waiting) has a **known, finite** cost to the buyer.

### 1.2 Adverse selection

The population that most wants suppression is not the population you want as customers. A jamming
map buyer who wants it unpublished is, by construction, someone whose operations are affected by
public knowledge of that jamming. You cannot build a customer list from that without also building
a list of people doing something they'd rather conceal — which is intelligence work, not sales.

### 1.3 Commitments prove existence, not truth

A cryptographic commitment proves *"this was the value at time T"*. It does not prove *"this value is
correct"*. Suppression sells the commitment as if it were the measurement, and a buyer who discovers
the distinction late has bought nothing. **A head start has the same weakness, but it does not
depend on the buyer trusting the commitment** — they can verify the data themselves as soon as they
receive it.

### 1.4 It is legally indistinguishable from extortion

Linking a lawful act (publication) to a payment is the operative element of *Erpressung* (StGB §253)
and of blackmail under the Theft Act 1968 s.21. The lawfulness of the data is not the question. This
is recorded in `docs/analysis/legal-uk-airspace-radio.md` and is independent of the commercial
argument — either alone is sufficient.

### 1.5 It destroys the resale

A publisher with a demonstrated willingness to suppress cannot later sell a "complete, unbiased"
record. Suppression is a one-off sale that consumes the recurring asset. **The embargo is the
opposite: each window expires and the record grows more complete, so the asset appreciates.**

### 1.6 It collides with the meteorological exemption

SERA Appendix 2 §2.2's overflight exemption requires a light balloon *"used **exclusively** for
meteorological purposes **and** operated in the manner prescribed"*. Selling permanent secrecy over
interference data is (a) a different declared purpose and (b) suppression of a safety signal while
claiming the met exemption. Selling a publication *schedule* for meteorological observations keeps
the description true. **This is the decisive argument for our specific situation**, and it is the
one that is unique to this project rather than generic business advice.

---

## 2. The precedents — verified, and one correction to what I told you

I previously wrote that this is *"what Spire/WindBorne/Planet do"*. That was **unsourced**, and on
checking, **two of the three are right and one is wrong**. Recorded rather than quietly fixed.

### 2.1 Spire / NOAA — documented tiered latency, in a government procurement notice ✅

**Source:** US Office of Space Commerce, *NOAA Awards Third Delivery Order for Commercial Radio
Occultation Data*, 13 Aug 2021 —
`https://space.commerce.gov/noaa-awards-third-delivery-order-for-commercial-radio-occultation-data/`
[accessed 2026-11-30]

> "The near real-time RO data will be available to U.S. Government agencies. While previous DOs
> have limited the data sharing until **24 hours after receipt**, DO-3 will add near real-time
> sharing with National Meteorological and Hydrological services, World Meteorological Organization
> (WMO)-designated meteorological centers, and members of the Coordination Group for Meteorological
> Satellites. **Data will be publicly available to other users after 24 hours.**"

**This is the model, in a primary source.** Three tiers — government near-real-time, met agencies
near-real-time, everyone else **+24 h** — sold as a data-as-a-service contract.

**And a detail worth more than the headline:** DO-3 **shortened** the exclusivity for the
professional tier (previously "limited until 24 hours" → now near-real-time to WMO centres). As the
buyer relationship matured, the *paid* advantage shrank and the public tier stayed fixed. **A latency
embargo is not a one-way ratchet toward secrecy; it can relax.**

### 2.2 WindBorne — 48 h, and an explicit admission of the cost ✅

**Source:** WIRED / Inside Climate News, *Private Companies Are Now Gathering Weather Data for
NOAA*, 9 Aug 2025 —
`https://www.wired.com/story/private-companies-step-up-to-gather-weather-data-for-noaa-as-staffing-cuts-hobble-agency-forecasting/`
[accessed 2026-11-30]

> "And while its data is now free and open to the public, as the company expands, **it wants to hold
> back some of the information it gathers for 48 hours so that it can sell it to private buyers**,
> Dean said. **That data would no longer be useful to other forecasters.**"

**Read that last sentence again — it is the most important line in this document.** The CEO of the
company doing this says, on the record, that a **48-hour** delay is enough to make the data
**useless to other forecasters**. He accepts that trade explicitly: it is the price of a private
revenue stream.

### 2.3 Planet — I was wrong ❌

I listed Planet as doing this. **Planet's delays are not a commercial latency tier.** They were
imposed under government request during a conflict, escalating 96 h → 14 days → indefinite
withholding, and they are a *restriction*, not a product. Citing them as a business-model precedent
would be citing a censorship event as a pricing strategy.

Verified from the reporting: the 96-hour delay was described by Planet as *"in response to the
conflict in the Middle East"* with *"authorized government users who maintain immediate access for
mission-critical operations"* — i.e. the opposite of a market tier: access granted by status, not
purchased.

**Correction recorded: "Spire/WindBorne/Planet do this" → "Spire and WindBorne do this; Planet's
delays are conflict-driven restrictions and are not evidence for the model."**

### 2.4 Where the model goes too far

The same WIRED piece records a 2020 NOAA contract that *"constrained NOAA from publicly releasing
the forecasts for **five years**, drawing criticism from hurricane specialists and private
forecasters."* **That is the failure mode at the far end of this spectrum** — and it is why the
window must be a protocol constant (see the model document §4), not a negotiable term.

---

## 3. So why does the embargo survive where suppression fails?

Two structural properties do the work:

1. **The public copy is guaranteed by construction.** `release_after` is committed before the sale.
   The buyer is not buying absence; they are buying position. There is no state of the world in
   which the data is lost.
2. **The advantage decays, so it can be priced.** Waiting has a cost the buyer can compute
   (a 1–6 h assimilation cycle). That gives a real bid-ask spread. "Never publishing" has no
   computable alternative, which is why it has no price.

**And the honest cost, which must be stated in the same breath:** per §2.2, the delay *does* destroy
the data's operational value for everyone else. The embargo buys revenue at the expense of the
public good. That is a real trade, not a free lunch, and it is the reason a **short** window matters
more than the model document assumed.

---

## 4. The parameter this evidence changes — 14 days is wrong

The model document (`docs/business-model-measurement-escrow.md`) sets a default window of **14 days**
and justifies it as *"long enough to be worth paying for inside a 1–6 h model assimilation cycle"*.
**That sentence is self-contradictory and the evidence shows it.** If the value decays inside 1–6 h,
a 14-day window cannot be priced against that value — by day 2 the subscriber's advantage over the
free tier is worthless to an operational forecaster.

Measured against the precedents:

| operator | window | source |
|---|---|---|
| Spire / NOAA (public tier) | **24 h** | Office of Space Commerce, 2021 [V] |
| WindBorne (intent) | **48 h** | WIRED, 2025 [V] |
| **this proposal** | **14 days** | ← **7× the longest precedent** |

**Recommendation: change the default to 48 h.**

- **48 h is the longest documented precedent** (§2.2), so it is defensible against "why so long?".
- It still supports the operational-forecasting buyer in the only window where the product has
  value.
- It keeps the public record operationally meaningful, which is what makes the "public good"
  half of the pitch honest.
- A **14-day** window should be available as a **separate, explicitly-priced product for
  dataset/validation licensees** — buyers who want a historical archive for training, not
  freshness. That is a different product with a different price, and conflating the two is what
  produced the contradiction.

**This reverses part of what you approved.** You approved "14-day private window" on my
recommendation, which rested on an unsourced claim about industry practice. The sourcing changed the
number. Say no and 14 days stands — but it should stand as a deliberate choice against the
precedents, recorded as such, not as an unexamined default.

---

## 5. What is still unverified

1. **Whether anyone will pay for a 48 h window in *this* dataset.** The precedents are for
   *radiosonde-class atmospheric profiles* bought by a national met agency. We are selling
   observations from a hobby-grade fleet to commercial buyers. **The precedent establishes that the
   mechanism is legitimate and priced somewhere; it does not establish that it is priced here.**
2. The exact bid-ask for a 48 h window. No public figure exists for any of the three operators'
   private-tier pricing.
3. Whether the WindBorne 48 h intent was ever implemented — it is a stated intent in a 2025
   interview, not a published policy.

---

## 6. Reproduce

```
curl -sL 'https://space.commerce.gov/noaa-awards-third-delivery-order-for-commercial-radio-occultation-data/' \
  | sed 's/<[^>]*>//g' | grep -i -A2 '24 hours'
```
