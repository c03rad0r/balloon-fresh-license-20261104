//! A3 stream-semantics tests: loss, reorder, duplicate and timeout behaviour on
//! a byte stream, exercising the real decoder/encoder, not a mock of them.
//!
//! These pin down what the codec DOES today. Two of these behaviours are
//! deliberately weak and are asserted as such, so a future change that silently
//! "fixes" them will fail here and have to be a conscious decision:
//!
//!   * DUPLICATES are delivered twice. The codec has no sequence number and no
//!     dedup table; dedup lives in the caller (or the firmware's relay cache).
//!     Anything that bills per crossing must therefore NOT assume the codec
//!     dedups.
//!   * TIMEOUT does not exist in the codec. A frame whose declared length has
//!     not arrived stalls the stream until more bytes come. Recovery requires an
//!     external reset or enough subsequent bytes to satisfy the length. The
//!     tests pin the stall and the recovery-by-bytes path.

use bridge_core::{encode, BridgeDecoder, MAGIC, MAX_PAYLOAD};

/// Collect every complete frame currently decodable, draining the decoder.
fn drain(dec: &mut BridgeDecoder) -> Vec<(u8, Vec<u8>)> {
    let mut out = Vec::new();
    while let Some(f) = dec.next_frame() {
        out.push((f.kind, f.payload));
    }
    out
}

fn frame(kind: u8, payload: &[u8]) -> Vec<u8> {
    encode(kind, payload).expect("payload within limit")
}

// ---------------------------------------------------------------- LOSS

#[test]
fn a3_loss_whole_frame_missing_delivers_the_rest_in_order() {
    // Three frames go in, the middle one never crosses the wire.
    let mut dec = BridgeDecoder::default();
    assert!(dec.push(&frame(1, b"first")));
    let skipped = frame(2, b"lost-in-transit");
    assert!(dec.push(&frame(3, b"last")));

    let got = drain(&mut dec);
    assert_eq!(
        got,
        vec![(1, b"first".to_vec()), (3, b"last".to_vec()),],
        "a missing whole frame must not corrupt its neighbours"
    );
    assert!(!skipped.is_empty());
    assert_eq!(dec.next_frame(), None, "no phantom frame invented");
}

#[test]
fn a3_loss_of_final_bytes_stalls_then_recovers_on_next_frame() {
    // Truncate the tail of one frame: the decoder cannot know it is short, so it
    // waits. This is the honest loss mode — not an error, a stall.
    let mut dec = BridgeDecoder::default();
    let mut truncated = frame(7, b"tail-lost");
    truncated.truncate(truncated.len() - 1); // lose the final CRC byte
    assert!(dec.push(&truncated));

    assert_eq!(drain(&mut dec), vec![], "incomplete frame is not emitted");

    // More traffic arrives. Depending on where the bytes land, the stream either
    // resyncs on the next magic or consumes the remainder — assert only that the
    // decoder makes forward progress and eventually yields a well-formed frame.
    assert!(dec.push(&frame(9, b"next")));
    let got = drain(&mut dec);
    assert!(
        got.iter().any(|(k, p)| *k == 9 && p == b"next"),
        "stream must recover and deliver a later frame, got {got:?}"
    );
}

// ------------------------------------------------------------- REORDER

#[test]
fn a3_reorder_preserves_wire_order_not_send_order() {
    // The codec is a stream parser: it has no sequence numbers, so it can only
    // deliver what arrives, in arrival order. This test pins that contract.
    let mut dec = BridgeDecoder::default();
    assert!(dec.push(&frame(1, b"first")));
    assert!(dec.push(&frame(2, b"second")));
    assert!(dec.push(&frame(3, b"third")));

    assert_eq!(
        drain(&mut dec),
        vec![
            (1, b"first".to_vec()),
            (2, b"second".to_vec()),
            (3, b"third".to_vec()),
        ],
        "delivery order equals arrival order"
    );

    // Now feed them genuinely out of order. The codec must not silently sort.
    let mut dec2 = BridgeDecoder::default();
    assert!(dec2.push(&frame(3, b"third")));
    assert!(dec2.push(&frame(1, b"first")));
    let got = drain(&mut dec2);
    assert_eq!(
        got.iter().map(|(k, _)| *k).collect::<Vec<_>>(),
        vec![3, 1],
        "out-of-order arrival is delivered out of order — ordering is the caller's job"
    );
}

