# A5 — FLRC airtime accounting: specified, modelled, tested

Checklist item A5: *"Specify future FLRC airtime accounting. Not a current FLRC
bug claim. Done when calculation and lock tests agree with measured airtime and
reviewed rules."*

This PR does the **calculation and lock tests**. It does **not** claim measured
airtime — that needs hardware, and the item's own wording is "not a current FLRC
bug claim", which this respects.

## The actual gap

`rnode-modem-core/src/radio.rs::airtime_ms()` is LoRa symbol mathematics:

```rust
symbols = (8*len + 16 - 4*sf + 8 + 20) / (4*cr) + 8 + 8
airtime = symbols * (2^sf * 1000 / bw)
```

FLRC has no spreading factor and no symbol time — it is a fixed-bitrate packet
mode. There is no FLRC path, so airtime locks (`CMD_ST_ALOCK` /
`CMD_LT_ALOCK`, e.g. EU 869.525 at 10%) would account an FLRC burst with a
LoRa-shaped number. **Direction and magnitude of that error are unknown**, which
is exactly why it needs its own model rather than a clamped reuse.

Concretely: one LoRa SF9/BW125 symbol is ~4096 µs, longer than a *whole* 128-byte
FLRC-650 frame (~1699 µs). A test asserts this so the gap is documented
executably.

## The model (stated so it can be checked against measurement)

```
t_air = (preamble_bits + sync_bits + payload_bits + crc_bits + tail_bits) / bitrate
```

- `payload_bits = 8 * len`
- `crc_bits = 16`
- preamble/sync: **4 bytes each — MODEL ASSUMPTIONS, not datasheet values**
- `tail_bits = 0` until measured

Every assumption is a named constant in `mod model`, isolated so a measurement
can replace it without touching logic.

## Tests (9, all in `src/flrc_airtime.rs`)

| Test | Property |
|---|---|
| bitrate ordering | faster profile ⇒ strictly less airtime (catches table typos) |
| closed form | FLRC-650/128B = 1104 bits = **1699 µs** exactly |
| linear scaling | +100 bytes ≈ 8·100/bitrate, within the 1 µs ceiling |
| radio limit | 511 B accepted, 512 B rejected — never account an unsendable frame |
| zero length | empty frame still costs preamble+sync+CRC (124 µs @650k), never 0 |
| LoRa contrast | one LoRa symbol > one whole FLRC frame |
| EU 869.525 10% lock | engages, grants ≤100 ms/s, next frame refused |
| lock boundary | exactly 10% allowed, 1 µs over refused |
| 1% vs 10% | 868.1's 1% is 10× stricter than 869.525's 10% |

## Red/green and mutation evidence

The first implementation scaled bits→bitrate and returned **seconds** as if
microseconds: 6 of 9 tests went RED immediately (`left: 1, right: 1699`).
Fixed by scaling with 1e6 before dividing — a real bug the tests caught, not a
test written to match whatever the code did.

Mutation control: removing the `1_000_000` factor again → **5 of 9 tests FAILED**
(geometry, scaling, ordering, lock engagement, zero-length). The suite
discriminates.

## Verification run

```
cargo test            9 flrc + 8 a3 + 6 parity  — all pass
cargo fmt --check     clean
cargo clippy --tests -- -D warnings  clean
```

## NOT done — measurement, and it is required before A5 closes

A5's done-when is *"calculation and lock tests agree with measured airtime and
reviewed rules."* This PR satisfies only the calculation/lock half. Outstanding:

1. **Measured airtime** on real LR2021 FLRC hardware, compared against this model
   with stated tolerances. Needs a board and a way to observe TX duration.
2. **Reviewed regulatory rules** per band (P8), independent of the model.
3. **Ramp-up / PA settling** — deliberately unmodelled; board dependent.
4. The 4-byte preamble and sync assumptions need datasheet or measurement
   confirmation.

Until 1–2 exist, this is a specification with tests, not a validated accounting
rule. It must not be used to justify a legal airtime claim.
