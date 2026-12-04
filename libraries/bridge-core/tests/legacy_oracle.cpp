// Test-only adapter: protocol behavior comes from the actual legacy header.
#include "bridge_protocol.h"
#include <iostream>
#include <string>
#include <vector>

static std::vector<uint8_t> unhex(const std::string& s) {
  std::vector<uint8_t> v;
  if (s != "-") for (size_t i = 0; i < s.size(); i += 2)
    v.push_back(static_cast<uint8_t>(std::stoul(s.substr(i, 2), nullptr, 16)));
  return v;
}
static void hex(const uint8_t* p, size_t n) {
  const char* digits = "0123456789abcdef";
  if (!n) std::cout << '-';
  for (size_t i = 0; i < n; ++i) std::cout << digits[p[i] >> 4] << digits[p[i] & 15];
}
int main() {
  BridgeDecoder decoder;
  std::string op, text;
  while (std::cin >> op) {
    unsigned kind = 0;
    if (op == "E") std::cin >> kind;
    std::cin >> text;
    auto p = unhex(text);
    if (op == "E") {
      uint8_t out[4096];
      auto n = bridgeEncode(kind, p.data(), static_cast<uint16_t>(p.size()), out, sizeof(out));
      if (!n) std::cout << "none"; else hex(out, n);
      std::cout << '\n';
    } else if (op == "P") {
      std::cout << "push " << decoder.push(p.data(), p.size()) << '\n';
      BridgeFrame f;
      while (decoder.next(f)) {
        std::cout << "frame " << unsigned(f.kind) << ' ';
        hex(f.payload, f.len);
        std::cout << '\n';
      }
    } else if (op == "C") {
      CfgPayload c;
      if (!cfgDecode(p.data(), static_cast<uint16_t>(p.size()), c)) std::cout << "none\n";
      else {
        std::cout << unsigned(c.band) << ' ' << c.frequency_hz << ' ' << c.bitrate_kbps
                  << ' ' << int(c.tx_power_dbm) << ' ';
        hex(c.sync_word, 4);
        std::cout << ' ' << c.radio_payload << ' ' << c.relay << ' ' << c.sub_ghz << '\n';
      }
    } else if (op == "X") {
      CfgExtPayload c;
      if (!cfgExtDecode(p.data(), static_cast<uint16_t>(p.size()), c)) std::cout << "none\n";
      else std::cout << c.local_id << ' ' << c.epoch_ms << '\n';
    } else return 2;
  }
}
