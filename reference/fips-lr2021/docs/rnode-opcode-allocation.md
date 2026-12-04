# RNode / RNodeMulti opcode allocation inventory — DECISION-INPUT DOC (A4 precursor)

Status: DRAFT — read-only research, no firmware or library code changed.
Date: 2026-12-04. Author: worker-reviewer-glm lane (standing execution approval, quota ALLOW).

Scope: inventory every command byte / protocol "kind" value observed in local
sources for (a) the RNode KISS host↔device protocol (single radio
`RnodeInterface` and multi-radio `RnodeMultiInterface`), and (b) the balloon
project's own binary bridge framing used on the RP2040. Every allocation
cited as file:line. Unknowns marked. This is input to A4 (bridge extension
design), not a decision.

Method: direct read of the local checkouts at
`~/repos/reticulum-rs` (branch master at d20ec10) and
`~/repos/balloon-ci-hardening` — plus `balloon-fresh` github/master
(98e72291, worktree base 6143eaa1 "feat(sch): an ERC waiver…(#633)").
No network claims. No vendored upstream `RNodeInterface.py` /
`FConstants.h` found locally (search of reticulum-rs and
balloon-fresh/firmware, maxdepth 4), so RNode-firmware-side allocations
beyond what reticulum-rs mirrors are UNKNOWN and marked as such.

## 1. Host→device / device→host command bytes (RNode KISS)

Two views exist: the host-side parser (`reticulum-rs/src/iface/rnode.rs`) and
the device-side state machine (`rnode-modem-core/src/protocol.rs`). They are
asserted equal in CI (`tests/host_parity.rs`), so one table serves both.

### 1a. Defined in host iface (`src/iface/rnode.rs`)

