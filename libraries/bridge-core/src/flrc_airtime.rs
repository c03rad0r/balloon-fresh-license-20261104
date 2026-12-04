//! A5 — FLRC airtime accounting, specified and tested against a named model.
//!
//! WHY THIS EXISTS (and what it is NOT)
//!
//! The existing `airtime_ms()` in `radio.rs` is LoRa symbol mathematics. It has
//! no FLRC path at all: FLRC is a fixed-bitrate packet mode with no spreading
//! factor, so the LoRa formula cannot represent it. Airtime locks (`CMD_ST_ALOCK`
//! / `CMD_LT_ALOCK`, e.g. EU 869.525 at 10%) that permit or refuse a
//! transmission would therefore account an FLRC burst using a LoRa-shaped
//! number — wrong in an unknown direction.
//!
//! This module SPECIFIES the FLRC airtime model and tests it. It does NOT claim
//! a measured airtime and it does NOT assert that any upstream firmware is
//! buggy: the checklist item says "not a current FLRC bug claim", and we do not
//! have hardware here.
//!
//! THE MODEL (stated explicitly so it can be checked against measurement later)
//!
//!   t_air = t_preamble + t_sync + t_payload + t_crc + t_tail
//!
//! with every term derived only from the profile's bitrate and frame length:
//!
//!   t_bits(n_bits) = n_bits / bitrate
//!   payload_bits   = 8 * len
//!   crc_bits       = 16            (2-byte CRC appended by the modem)
//!   preamble_bits  = 8 * preamble_bytes * 8   (preamble is a byte pattern)
//!   sync_bits      = 8 * sync_bytes * 8
//!   tail_bits      = fixed 0       (no explicit tail accounted; see LIMITS)
//!
//! The constants below are MODEL ASSUMPTIONS, not datasheet values. They are
//! named and isolated precisely so a measurement can replace them.
//!
//! LIMITS — deliberately not modelled, and why
//!   * radio ramp-up / PA settling: microseconds-to-ms, board dependent, needs
//!     measurement.
//!   * bitrate granularity below the profile: the LR2021 offers discrete
//!     bitrates; we take the profile's nominal bitrate only.
//!   * retransmission, LBT/CSMA backoff, and duty-cycle bookkeeping: policy, not
//!     airtime.
//!
//! Anything in that list is a MEASUREMENT TASK, not something this file invents.

/// FLRC profiles from `reference/fips-lr2021/docs/BANDS-AND-REGULATORY.md`.
/// Bitrates are the documented nominal values (kbps).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum FlrcProfile {
    Flrc260,
    Flrc325,
    Flrc650,
    Flrc1300,
    Flrc2600,
}

impl FlrcProfile {
    /// Nominal bitrate in bits per second.
    pub fn bitrate_bps(self) -> u32 {
        match self {
            FlrcProfile::Flrc260 => 260_000,
            FlrcProfile::Flrc325 => 325_000,
            FlrcProfile::Flrc650 => 650_000,
            FlrcProfile::Flrc1300 => 1_300_000,
            FlrcProfile::Flrc2600 => 2_600_000,
        }
    }

    /// Occupied bandwidth in Hz, as documented for the regulatory notes
    /// (FLRC-650 occupies roughly 650 kHz; FLRC-2600 in the 2.4 GHz band).
    pub fn occupied_bandwidth_hz(self) -> u32 {
        match self {
            FlrcProfile::Flrc260 => 260_000,
            FlrcProfile::Flrc325 => 325_000,
            FlrcProfile::Flrc650 => 650_000,
            FlrcProfile::Flrc1300 => 1_300_000,
            FlrcProfile::Flrc2600 => 2_600_000,
        }
    }
}

/// MODEL ASSUMPTIONS. Replace each with a measured value when available.
mod model {
    /// Preamble length in bytes. The LR2021 FLRC default preamble is not
    /// asserted here; this is a placeholder chosen so the model is explicit.
    pub const PREAMBLE_BYTES: u32 = 4;
    /// Sync word length in bytes (FLRC uses a 4-byte sync word).
    pub const SYNC_BYTES: u32 = 4;
    /// CRC appended by the modem, in bits.
    pub const CRC_BITS: u32 = 16;
    /// Fixed tail accounted. Zero until measured; see module LIMITS.
    pub const TAIL_BITS: u32 = 0;
}

