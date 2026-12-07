# Privacy & data policy

## What the sensors collect
Only **unsolicited** connections to decoy services. No one is invited to connect, and the sensors host
no real users or real services. A session holds:
timestamp, source IP and port, protocol, what the client sent (banners, login attempts, request paths,
payloads), and the labels and score added during analysis.

## What is published (this repository)
| Published | Form |
|---|---|
| Totals and rankings | Aggregates only ([`metrics.json`](metrics.json), [`latest.json`](latest.json), [`history.csv`](history.csv)) |
| Attacker IPs | A **partial** 7-day top-attacker sample in [`blocklist.txt`](blocklist.txt), score ≥ 50 |
| Usernames tried | Usernames only, as counts |
| Exploits | Label, CVE (if certain) and hit counts |
| Evidence integrity | SHA-256 hashes anchored on Bitcoin ([`PROOF.md`](PROOF.md)); the evidence itself stays private |

## What is never published
- Passwords, raw payloads, malware files, malware download URLs and C2 addresses
- Sensor names, providers, locations, addresses, ports and configuration
- Operator activity
- **Victim data** of any kind: when a payload contains third-party data, it is never published
- Anything in real time (see the publication delay in [`METHODOLOGY.md`](METHODOLOGY.md) §9)

## Retention
- Raw sessions on the collector are pruned by a scheduled retention job.
- Evidence needed to support abuse reports is archived offline in a hash-chained, tamper-evident form.
  Selected manifests are timestamped on Bitcoin.
- Public aggregates in this repository are kept indefinitely (git history).

## Sharing with third parties
- Attacker IPs: **AbuseIPDB**
- Malware indicators caught by the sensors: **abuse.ch ThreatFox** (tag `Teohumble`)
- Scam and phishing domains: **ChongLuaDao.vn**

## Corrections and contact
To ask for a correction or removal (for example a listed IP that is a reassigned address), use
[`security.txt`](https://grid.edgedev-biz.net/.well-known/security.txt).

<sub>© Teohumble · CC BY-NC 4.0</sub>