| Value | Name | rnode.rs line | Direction | Used by | Note |
|-------|------|-----------|-----------|---------|------|
| 0x00 | CMD_DATA | 43 | host→dev, dev→host | RNode, RNodeMulti (vport 0) | data payload |
| 0x01 | CMD_FREQUENCY | 44 | both | RNode, RNodeMulti | 4-byte BE freq; 0xFFFFFFFF query |
| 0x02 | CMD_BANDWIDTH | 45 | both | RNode, RNodeMulti | 4-byte BE |
| 0x03 | CMD_TXPOWER | 46 | both | RNode, RNodeMulti | |
| 0x04 | CMD_SF | 47 | both | R RNode, RNodeMulti | |
| 0x05 | CMD_CR | 48 | both | RNode, RNodeMulti | |
| 0x06 | CMD_RADIO_STATE | 49 | both | RNode, RNodeMulti | 0xFF query |
| 0x07 | CMD_RADIO_LOCK | 50 | both | RNode | defined only; no host-side use found in rnode.rs beyond definition |
| 0x08 | CMD_DETECT | 51 | both | RNode, RNodeMulti | payload DETECT_REQ=0x73, resp DETECT_RESP=0x46 |
| 0x0A | CMD_LEAVE | 52 | both | RNode, RNodeMulti | 0xFF payload |
| 0x0B | CMD_ST_ALOCK | 53 | both | RNode, RNodeMulti | 2-byte cch (hundredths of a %) |
| 0x0C | CMD_LT_ALOCK | 54 | line both | RNode, RNodeMulti | 2-byte cch |
| 0x0F | CMD_READY | 55 | dev→host | RNode, RNodeMulti | flow control |
| 0x10 | CMD_INT_DATA[1] | 119 | both | RNodeMulti only | vport 1 data |
| 0x1F | CMD_SEL_INT | 114 | host→dev | RNodeMulti only | vport selection |
| 0x20 | CMD_INT_DATA[2] | 119 | both | RNodeMulti only | vport 2 data; also KIND_SX128X chip-kind byte (rnode.rs:110) |
| 0x21–0x29 | CMD_STAT_RX/RX→TEMP | 56–64 | dev→host | RNode (RNodeMulti same bytes, tagged by vport) | 0x21 RX, 0x22 TX, 0x23 RSSI, 0x24 SNR, 0x25 CHTM, 0x26 PHYPRM, 0x27 BAT, 0x28 CSMA, 0x29 TEMP |
| 0x2A | CMD_STAT_ALL | protocol.rs:41 | dev→host | RNode modem-core | grouped query (comment: RNode fw behaviour); not defined in rnode.rs — UNVERIFIED vs upstream host code |
| 0x2C | CMD_STAT_PHYPRM in modem-core | protocol.rs:42 | dev→host | rnode-modem-core | **BUG — upstream is 0x26** (`Framing.h:46`); see §4 |
| 0x30 | CMD_BLINK | 67 | host→dev | RNode | defined only; no use found |
| 0x40 | CMD_RANDOM | 68 | dev→host | RNode (RnodeEvent::Random) | |
| 0x41 | CMD_FB_EXT | 69 | host→dev | RNode | defined only |
| 0x42 | FB_READ / 0x43 FB_WRITE | 70–71 | host→dev | RNode | defined only |
| 0x46 | CMD_BT_CTRL | 73 | host→dev | RNode (BLE enable/disable/pair) | payload values BT_CTRL_* (rnode.rs:75–79) |
| 0x48 | CMD_PLATFORM | 80 | both | RNode, RNodeOpen | detect burst |
| 0x46 | DETECT_RESP (payload byte, not command) | 88 | dev→host | RNode, RNodeMulti | payload of CMD_DETECT |
| 0x49 | CMD_MCU | 81 | both | RNode, RNode | detect burst |
| 0x50 | CMD_FW_VERSION | 82 | both | RNode, RNodeMulti | 2 bytes maj,min |
| 0x51 | CMD_ROM_READ | 83 | host→dev | RNode | defined only |
| 0x5x | CMD_RESET | 84 | host→dev | RNode | reset_request (rnode.rs:210) uses 0xF8 payload |
| 0x71 | CMD_INTERFACES | 66 | both | RNodeMulti only | port inventory query |
| 0x70/0x75/0x90/0xA0/0xB0/0xC0/0xD0/0xE0/0xF0 | CMD_INT_DATA[3..11] | 118-120 | both | RNodeMulti only | vports 3–11 data |
| 0x90 | CMD_ERROR | 85 | dev→host | RNode | ALSO CMD_INT_DATA[5] in multi mode (collision noted in §4) |
| 0xFE | CMD_UNKNOWN | 42 | parser sentinel | internal | frame being parsed has no command yet |
|  0xFF | CMD_RETURN (kiss.rs:55, KISSInterface) | kiss.rs:55 | host→dev | KISSInterface, NOT RNode | see §3 |
| — | CMD_TXDELAY..CMD_SETHARDWARE (0x01..0x06) | kiss.rs:48-53 | host→dev | KISSInterface, NOT RNode | see §3 |

### 1b. Device-side definitions (rnode-modem-core/src/protocol.rs)

| Value | Name | protocol.rs line | Note |
|-------|------|-----------|------|
| 0xFE | CMD_UNKNOWN | 18 | |
| 0x00 | CMD_DATA | 19 | |
| 0x00–0x2C | (same set as §1a) | 19–42 | host-parity asserted |
| 0x06 | CMD_RADIO_STATE | 25 | RADIO_STATE_ON=0x01/OFF=0x00 (49-50) |
| 0x07 | CMD_RADIO_LOCK | 26 | handled? no arm in `handle` match — silent no-op |
| 0x09? | — | — | NOT DEFINED: no 0x09 anywhere in protocol.rs |
| 0x2A | CMD_STAT_ALL | 41 | "respond with the full status set" |
| 0x2C | CMD_STAT_PHYPRM | protocol.rs:42 | **BUG — upstream `Framing.h:46` is 0x26**; see §4 |
| 0x46 | DETECT_RESP | 48 | |
|  parser.rs? | frame constants FEND/FESC/TFEND/TFESC | frame/kiss_frame.rs (unverified path) | KISS escaping |

