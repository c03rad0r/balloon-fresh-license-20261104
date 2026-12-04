//! Hardware-independent bridge codec. See README for provenance and legacy policy.
//! No serial I/O, RF policy, or hardware initialization is performed here.

pub mod flrc_airtime;

pub const MAGIC: [u8; 2] = [0xa5, 0x5a];
pub const MAX_PAYLOAD: usize = 2048;
pub const BUFFER_SIZE: usize = 4096;

#[derive(Debug, PartialEq, Eq)]
pub struct BridgeFrame {
    pub kind: u8,
    pub payload: Vec<u8>,
}

// CRC-16/CCITT-FALSE, as in the pinned FIPS crc.rs and legacy C++ header.
fn crc16(data: &[u8]) -> u16 {
    let mut crc = 0xffffu16;
    for &byte in data {
        crc ^= (byte as u16) << 8;
        for _ in 0..8 {
            crc = if crc & 0x8000 != 0 {
                (crc << 1) ^ 0x1021
            } else {
                crc << 1
            };
        }
    }
    crc
}

/// Encode a raw kind (including unknown kinds). Reject payloads above 2048.
/// Adapted from the existing FIPS Rust bridge encoder; not a new wire format.
pub fn encode(kind: u8, payload: &[u8]) -> Option<Vec<u8>> {
    if payload.len() > MAX_PAYLOAD {
        return None;
    }
    let mut out = Vec::with_capacity(7 + payload.len());
    out.extend_from_slice(&MAGIC);
    out.push(kind);
    out.extend_from_slice(&(payload.len() as u16).to_le_bytes());
    out.extend_from_slice(payload);
    let crc = crc16(&out[2..]);
    out.extend_from_slice(&crc.to_le_bytes());
    Some(out)
}

/// C++-compatible bounded incremental decoder. Drain `next_frame` after each push.
#[derive(Debug, Default)]
pub struct BridgeDecoder {
    buf: Vec<u8>,
}
impl BridgeDecoder {
    /// Append without decoding. On overflow discard BOTH buffered and incoming bytes.
    /// Returns false on overflow; the next push starts a fresh stream.
    pub fn push(&mut self, data: &[u8]) -> bool {
        if data.len() > BUFFER_SIZE - self.buf.len() {
            self.buf.clear();
            return false;
        }
        self.buf.extend_from_slice(data);
        true
    }

    /// Return one frame, skipping noise, impossible lengths and bad CRCs.
    /// A plausible but incomplete frame waits for more bytes (no timeout here).
    pub fn next_frame(&mut self) -> Option<BridgeFrame> {
        while self.buf.len() >= 5 {
            if self.buf[..2] != MAGIC {
                let next = self
                    .buf
                    .windows(2)
                    .position(|w| w == MAGIC)
                    .unwrap_or(self.buf.len() - 1);
                self.buf.drain(..next.max(1));
                continue;
            }
            let len = u16::from_le_bytes([self.buf[3], self.buf[4]]) as usize;
            if len > MAX_PAYLOAD {
                self.buf.drain(..1);
                continue;
            }
            let total = 7 + len;
            if self.buf.len() < total {
                return None;
            }
            let expected = u16::from_le_bytes([self.buf[total - 2], self.buf[total - 1]]);
            if expected != crc16(&self.buf[2..total - 2]) {
                self.buf.drain(..1);
                continue;
            }
            let frame = BridgeFrame {
                kind: self.buf[2],
                payload: self.buf[5..total - 2].to_vec(),
            };
            self.buf.drain(..total);
            return Some(frame);
        }
        None
    }
}

/// Raw CFG15 fields: decoding is structural, NOT regulatory/radio validation.
#[derive(Debug, PartialEq, Eq)]
pub struct CfgPayload {
    pub band: u8,
    pub frequency_hz: u32,
    pub bitrate_kbps: u16,
    pub tx_power_dbm: i8,
    pub sync_word: [u8; 4],
    pub radio_payload: u16,
    pub relay: bool,
    pub sub_ghz: bool,
}
impl CfgPayload {
    /// Accept exactly 15 bytes, ignore reserved flag bits as the legacy bridge does.
    pub fn decode(p: &[u8]) -> Option<Self> {
        let p: &[u8; 15] = p.try_into().ok()?;
        Some(Self {
            band: p[0],
            frequency_hz: u32::from_le_bytes(p[1..5].try_into().unwrap()),
            bitrate_kbps: u16::from_le_bytes([p[5], p[6]]),
            tx_power_dbm: p[7] as i8,
            sync_word: p[8..12].try_into().unwrap(),
            radio_payload: u16::from_le_bytes([p[12], p[13]]),
            relay: p[14] & 1 != 0,
            sub_ghz: p[14] & 2 != 0,
        })
    }
}

/// Optional kind 11 payload, sent before CFG; local_id & 1 selects TX slot.
#[derive(Debug, PartialEq, Eq)]
pub struct CfgExtPayload {
    pub local_id: u32,
    pub epoch_ms: u64,
}
impl CfgExtPayload {
    /// Decode exactly 12 bytes; epoch_ms is host Unix milliseconds, not a duration.
    pub fn decode(p: &[u8]) -> Option<Self> {
        let p: &[u8; 12] = p.try_into().ok()?;
        Some(Self {
            local_id: u32::from_le_bytes(p[..4].try_into().unwrap()),
            epoch_ms: u64::from_le_bytes(p[4..].try_into().unwrap()),
        })
    }
}
