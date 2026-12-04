# A0 — Reuse terms and provenance

Checklist item **A0**: *"Verify reuse terms and scope. Root LICENSE exists; check
third-party provenance and agree with Aljaz on dependency/publication and
host/no_std boundaries."*

This document completes the **verifiable half**: the licence and provenance audit.
It does **not** record an agreement with Aljaz — that is a conversation, and
nothing here should be read as his consent.

Pinned to `master` @ `ced05ffb`.

---

## 1. Balloon repository itself

| Item | Value | Source |
|---|---|---|
| Root licence | **MIT** | `LICENSE` — "Copyright (c) 2026 Felix (c03rad0r) and contributors" |
| GitHub metadata | MIT | repo page |

MIT permits reuse, modification and redistribution (including sublicensing and
closed distribution) provided the copyright notice and permission notice are
retained. **No barrier** to the work in this repo.

---

## 2. In-tree third-party material — audited

### 2.1 FIPS fork (`reference/fips-lr2021/fips/`)

`fips-pin.txt` pins:
- fork `https://github.com/c03rad0r/fips.git`, branch `balloon-lr2021`
- upstream base `2ba790b2…`, fork commit `8155e5ff…`
- last sync 2026-11-10

Licence in the checked-out fork tree: **MIT**, "Copyright (c) 2026 Johnathan
Corgan".

MIT on MIT — compatible. The pinned commit gives exact provenance for
reproduction, and `scripts/sync-fips-fork.sh` records how it is refreshed.

### 2.2 RadioLib snapshot (`docs/lr2021-research/radiolib-master/`)

`PROVENANCE.md` records:
- repo `https://github.com/jgromes/RadioLib.git`, snapshot commit `75e486a5…`
- retrieved 2026-09-14 via shallow clone
- contents listed file-by-file (LR2021 module, 15 files + LR11x0 headers)
- **`LICENSE.txt` — MIT**

MIT, with the upstream copyright notice shipped alongside. Compliant for
research/vendored reading. Note this is a **snapshot**, not a tracked submodule,
so it does not auto-update; that is a maintenance fact, not a licensing problem.

### 2.3 `docs/lr2021-research/vendor/balloon-lr2021-transport/`

Contains `lr2021_framing.{cpp,h}`, `lr2021_spi.cpp` — **first-party** code (this
project's own transport), vendored into the research tree. No third-party
obligation.

### 2.4 Datasheets and errata (`docs/lr2021-research/datasheets|errata/`)

Each has a `provenance.md` / `.provenance/*.md` sibling recording origin. These
are **vendor documents** (Semtech/NiceRF), not source code. They are referenced
for engineering, not redistributed as a library. **Caveat:** datasheet
redistribution terms are not verified here — if this repo ever goes public-wide,
re-check whether the vendor permits redistribution of the PDFs themselves.
That is the one genuine open question in this audit.

---

## 3. The shared library question (`rnode-modem-core`)

The shared codec work consumes `Reticulum-rs` (`aljazceru/Reticulum-rs`).

| Item | Value | Source |
|---|---|---|
| `Reticulum-rs` licence | **MIT** | `LICENSE` — "Copyright (c) 2024 Beechat Network Systems Ltd." |
| Upstream `markqvist/Reticulum` (RNS) | **Reticulum Licence** — *not* MIT | separate project |

**This distinction matters and is easy to get wrong.** The Rust port is MIT; the
original Python RNS is under the Reticulum Licence, which carries no-harm terms
and a maintainer objection to machine-generated reimplementation.

Consequences:

- Taking **`rnode-modem-core` / `Reticulum-rs` code** into this project is MIT-clean.
- Taking **RNS Python code** is not, and forking/mirroring RNS is out of bounds.
- `libraries/bridge-core` **does** declare `license = "MIT"` in `Cargo.toml`
  (verified). It has no `LICENSE` file of its own, so it relies on the crate
  metadata plus the repo's root MIT. That is adequate while `publish = false`;
  publishing it would want a `LICENSE` copy beside the crate. Small gap, worth
  closing only if it ships.

---

## 4. Host / `no_std` boundary — measured, not assumed

From `libraries/bridge-core/src/lib.rs` as merged:

- Uses `Vec` throughout (`BridgeFrame.payload: Vec<u8>`, `BridgeDecoder.buf:
  Vec<u8>`, `encode → Option<Vec<u8>>`).
- **std-only.** It cannot be compiled for `thumbv6m` / Xtensa as-is.
- The C++ firmware header it mirrors is heap-free: caller-provided output
  buffers, embedded 4096-byte buffer, 2048-byte payload array.

So the boundary is a **new bounded API** (`encode_into(&mut [u8])`, fixed-buffer
decoder), not a recompile. This is consistent with A2's gate: firmware
migration needs a toolchain decision first.

Neither firmware build compiles Rust today (PlatformIO/Arduino C++ for RP2040,
ESP-IDF CMake C++ for ESP32). No esp-rs/xtensa toolchain is wired.

---

## 5. What is settled vs what still needs Aljaz

**Settled by evidence above:**
- Balloon repo is MIT; MIT permits the intended reuse.
- `Reticulum-rs` is MIT — consuming `rnode-modem-core` is clean.
- RNS (Python) is under a different, restrictive licence — do not copy it.
- Vendored RadioLib snapshot is MIT with provenance recorded.
- `bridge-core` is std-only and needs a bounded API for firmware.

**Still requires a conversation with Aljaz — not decided here:**
1. Whether he wants `lora-bridge-core` published as a **standalone crate** under
   his or a shared namespace.
2. Whether he prefers **depend-and-patch** on `rnode-modem-core` versus a
   separate crate maintained here.
3. Whether he wants the firmware boundary (**no_std + FFI**) or the
   **differential-oracle dual implementation** currently in place.
4. Whether our FLRC airtime work (`src/flrc_airtime.rs`) is welcome upstream.

**Still requires a human decision (operator, not Aljaz):**
- Datasheet PDF redistribution, if the repo's visibility ever widens.

Nothing in this document constitutes consent from Aljaz, and A0 is not closed
until that exchange happens.