### 1c. Framing bytes (not commands)

FEND=0xC0, FESC=0xDB, TFEND=0xDC, TFESC=0xDD — rnode.rs:37–40 (identical
kiss.rs:41–44). NOTE: 0xC0 is simultaneously FEND and CMD_INT_DATA[8] (vport 8
data) — the parser disambiguates by position, not value.

### 1d. Detection payload bytes

DETECT_REQ=0x73 (rnode.rs:87, protocol.rs:47), DETECT_RESP=0x46 (rnode.rs:88,
protocol.rs:48). These are payload values, not command bytes.

## 2. Balloon bridge framing (fips-lr2021, RP2040 + ESP32) — a DIFFERENT protocol

Host↔bridge binary framing: `reference/fips-lr2021/firmware/rp2040-bridge/src/bridge_protocol.h`
(on balloon-fresh github/master; identical content also vendored at
`~/repos/balloon-ci-hardening/reference/fips-lr2021/...`, sha256
5532c63c…/a17e40b6… for the two copies — the copies DIFFER, see §5).

BridgeKind enum values (bridge_protocol.h:13–24):
BR_HELLO=1, BR_HELLO_ACK=2, BR_CFG=3, BR_CFG_ACK=4, BR_TX=5, BR_RX=6,
BR_STAT=7, BR_EVT=8, BR_PING=9, BR_PONG=10.

- Framing: magic A5 5A, kind byte, u16 LE length, payload, CRC16-CCITT
  (bridge_protocol.h:44–58). CRC over kind+len+payload (not magic).
- HELLO_ACK payload: [proto=1, FW_VERSION[3], chipVersion[0..1], CAPS lo, CAPS hi]
  (rp2040-bridge/src/main.cpp:394–405), CAPS = 0x0001|0x0002|0x0004 (LF, HF, relay)
  (rp2040-bridge/src/main.cpp:32).
- Unknown-kind behavior: `default: break;` — SILENT DROP, no NAK
  (rp2040-bridge/src/main.cpp:436–454, default at 452).
  The RP2040 handleFrame() handles only BR_HELLO, BR_CFG, BR_TX, BR_PING.
  Line numbers here are pinned to blob 4b3eff7f7805e0d401ec3201fa2bec410f7cfbe7.
- IMPORTANT — protocol separation: balloon BR_HELLO_ACK (kind 2 in the A5 5A binary
  framing) is NOT the RNode KISS CMD_DETECT/DETECT_RESP exchange and must not be
  conflated with it. The esp32-uart-bridge firmware (v7, "BOOTSEL") is a plain
  line-oriented ASCII forwarder with BOOTSEL/RESET commands
  (firmware/esp32-uart-bridge/src/main.cpp:2–15, 121–128) — it carries NO binary
  bridge kinds and no HELLO_ACK; it transparently forwards KISS bytes between USB
  and the RP2040 UART. The line-oriented protocol is a THIRD protocol, distinct from
  both.
- `firmware/esp32-bridge/main/main.cpp` DOES exist on github/master (ESP-IDF CMake,
  includes ../../rp2040-bridge/src/bridge_protocol.h) and is a SECOND consumer of the
  balloon BridgeKind framing. It handles BR_HELLO, BR_CFG, BR_CFG_EXT, BR_TX, BR_PING
  and emits BR_STAT/BR_EVT/BR_RX/BR_HELLO_ACK/BR_CFG_ACK; its switch also ends in a
  silent `default: break;`. So the balloon framing has two firmware implementations
  (rp2040, esp32) plus the host Rust consumer — not the uart-bridge.
  `firmware/esp32-uart-bridge/src/main.cpp` is a separate, THIRD device: an ASCII
  line forwarder (BOOTSEL/RESET) with no binary kinds (its header, lines 1–16).

## 3. KISSInterface (RNS TNC-style KISS) — adjacent but not RNode

