# How `teobrain` scores a session

> Public description of the scoring **output** and how to read it. The rules, weights and signatures
> themselves are private (Private Core – Public Evidence): publishing them would let attackers tune
> their traffic to avoid detection.

## 1. What it produces
For every session the engine produces **labels** and a **threat score from 0 to 100**.

| Score | Band | How to read it |
|---|---|---|
| ≥ 80 | 🔴 high | Clear malicious intent: exploit attempt, malware download, credential attack with follow-up |
| 40–79 | 🟠 suspicious | Hostile but not conclusive: brute force without success, unusual probing |
| < 40 | 🟢 low | Background scanning: banner grabs, handshakes, crawlers |

The score measures **how dangerous the observed behaviour is**. It is not a probability, and it is
not a measure of how confident the engine is. See §4.

## 2. Where labels come from (provenance)
| Label family | Example | Source of evidence |
|---|---|---|
| Protocol | `proto-vnc`, `proto-rdp`, `tls` | What the client actually spoke on the wire |
| Behaviour | `cred-capture`, `ssh-bruteforce`, `recon-banner-grab`, `payload-download` | What the client did during the session |
| Exploit signature | `cve-exploit:citrixbleed2` | Request matched a known exploit pattern. A CVE ID is attached **only when the match is certain**, and is flagged 🔥KEV when listed in CISA KEV |
| Tooling / family | `mirai-loader` | Payload or command sequence matches a known malware family's loader |

Intel matches (known C2 servers, blocklists) and OSINT enrichment (ASN, country) are added **next to** the
label set. They are context for an analyst; they are not evidence that this particular session was an attack.

## 3. Examples
See the synthetic examples in [`teobrain-examples.json`](teobrain-examples.json) and the README.
They show the live record format with made-up values. **They are illustrative, not a benchmark.**

## 4. Known limits (honest list)
- **Severity and confidence are mixed in one number.** A low score can mean "harmless" or "not enough data".
  Planned: publish `severity` and `confidence` separately.
- **No per-verdict explanation yet.** Labels show *what* was seen, but not *how much* each label contributed.
- **False-positive rate: not yet measured.** No precision figure is published, because none has been measured.
  The review procedure and an empty results table are in [`PRECISION.md`](PRECISION.md). A number will appear
  there only after a sample has really been hand-reviewed.
- **Reputation vs. behaviour (under review, 2026-12-14).** Some public AbuseIPDB reports show a high score for a
  session whose only behaviour label is `recon-banner-grab`, next to reputation labels such as `known-attacker`.
  §2 says reputation is context, not evidence. Whether reputation currently raises the score (and whether the
  score sent to AbuseIPDB differs from the internal one) is being checked. If it does, this page will describe
  it in general terms and publish the behaviour-only score and high-threat counts next to the current ones.
- **New exploits** may first appear under a generic label (`cmd-injection`, `webshell-drop`) until a specific
  signature exists.
- **Shared infrastructure:** a source IP may be a hijacked device or a shared cloud address, so a high
  score describes the *session*, not the person behind the IP.

## 5. How false positives are handled today
- **Misdirected traffic** (clients that reached a sensor by mistake, for example a wrong TLS SNI) is
  separated from attacks and excluded from attack counts. See case 3 in [`CASE-STUDIES.md`](CASE-STUDIES.md).
- Only sessions with a score ≥ 50 are eligible for the public blocklist, and only as a partial 7-day sample.
- Found an IP that shouldn't be listed? Use the contact in
  [`security.txt`](https://grid.edgedev-biz.net/.well-known/security.txt).

<sub>© Teohumble · CC BY-NC 4.0</sub>