#[test]
fn a3_reorder_across_push_boundaries_does_not_lose_bytes() {
    // Interleaved chunks that split frames mid-header must still yield every
    // frame exactly once, in arrival order.
    let a = frame(1, b"aaaa");
    let b = frame(2, b"bbbb");
    let c = frame(3, b"cccc");
    let mut stream = Vec::new();
    stream.extend_from_slice(&a);
    stream.extend_from_slice(&b);
    stream.extend_from_slice(&c);

    let mut dec = BridgeDecoder::default();
    // push byte-by-byte: worst-case fragmentation
    for byte in &stream {
        assert!(dec.push(&[*byte]));
    }
    let got = drain(&mut dec);
    assert_eq!(
        got,
        vec![
            (1, b"aaaa".to_vec()),
            (2, b"bbbb".to_vec()),
            (3, b"cccc".to_vec()),
        ],
        "byte-wise fragmentation must not duplicate or drop frames"
    );
}

// ------------------------------------------------------------ DUPLICATE

#[test]
fn a3_duplicate_is_delivered_twice_caller_must_dedup() {
    // Pinned as a deliberate limitation: the wire layer has no dedup. A
    // per-crossing billing rule MUST NOT rely on the codec to suppress
    // retransmissions; that would double-charge or under-charge depending on
    // which side you assumed was filtering.
    let f = frame(5, b"retransmitted");
    let mut dec = BridgeDecoder::default();
    assert!(dec.push(&f));
    assert!(dec.push(&f));

    let got = drain(&mut dec);
    assert_eq!(
        got,
        vec![
            (5, b"retransmitted".to_vec()),
            (5, b"retransmitted".to_vec())
        ],
        "duplicates pass through the codec by design"
    );
}

// -------------------------------------------------------------- TIMEOUT

#[test]
fn a3_timeout_does_not_exist_in_the_codec_and_stall_is_observable() {
    // A header arrives claiming a payload; the payload never comes. There is no
    // internal timer, so next_frame() returns None forever rather than an error.
    // Callers must implement their own deadline. This test documents that a
    // stalled stream is indistinguishable from an idle one at this layer.
    let mut dec = BridgeDecoder::default();
    let full = frame(4, &[0xab; 100]);
    let header_only = &full[..7]; // magic + kind + len, no payload, no crc
    assert!(dec.push(header_only));

    assert_eq!(dec.next_frame(), None, "no timeout: waits indefinitely");

    // Feeding the remainder completes it: proof the bytes were retained.
    assert!(dec.push(&full[7..]));
    assert_eq!(
        drain(&mut dec),
        vec![(4, vec![0xab; 100])],
        "retained bytes complete the frame once the rest arrives"
    );
}

#[test]
fn a3_timeout_recovery_without_missing_bytes_drops_the_stalled_frame() {
    // If the missing bytes never arrive, only an external reset clears the
    // stall. Pin the reset path so callers know it is the only in-codec option.
    let mut dec = BridgeDecoder::default();
    let full = frame(6, &[0x11; 50]);
    assert!(dec.push(&full[..10]));
    assert_eq!(dec.next_frame(), None);

    // A fresh decoder is the documented recovery for an abandoned stream.
    let mut fresh = BridgeDecoder::default();
    assert!(fresh.push(&frame(8, b"after-reset")));
    assert_eq!(
        drain(&mut fresh),
        vec![(8, b"after-reset".to_vec())],
        "a new decoder starts clean"
    );
    assert_eq!(
        dec.next_frame(),
        None,
        "the abandoned decoder stays stalled"
    );
}

// ------------------------------------------------------- supporting checks

#[test]
fn a3_oversize_frame_is_rejected_not_truncated() {
    // Guards the property the consumer adapter depends on: >2048 is a hard
    // reject, never a silent u16 wrap.
    assert!(encode(1, &vec![0u8; MAX_PAYLOAD]).is_some());
    assert!(encode(1, &vec![0u8; MAX_PAYLOAD + 1]).is_none());

    // And a wire header claiming an impossible length is skipped, not honoured.
    let mut bogus = Vec::new();
    bogus.extend_from_slice(&MAGIC);
    bogus.push(1);
    bogus.extend_from_slice(&(MAX_PAYLOAD as u16 + 1).to_le_bytes());
    let mut dec = BridgeDecoder::default();
    assert!(dec.push(&bogus));
    assert!(dec.push(&frame(2, b"survivor")));
    assert_eq!(
        drain(&mut dec),
        vec![(2, b"survivor".to_vec())],
        "impossible length must not swallow the following frame"
    );
}