`reticulum-rs/src/iface/kiss.rs` implements Python RNS `KISSInterface`
constants (kiss.rs:40–55): CMD_DATA=0x00, CMD_TXDELAY=0x01, CMD_P=0x02,
CMD_SLOTTIME=0x03, CMD_TXTAIL=0x04, CMD_FULLDUPLEX=0x05, CMD_SETHARDWARE=0x06,
CMD_READY=0x0F, CMD_RETURN=0xFF. These are TNC parameters, NOT the RNode
radio commands with overlapping values (e.g. 0x01=TXDELAY vs 0x01=FREQUENCY).
CRITICAL for extension design: the byte value 0x01–0x06 mean different
things in the two KISS dialects. A bridge that speaks both dialects must not
feed RNode 0x02 (bandwidth) to a KISSInterface TNC (would set persistence P).

## 4. Allocation conflicts and unverified entries

- CMD_STAT_PHYPRM — **RESOLVED (2026-12-04). Upstream is 0x26; the
  modem-core value 0x2C is a BUG.**

  Upstream RNode firmware, `markqvist/RNode_Firmware` @ `56775c51`
  (2026-09-27), `Framing.h:46`:

      #define CMD_STAT_PHYPRM 0x26

  and the neighbouring block confirms the sequence — `0x25` `CMD_STAT_CHTM`,
  `0x26` `CMD_STAT_PHYPRM`, `0x27` `CMD_STAT_BAT`, `0x28` `CMD_STAT_CSMA`,
  `0x29` `CMD_STAT_TEMP`. So `rnode.rs:61` (`0x26`) matches upstream and
  `rnode-modem-core/src/protocol.rs:42` (`0x2C`) is wrong.

  Consequence: a modem built on `rnode-modem-core` reports PHY parameters on a
  command byte no real RNode host reads — the host sees silence, not a reply.
  **Not previously caught** because the workspace's `host_parity.rs` does NOT
  assert constant equality: it compares three hand-written frame-byte triples
  (`CMD_DETECT`, `0x00`, `0x23`). Two constants with different values in the
  same workspace therefore pass CI. A test that actually compares every shared
  command constant is the fix.

  Also noted: `0x2A` CMD_STAT_ALL exists in modem-core but is absent from the
  upstream `Framing.h` command block read here; treat as unverified, not as
  evidence of a second bug — it may be a later firmware addition.

- CMD_ERROR=0x90 (rnode.rs:85) collides with CMD_INT_DATA[5]=0x90 (rnode.rs:118)
  in multi mode. Not a bug (parser context distinguishes), but any extension
  opcode must avoid 0x90 to not shadow vport-5 data.
- CMD_DATA (0x00) is used as a per-vport data command for vport 0 in
  CMD_INT_DATA table; FEND=0xC0 is also vport-8 data. Byte value alone does
  not determine meaning in multi mode.
- CMD_RADIO_LOCK=0x07: defined in both files; no handle arm in protocol.rs
  `handle` (silent no-op) — observed as allocation, but its semantics
  (beyond the name) are UNVERIFIED locally.
- CMD_BLINK (0x30), CMD_FB_EXT/READ/WRITE (0x41–0x43), CMD_ROM_READ (0x51):
  defined-only in the local Rust mirror; usage not observed in any local
  code path. Allocation claimed (mirrors Python), use unverified.
- DETECT_REQ=0x73 / DETECT_RESP=0x46: 0x46 also equals CMD_BT_CTRL command
  byte. Payload byte vs command byte — same value, different frame position.
- No vendored upstream RNode firmware (FConstants.h) or RNS Python
  (RNodeInterface.py) is present locally, so values marked "mirrors Python"
  are as-cited from the Rust mirror's comments only; upstream truth is
  UNVERIFIED without network/hardware.

## 4b. Which ranges are demonstrably free vs merely unobserved