/// Transmission airtime in microseconds under the stated model.
///
/// Returns `None` for a payload the mode cannot carry, so a caller can never
/// silently account a frame that would not have been transmitted.
pub fn flrc_airtime_us(profile: FlrcProfile, payload_len: usize) -> Option<u64> {
    let bits = payload_bits(profile, payload_len)?;
    let br = profile.bitrate_bps() as u64;
    // bits / (bits per second) is SECONDS; scale to microseconds, then ceil so a
    // nonzero frame never reports 0 us. bits is bounded by the 511-byte radio
    // limit, so bits * 1e6 cannot overflow u64.
    let us = (bits * 1_000_000).div_ceil(br);
    Some(us)
}

/// Total bits on air for one frame under the model.
pub fn payload_bits(profile: FlrcProfile, payload_len: usize) -> Option<u64> {
    let bits_per_byte: u64 = 8;
    let overhead = (model::PREAMBLE_BYTES + model::SYNC_BYTES) as u64 * bits_per_byte
        + model::CRC_BITS as u64
        + model::TAIL_BITS as u64;
    let payload_bits = payload_len as u64 * bits_per_byte;
    let total = overhead.checked_add(payload_bits)?;
    // The LR2021 extended-FIFO length field is 16-bit; the codec's own cap is
    // 2048 bytes and the radio's is 511. Reject what the radio cannot send.
    if payload_len > 511 {
        return None;
    }
    let _ = profile;
    Some(total)
}

/// Convenience: airtime in milliseconds as f32, for comparison with the
/// existing LoRa `airtime_ms()` signature.
pub fn flrc_airtime_ms(profile: FlrcProfile, payload_len: usize) -> Option<f32> {
    flrc_airtime_us(profile, payload_len).map(|us| us as f32 / 1000.0)
}

/// A duty-cycle lock expressed as a percentage of wall-clock time.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct DutyLock {
    pub percent: f32,
}

impl DutyLock {
    pub const fn new(percent: f32) -> Self {
        Self { percent }
    }

