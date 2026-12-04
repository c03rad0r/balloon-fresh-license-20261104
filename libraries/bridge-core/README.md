# bridge-core: bounded host-side compatibility milestone

Dependency-free Rust codec for the existing LR2021 bridge wire protocol. This
is not a radio driver, firmware migration, or a hardware-readiness claim.
The existing MIT license at repository root is unchanged.

## Use

Add a Cargo path dependency on `libraries/bridge-core` (requires std).

```rust
use bridge_core::{encode, BridgeDecoder};
let bytes = encode(9, &[]).expect("payload <= 2048");
let mut decoder = BridgeDecoder::default();
assert!(decoder.push(&bytes));
while let Some(frame) = decoder.next_frame() {
    assert_eq!(frame.kind, 9);
}
```

Wire: `A5 5A | kind:u8 | payload length:u16 LE | payload | CRC16:u16 LE`.
CRC-16/CCITT-FALSE covers kind, length and payload (init FFFF, poly 1021).
Maximum payload is 2048. Unknown kinds are preserved. Call `next_frame` until
None after each push. A push exceeding the 4096-byte logical buffer limit
clears buffered bytes AND rejects the entire incoming chunk; false reports it.
Plausible incomplete frames wait indefinitely; reconnect/timeouts are caller
policy. No serial device is opened. Allocation uses std Vec (not no_std).

CFG kind 3: exactly 15 bytes: band:u8, frequency:u32 LE, bitrate:u16 LE,
signed power:i8, sync:[u8;4], radio payload:u16 LE, flags:u8. Bits 0/1 mean
relay/sub-GHz; other bits ignored. Structural decoding does not authorize RF
operation or validate a regulatory profile. CFG-EXT kind 11: exactly 12 bytes,
local_id:u32 LE then host Unix epoch_ms:u64 LE. The legacy convention sends it
before CFG and selects TX slot using local_id & 1. This crate does not schedule
slots or apply configuration. Other payload types remain opaque.

## Reuse and compatibility decision

Inspected `reference/fips-lr2021/fips/fips-pin.txt`, fork commit
`8155e5ffd4baada469ada15eeaa0a3d5bac83c6f`, and the checked-in
`patches/0001-lr2021-transport.patch` (bridge.rs, crc.rs). The encoder/decoder
layout and CRC are extracted/adapted from that existing implementation rather
than inventing a protocol. SerialBridge, RadioProfile policy and serialport /
thiserror dependencies are deliberately excluded. The immutable differential
oracle is the actual checked-in C++ `firmware/rp2040-bridge/src/bridge_protocol.h`.
No existing firmware or FIPS consumers are rewired in this milestone.

### Separate legacy discrepancies (not silently fixed upstream)

* Rust patch drops a trailing A5 when scanning a garbage chunk; C++ retains it.
  This crate follows C++ so a split magic survives. Rust follow-up bug remains.
* Rust encoder permits oversize payloads and truncates length to u16; C++ rejects
  above 2048. This crate rejects above 2048. Existing Rust bug remains unchanged.
* Rust drops unknown kinds; C++ emits raw kinds. This crate follows C++.
* Rust validates bands/profiles in CFG; C++ only validates length. This crate is
  the structural C++ compatibility layer, not a replacement for host RF policy.
* Rust push decodes immediately with an unbounded Vec; C++ separates push/next
  and resets on 4096 overflow. This crate follows the C++ contract explicitly.
* Both can wait behind a false magic with plausible incomplete length; retained,
  not changed into a more aggressive (potentially payload-dropping) scanner.

Open consolidation PR #184 (`feat/lib-radio-core`) was checked via the paginated
changed-files API; it contains no bridge/Cargo/library implementation paths.
This bounded milestone does not supersede or merge that unrelated consolidation.

## Reproduce verification

Requires Rust/Cargo and g++ (the actual C++ header is compiled during tests).
From repository root:

```sh
cargo test --manifest-path libraries/bridge-core/Cargo.toml
cargo fmt --manifest-path libraries/bridge-core/Cargo.toml -- --check
cargo clippy --manifest-path libraries/bridge-core/Cargo.toml --all-targets -- -D warnings
cargo llvm-cov --manifest-path libraries/bridge-core/Cargo.toml --summary-only
```

Six integration tests cover a fixed PING golden, encoding boundaries, unknown
kinds, all split points, coalescing/bytewise streams, maximum payload, corruption,
oversize, noise, split magic, incomplete-frame blocking, overflow reset/recovery,
CFG flag masks/signed fields and CFG-EXT full-width endian semantics. Scope is
host codec only; no board flashing, RF tests, upstream Reticulum changes, or
whole-roadmap completion.