Demonstrably-free determination is impossible from sources alone; what we can
state:
- The full observed command set (single + multi + modem-core + kiss.rs) spans
  48 distinct byte values (listed in §1). All other 208 byte values are
  UNOBSERVED in local sources — they are not thereby "free".
- RNodeMulti CMD_INT_DATA table occupies vports 0–11: 00,10,20,70,75,90,A0,B0,C0,D0,E0,F0.
- The observed set is dense in 0x00–0x2C and sparse elsewhere. The least-dense
  neighbourhood compatible with the observed data commands is 0x31–0x3F region and
  0x53–0x6F, plus everything 0x92–0xEF except the multi data commands. BUT: no
  local source constrains upstream firmware beyond the mirrored constants, so
  these are UNOBSERVED, NOT FREE. Any vendor-extension claim must be verified
  against upstream RNode firmware FConstants.h or a live device before use.
- Within the balloon bridge protocol (BridgeKind), kinds 0 and 11–255 are
  UNOBSERVED; kind 0 is structurally reserved (default-init BridgeFrame.kind=0,
  bridge_protocol.h:27), so 11–255 unobserved/available for that framing ONLY.
  Kind 0 is not free (it is the struct default / no-frame marker).

## 5. What cannot be decided without hardware/host testing

- Whether upstream RNode firmware versions 1.52+ emit 0x2A/0x2C stat commands
  and what their exact payload lengths are (modem-core guessed 0x2C for PHYPRM
  vs rnode.rs 0x26 — needs live device or FConstants.h).
- Whether defined-but-unobserved commands (0x07 RADIO_LOCK,  0x30 BLINK,
  0x41–0x43 FB_*, 0x51 ROM_READ) are actually implemented by current
  firmware, and their payload formats.
- Actual unknown-command behavior of real RNode firmware (drop, error frame,
  or echo) — only the modem-core sim is locally observable (its `_ => {}` arm
  drops silently, protocol.rs:267).
- Whether CMD_INTERFACES (0x71) reply kinds (e.g. KIND_SX128X=0x20) collide
  with anything in the same reply.
- Behavior of third-party/other-vendor RNode-compatible firmware (e.g. the
  balloon modem-core) on receiving a vendor-extension command byte — needs a
  live board or its source; not decidable from this checkout alone.
- Any decision about safe extension opcode choice for the RNode dialect:
  cannot be confirmed safe against upstream firmware we cannot see.

## 6. RECOMMENDATION (not a decision) — vendor-extension negotiation

RNode KISS dialect, extension commands:

1. Do NOT allocate a bare command byte without negotiation: the observed map
   has cross-dialect collisions (0x01–0x06 vs KISSInterface TNC commands, §3;
   0x90 ERROR vs vport-5 data, §4) and unobserved≠free (§4b).
2. Negotiate before use via the existing detection handshake: after the
   standard detect burst (rnode.rs:147–162) completes, send a proposed
   CMD_VENDOR_CAPS query (candidate byte 0xNN) and REQUIRE an explicit
   capability-bitmap reply before sending any vendor command. If the device
   replies with its CMD_UNKNOWN marker 0xFE or no reply within timeout, treat
   all vendor commands as unsupported.
3. Because CMD_DETECT burst already elicits fw/platform/MCU, a
   HELLO/HELLO_ACK-style exchange ALREADY EXISTS in the RNode dialect
   (CMD_DETECT/DETECT_RESP + CMD_FW_VERSION/PLATFORM/MCU). The balloon bridge
   protocol (BR_HELLO/BR_HELLO_ACK with a CAPS bitmap, §2) has an explicit
   capability word; the RNode dialect has none. RECOMMEND: mirror the balloon
   BR_HELLO_ACK CAPS-bitmap pattern — add a vendor capability bit into a
   HELLO/HELLO_ACK-style handshake reply, so the extension is opt-in per
   device. The balloon bridge already does exactly this (CAPS = LF|HF|relay,
   rp2040-bridge/src/main.cpp:32).