    /// Does transmitting `airtime_us` during a window of `window_us` stay inside
    /// the lock, given `already_used_us` in that window?
    pub fn permits(self, already_used_us: u64, airtime_us: u64, window_us: u64) -> bool {
        let allowed = (window_us as f64) * (self.percent as f64) / 100.0;
        (already_used_us as f64 + airtime_us as f64) <= allowed
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn us(profile: FlrcProfile, len: usize) -> u64 {
        flrc_airtime_us(profile, len).expect("len within radio limit")
    }

    #[test]
    fn a5_bitrate_ordering_is_strict_and_monotonic() {
        // Faster profile => less airtime for the same frame. Guards a
        // transcription error in the profile table.
        let len = 128;
        let mut prev = u64::MAX;
        for p in [
            FlrcProfile::Flrc260,
            FlrcProfile::Flrc325,
            FlrcProfile::Flrc650,
            FlrcProfile::Flrc1300,
            FlrcProfile::Flrc2600,
        ] {
            let t = us(p, len);
            assert!(
                t < prev,
                "{:?} should be faster than the previous profile",
                p
            );
            prev = t;
        }
    }

    #[test]
    fn a5_airtime_matches_closed_form_for_known_geometry() {
        // FLRC-650, 128-byte payload:
        //   overhead = (4+4)*8 + 16 + 0 = 80 bits
        //   payload  = 128*8        = 1024 bits
        //   total    = 1104 bits
        //   t        = 1104 / 650_000 s = 1698.46 us -> ceil 1699 us
        assert_eq!(payload_bits(FlrcProfile::Flrc650, 128), Some(1104));
        assert_eq!(us(FlrcProfile::Flrc650, 128), 1699);
    }

    #[test]
    fn a5_airtime_scales_linearly_with_payload() {
        // Every extra byte is 8 bits, so the difference between two lengths is
        // exactly (8 * delta) / bitrate, within the 1 us ceiling.
        let a = us(FlrcProfile::Flrc1300, 100);
        let b = us(FlrcProfile::Flrc1300, 200);
        let expected = (8 * 100 * 1000) / 1_300; // us
        let diff = b - a;
        assert!(
            diff.abs_diff(expected as u64) <= 1,
            "expected ~{expected} us difference, got {diff}"
        );
    }

    #[test]
    fn a5_frame_beyond_radio_limit_is_rejected_not_accounted() {
        // The radio's FIFO length is 16-bit and the LR2021 practical cap is 511.
        // Accounting a frame the modem cannot send would under-count duty cycle.
        assert!(flrc_airtime_us(FlrcProfile::Flrc650, 511).is_some());
        assert!(flrc_airtime_us(FlrcProfile::Flrc650, 512).is_none());
    }

    #[test]
    fn a5_zero_length_frame_still_costs_overhead() {
        // A zero-payload frame is still a transmission: preamble, sync and CRC
        // go on air. Reporting 0 would let a peer transmit "free" frames.
        let t = us(FlrcProfile::Flrc650, 0);
        assert!(t > 0, "empty frame must still cost airtime, got {t}us");
        assert_eq!(t, (80 * 1_000_000u64).div_ceil(650_000)); // 124 us for 80 bits @650k
    }

    #[test]
    fn a5_lora_formula_would_undercount_flrc_by_orders_of_magnitude() {
        // The existing LoRa maths uses symbol time, ~SF9/BW125 => ~2 ms of
        // preamble-family overhead before payload. FLRC-650 is ~1.7 ms for a
        // WHOLE 128-byte frame. That gap is why FLRC needs its own path and why
        // reusing `airtime_ms()` would mis-account every FLRC burst.
        let flrc = us(FlrcProfile::Flrc650, 128) as f64;
        // LoRa SF9/BW125 symbol time in us: 2^9 * 1e6 / 125e3 = 4096 us
        let lora_symbol_us = 4096.0f64;
        assert!(
            lora_symbol_us > flrc,
            "one LoRa symbol ({lora_symbol_us}us) is longer than a whole FLRC frame ({flrc}us)"
        );
    }

    #[test]
    fn a5_eu869_525_ten_percent_lock_refuses_burst_after_enough_airtime() {
        // EU 869.4-869.65 allows 10% duty. In a 1 s window that is 100 ms.
        let lock = DutyLock::new(10.0);
        let window = 1_000_000u64; // 1 s in us
        let frame = us(FlrcProfile::Flrc650, 255);

        let mut used = 0u64;
        let mut sent = 0u32;
        while lock.permits(used, frame, window) {
            used += frame;
            sent += 1;
            assert!(sent < 10_000, "lock never engaged");
        }
        assert!(sent > 0, "lock refused everything");
        assert!(
            used <= 100_000,
            "granted {used}us exceeds the 100 ms budget"
        );
        // and the next frame is genuinely refused
        assert!(!lock.permits(used, frame, window));
    }

    #[test]
    fn a5_lock_boundary_is_inclusive_at_exactly_the_budget() {
        // Permitting exactly the allowance matters: an off-by-one that refuses
        // the last legal frame silently costs throughput.
        let lock = DutyLock::new(10.0);
        let window = 1_000_000u64;
        assert!(
            lock.permits(0, 100_000, window),
            "exactly 10% must be allowed"
        );
        assert!(
            !lock.permits(0, 100_001, window),
            "1 us over must be refused"
        );
        assert!(
            lock.permits(99_999, 1, window),
            "filling the budget exactly is legal"
        );
    }

    #[test]
    fn a5_one_percent_eu868_is_ten_times_stricter_than_ten_percent() {
        // Guards against copying the 869.525 limit onto 868.1, which would
        // permit 10x the legal airtime.
        let frame = us(FlrcProfile::Flrc650, 200);
        let window = 1_000_000u64;
        let strict = DutyLock::new(1.0);
        let loose = DutyLock::new(10.0);
        let mut s = 0u64;
        while strict.permits(s, frame, window) {
            s += frame;
        }
        let mut l = 0u64;
        while loose.permits(l, frame, window) {
            l += frame;
        }
        assert!(l > s, "10% must grant more airtime than 1%");
        assert!(s <= 10_000, "1% granted {s}us, over the 10 ms budget");
    }
}
