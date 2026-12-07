# Methodology: how the Teohumble honeypot collects and counts

> How the numbers on this page are produced, what they mean, and their limits.
> Sensor internals are deliberately **not** published: revealing them would let attackers fingerprint and avoid the traps.

## 1. Collection
- A network of internet-facing **sensors** (multi-region) exposes **decoy services** attackers commonly target. Examples are VPN gateways (FortiGate, GlobalProtect personas), RDP, VNC, SMB, Telnet, Redis, TLS/HTTPS and IoT-style web panels.
- The sensors do not advertise themselves; nobody is invited to connect. **Every connection is unsolicited** by definition.
- Each connection becomes a **session**: timestamp, source IP, port and protocol, plus what the client sent (banners, login attempts, request paths, payloads).

## 2. Classification
- Sessions get **labels** such as `proto-vnc`, `cred-capture`, `telnet-bruteforce` or `cve-exploit:<name>`, based on protocol behaviour and exploit signatures.
- Each session gets a **threat score from 0 to 100** from the `teobrain` classifier. "High threat" on this page means a score **≥ 80**.
- Exploit labels are mapped to CVE IDs where the match is certain. CVEs listed in **CISA KEV** (actively exploited) are flagged 🔥KEV.

## 3. Enrichment
- **Threat-intel matching:** attacker IPs and hosts are cross-checked against known C2 servers and blocklists.
- **OSINT:** source IPs are profiled (ASN, organisation, country, reverse DNS, reputation).
- **Campaign detection:** coordinated activity, such as many IPs from one network block hitting the same service within minutes, raises an alert.

## 4. What is counted
| Metric | Meaning |
|---|---|
| Sessions (7d) | Connections received in the last 7 days (rolling window) |
| Attacker IPs (7d) | Distinct source IPs in that window |
| High-threat sessions | Sessions scored ≥ 80 |
| All-time sessions / IPs | Cumulative since the network started |
| Malware samples / URLs / hosts | Files, download URLs and loader/C2 hosts captured from attacker payloads |
| Credentials attempted | Login attempts captured (usernames shown publicly, passwords never) |

## 5. What is excluded or redacted publicly
- Passwords, raw payloads, malware download URLs, sample files and C2 addresses are **redacted** from public views.
- Sensor names, locations and IPs are **not** published.
- **Misdirected traffic** (clients that reached a sensor by mistake, e.g. wrong SNI) is counted separately and not treated as attacks.
- **No victim data** is ever published.

## 6. Sharing
- Attacker IPs are reported to **AbuseIPDB**.
- Indicators of compromise are submitted to **ThreatFox (abuse.ch)** under the tag `Teohumble`.
- Scam and phishing domains are reported to **ChongLuaDao.vn**.

## 6b. Integrity (Bitcoin timestamps)
- Evidence manifests are hashed (SHA-256) and timestamped on Bitcoin with **OpenTimestamps**. Only hashes leave the system, never the evidence.
- Proofs, hashes and merkle roots: [`PROOF.md`](PROOF.md). 3 of 43 manifests are confirmed so far (blocks 970766–970772); the rest are pending and not claimed.

## 7. Verify it yourself
1. Take any IP from [`blocklist.txt`](blocklist.txt) and look it up on AbuseIPDB or GreyNoise. Independent sensors should know it as a scanner or attacker.
2. Open the [ThreatFox tag `Teohumble`](https://threatfox.abuse.ch/browse/tag/Teohumble/) to see submitted IOCs on abuse.ch's own site.
3. Check the Bitcoin anchors in [`PROOF.md`](PROOF.md) against any block explorer.
4. [`history.csv`](history.csv) and [`latest.json`](latest.json) are committed on every refresh. Git history shows when each number was published.

## 8. Limitations
- `blocklist.txt` is a **partial public sample** (top attackers plus recent high-threat sessions), not the full feed.
- Counts are sessions, not unique attacks. One bot can produce thousands of sessions.
- Labels come from signatures. A novel exploit may first appear as a generic label (`cmd-injection`, `webshell-drop`) until a specific signature exists.
- The honeypot is **passive**: it never attacks back.

<sub>© Teohumble · edgedev-biz.net · CC BY-NC 4.0</sub>