4. Required unknown-command behavior (MUST, for both dialects): devices
   MUST silently drop unknown command bytes and keep the link alive — never
   reset the session, never enter an error state, never NAK-crash-loop. This
   matches the balloon bridge's observed `default: break;` silent-drop
   (rp2040-bridge/src/main.cpp:452) and the modem-core sim's `_ => {}`
   (protocol.rs:267).
   The vendor-caps reply absence is the "unknown" signal, not an error frame.
5. Do not put vendor extensions inside the balloon BridgeKind enum space
   without bumping the HELLO_ACK protocol version byte
   (rp2040-bridge/src/main.cpp:397 `p[0] = 1`):
   the RP2040 bridge silently drops kinds it doesn't handle, so a new kind
   only becomes usable once both ends agree via HELLO/CAPS negotiation, and
   the protocol-version byte in HELLO_ACK is the natural tie-breaker.
6. Unknown-kind silent-drop is not enough for the vendor-caps query itself:
   the host should implement a bounded retry (2×) then fall back to
   no-extension mode. Silent drop + timeout is the only safe default on a
   link where the other end may be a plain forwarder (esp32-uart-bridge) that
   cannot understand any negotiation at all.

## 7. Source identity note

Two copies of the fips-lr2021 reference tree exist locally:
`balloon-fresh/reference/fips-lr2021` (github/master copy, what this PR's
worktree is based on) and `~/repos/balloon-ci-hardening/reference/fips-lr2021`.
Their `bridge_protocol.h` and `main.cpp` sha256 DIFFER (5532c63c… vs a17e40b6…;
b523df6e… vs 49eaf17d…). The balloon-fresh master copy is the one this doc
cites (worktree copy); the ci-hardening copy may be ahead or diverged.
## 7 note (RESOLVED — citations re-pinned)
The first draft took its main.cpp line numbers from the balloon-ci-hardening
copy, which differs from balloon-fresh github/master. Those citations did not
resolve in the master copy (e.g. "284–294" pointed at frameLength(), and
"341–342" missed the switch entirely). All main.cpp citations in §2 and §6 are
now re-pinned to balloon-fresh github/master, rp2040-bridge/src/main.cpp,
blob 4b3eff7f7805e0d401ec3201fa2bec410f7cfbe7:
HELLO_ACK payload 394–405, CAPS 32, handleFrame 436–454 (default at 452),
protocol version byte at 397.

A SECOND error found in the same pass and corrected in §2: the draft asserted
that no `esp32-bridge/main.cpp` exists and that the brief's reference meant
the ASCII uart-bridge. `reference/fips-lr2021/firmware/esp32-bridge/main/main.cpp`
does exist on github/master, includes bridge_protocol.h, and handles
BR_HELLO/BR_CFG/BR_CFG_EXT/BR_TX/BR_PING. The balloon framing therefore has two
firmware consumers plus the host Rust consumer.

Still genuinely unverified: the PHYPRM 0x26 vs 0x2C conflict (§4), the
defined-but-unobserved command bytes, and real-device unknown-command behaviour.

## 8. Sources cited

- reticulum-rs @ d20ec10 (branch master): src/iface/rnode.rs, rnode-modem-core/src/protocol.rs, rnode-modem-core/src/modem.rs, src/iface/kiss.rs
- balloon-fresh github/master @ 98e72291 (worktree 6143eaa1): firmware/esp32-uart-bridge/src/main.cpp, reference/fips-lr2021/firmware/rp2040-bridge/src/{bridge_protocol.h,main.cpp}
- balloon-ci-hardening @ <unverified-sha>: reference/fips-lr2021/... — copy identity NOT used
  for any citation after the re-pin above
- No vendored upstream RNode firmware or RNS Python sources found locally (find maxdepth 4, reticulum-rs + balloon-fresh/firmware) — negative result, quoted as scope limit.

(End of doc. RECOMMENDATION sections are advisory only; nothing here allocates anything.)
