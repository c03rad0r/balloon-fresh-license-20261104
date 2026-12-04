use bridge_core::{encode, BridgeDecoder, CfgExtPayload, CfgPayload};
use std::{
    io::Write,
    path::PathBuf,
    process::{Command, Stdio},
    sync::OnceLock,
};

fn oracle(input: &str) -> String {
    static EXE: OnceLock<PathBuf> = OnceLock::new();
    let exe = EXE.get_or_init(|| {
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
        let dir = std::env::temp_dir().join(format!("bridge-parity-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let exe = dir.join("legacy-oracle");
        let output = Command::new("g++")
            .args(["-std=c++11", "-Wall", "-Wextra", "-Werror"])
            .arg("-I")
            .arg(root.join("../../reference/fips-lr2021/firmware/rp2040-bridge/src"))
            .arg(root.join("tests/legacy_oracle.cpp"))
            .arg("-o")
            .arg(&exe)
            .output()
            .expect("g++ is required for actual legacy-header parity tests");
        assert!(
            output.status.success(),
            "{}",
            String::from_utf8_lossy(&output.stderr)
        );
        exe
    });
    let mut child = Command::new(exe)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    let mut stdin = child.stdin.take().unwrap();
    let input = input.to_owned();
    let writer = std::thread::spawn(move || stdin.write_all(input.as_bytes()).unwrap());
    let output = child.wait_with_output().unwrap();
    writer.join().unwrap();
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    String::from_utf8(output.stdout).unwrap()
}
fn hex(p: &[u8]) -> String {
    if p.is_empty() {
        return "-".into();
    }
    p.iter().map(|b| format!("{b:02x}")).collect()
}
fn wire(kind: u8, p: &[u8]) -> Vec<u8> {
    let s = oracle(&format!("E {kind} {}\n", hex(p)));
    let s = s.trim();
    assert_ne!(s, "none");
    (0..s.len())
        .step_by(2)
        .map(|i| u8::from_str_radix(&s[i..i + 2], 16).unwrap())
        .collect()
}
fn differential(chunks: &[Vec<u8>]) -> String {
    let mut input = String::new();
    let mut actual = String::new();
    let mut decoder = BridgeDecoder::default();
    for chunk in chunks {
        input.push_str(&format!("P {}\n", hex(chunk)));
        actual.push_str(&format!("push {}\n", u8::from(decoder.push(chunk))));
        while let Some(f) = decoder.next_frame() {
            actual.push_str(&format!("frame {} {}\n", f.kind, hex(&f.payload)));
        }
        assert!(
            decoder.next_frame().is_none(),
            "drained decoder must stay drained"
        );
    }
    let expected = oracle(&input);
    assert_eq!(actual, expected, "legacy stream transcript mismatch");
    expected
}

#[test]
fn encode_matches_legacy_including_unknown_kinds_and_boundaries() {
    // Golden pins magic, raw kind, LE length and CRC (not just a roundtrip).
    assert_eq!(wire(9, &[]), [0xa5, 0x5a, 9, 0, 0, 0x0d, 0x52]);
    for (kind, len) in [(0, 0), (1, 1), (11, 15), (128, 256), (255, 2048)] {
        let p: Vec<u8> = (0..len).map(|i| (i * 37) as u8).collect();
        assert_eq!(
            encode(kind, &p),
            Some(wire(kind, &p)),
            "kind={kind} len={len}"
        );
    }
    assert_eq!(oracle(&format!("E 5 {}\n", hex(&vec![0; 2049]))), "none\n");
    assert!(encode(5, &vec![0; 2049]).is_none());
    assert!(
        encode(5, &vec![0; 65536]).is_none(),
        "length must not truncate to u16"
    );
}

#[test]
fn decode_all_split_points_and_bytewise_concatenation() {
    let frame = wire(255, &[0, 0xa5, 0x5a, 0xff, 42]);
    for split in 0..=frame.len() {
        let transcript = differential(&[frame[..split].to_vec(), frame[split..].to_vec()]);
        assert_eq!(transcript.matches("frame 255 ").count(), 1);
    }
    let stream = [wire(0, &[]), frame, wire(11, &[7; 12])].concat();
    differential(std::slice::from_ref(&stream));
    differential(&stream.iter().map(|b| vec![*b]).collect::<Vec<_>>());
    differential(&[wire(6, &vec![0xa5; 2048])]);
}

#[test]
fn corruption_oversize_noise_and_trailing_magic_recover_like_legacy() {
    let good = wire(9, &[]);
    let mut bad_crc = wire(5, &[1, 2, 3]);
    *bad_crc.last_mut().unwrap() ^= 1;
    let mut bad_payload = wire(5, &[1, 2, 3]);
    bad_payload[5] ^= 1;
    let stream = [
        vec![0, 1, 2, 3, 4],
        bad_crc,
        bad_payload,
        vec![0xa5, 0x5a, 5, 1, 8],
        good.clone(),
    ]
    .concat();
    let transcript = differential(&[stream]);
    assert_eq!(transcript.matches("frame ").count(), 1);
    // Legacy retains the last byte while searching, including a split A5 magic.
    let transcript = differential(&[vec![1, 2, 3, 4, 0xa5], good[1..].to_vec()]);
    assert!(transcript.contains("frame 9 -\n"));
    differential(&[vec![0xa5, 0xa5], good[1..].to_vec()]);
    // An incomplete plausible-length frame blocks scanning for embedded frames.
    let pending = [vec![0xa5, 0x5a, 5, 0, 8], good].concat();
    assert!(!differential(&[pending]).contains("frame "));
}

#[test]
fn overflow_drops_buffer_and_incoming_chunk_then_recovers() {
    let good = wire(10, &[]);
    let pending = vec![0xa5, 0x5a, 5, 0, 8];
    let transcript = differential(&[pending, vec![0; 4092], good.clone()]);
    assert_eq!(transcript, "push 1\npush 0\npush 1\nframe 10 -\n");
    differential(&[vec![0; 4097], good.clone()]);
    // Exactly 4096 bytes is accepted, not rejected by an off-by-one check.
    differential(&[vec![0; 4096], good]);
}

#[test]
fn cfg_exact_layout_signed_power_and_flag_masks() {
    for flags in [0, 1, 2, 3, 0xfc, 0xff] {
        let p = [
            0xff, 0x78, 0x56, 0x34, 0x12, 0xcd, 0xab, 0x80, 0x12, 0xad, 0x10, 0x1b, 0xff, 0xff,
            flags,
        ];
        let c = CfgPayload::decode(&p).expect("15-byte config accepted without range filtering");
        let actual = format!(
            "{} {} {} {} {} {} {} {}\n",
            c.band,
            c.frequency_hz,
            c.bitrate_kbps,
            c.tx_power_dbm,
            hex(&c.sync_word),
            c.radio_payload,
            u8::from(c.relay),
            u8::from(c.sub_ghz)
        );
        assert_eq!(actual, oracle(&format!("C {}\n", hex(&p))));
    }
    for len in [0, 14, 16, 256] {
        let p = vec![0; len];
        assert_eq!(oracle(&format!("C {}\n", hex(&p))), "none\n");
        assert!(CfgPayload::decode(&p).is_none(), "len={len}");
    }
}

#[test]
fn cfg_ext_exact_layout_and_full_width_epoch() {
    for p in [
        [0; 12],
        [0xff; 12],
        [0x78, 0x56, 0x34, 0x12, 8, 7, 6, 5, 4, 3, 2, 0x81],
    ] {
        let c = CfgExtPayload::decode(&p).expect("12-byte config extension");
        assert_eq!(
            format!("{} {}\n", c.local_id, c.epoch_ms),
            oracle(&format!("X {}\n", hex(&p)))
        );
    }
    for len in [0, 11, 13, 256] {
        let p = vec![0; len];
        assert_eq!(oracle(&format!("X {}\n", hex(&p))), "none\n");
        assert!(CfgExtPayload::decode(&p).is_none(), "len={len}");
    }
}
