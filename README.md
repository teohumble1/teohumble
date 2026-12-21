<div align="center">

<img src="header.svg" width="100%" alt="TEOHUMBLE — threat hunter, honeypot operator"/>

[![SOC Wall](https://img.shields.io/badge/LIVE-SOC%20Wall-4dd8ff?style=for-the-badge&logo=cloudflare&logoColor=white&labelColor=040a16)](https://grid.edgedev-biz.net/)
[![Command Deck](https://img.shields.io/badge/3D-Command%20Deck-9beeff?style=for-the-badge&logo=threedotjs&logoColor=white&labelColor=040a16)](https://deck.edgedev-biz.net/)
[![Domain](https://img.shields.io/badge/edgedev--biz.net-040a16?style=for-the-badge&logo=globe&logoColor=4dd8ff)](https://grid.edgedev-biz.net/)

**My honeypots pose as vulnerable VPNs, RDP, VNC and IoT boxes, and catch the bots, exploits and malware that come for them.**<br/>
*Bẫy giả làm VPN, RDP, VNC, thiết bị IoT có lỗ hổng, rồi tóm gọn botnet, exploit và mã độc lao vào.*

</div>

## 🎯 At a glance

<!--GLANCE:START-->
<!-- TODO(owner): display name · target role · contact (email / LinkedIn) -->
| | Number | Check it yourself |
|---|---|---|
| 🛡️ **AbuseIPDB** | **11,174 + 141** attacker IPs reported (2 accounts, not summed) | [341252](https://www.abuseipdb.com/user/341252) · [336362](https://www.abuseipdb.com/user/336362) `PUBLIC` |
| 🦠 **ThreatFox** | **212** malware IOCs · 263 sightings | [tag Teohumble](https://threatfox.abuse.ch/browse/tag/Teohumble/) `PUBLIC` |
| 🔥 **High-threat IPs / week** | **2,786** IPs scored ≥ 80 (17.4% of 15,981 source IPs) | [metrics.json](metrics.json) `AGGREGATE` |
<!--GLANCE:END-->

<sub>PUBLIC = shown by the platform itself. AGGREGATE = from the honeypot's public aggregate feed. Every number: [metrics.json](metrics.json).</sub>

---

## ⚡ What this honeypot does — in plain words

<img src="pipeline.svg" width="100%" alt="How an attack flows through the honeypot"/>

<!--CAPS:START-->
> **In one sentence:** it pretends to be a juicy, vulnerable server, lets the internet's bots attack it, and turns every attack into intelligence that can be blocked, traced and shared.

| | What it does | In plain words | Live number |
|---|---|---|---|
| 🪤 | **Bait** | Pretends to be screen sharing, remote desktop, file sharing, remote shells, TLS/HTTPS and IoT gear across a multi-region sensor network | **2,628,405** sessions / 7d <sub>(misdirected excluded)</sub> |
| 🧠 | **Score** | Every connection gets a 0–100 threat score from the `teobrain` scoring engine ([how](SCORING.md)) | **122,537** sessions · **2,786** IPs scored ≥ 80 |
| 🔗 | **Match** | Cross-checks attackers against C2 servers & blocklists | **272,935** matches |
| 🕵️ | **Trace** | OSINT investigator profiles where each attacker comes from | **15,964** sources profiled · **131** countries |
| 🔎 | **Investigate domains** | Built-in agent looks up suspicious domains: phishing, scam and malware hosting | on demand |
| 🚨 | **React** | Spots coordinated campaigns, not just single bots, and raises alerts | **4,826** alerts |
| 🛰️ | **Watch** | Sentinel monitors Vietnamese websites (schools & government first) for compromise | **19,510** sites · **161** flagged |

<sub>Passive collection only: the honeypot never attacks back. Victim data is never published.</sub>
<!--CAPS:END-->

---

## 🏗️ Architecture

<img src="architecture.svg" width="100%" alt="Architecture: decoy sensors, collector, analysis, outputs, integrity"/>

<sub>High-level only. Sensor configuration, providers, locations and addresses are deliberately not published.</sub>

### 🧠 teobrain: input → output

Every session is labelled and scored 0–100 ([how scoring works](SCORING.md)). **Synthetic examples** in the live record format (documentation IPs and ASNs, no real data). More in [`teobrain-examples.json`](teobrain-examples.json):

| Input (one session) | → Labels | → Threat |
|---|---|:---:|
| SSH login `root` succeeds, then `wget …/bins.sh; sh bins.sh` | `ssh-bruteforce` · `payload-download` · `mirai-loader` | **85** 🔴 |
| VNC `RFB 003.003` handshake, banner only, nothing else | `proto-vnc` · `vnc-handshake` · `recon-banner-grab` | **10** 🟢 |
| HTTPS `POST /p/u/doAuthentication.do` with an oversized login field | `tls` · `cve-exploit:citrixbleed2` | **95** 🔴 |

<sub>≥ 80 = high threat · 40–79 = suspicious · &lt; 40 = low (mostly background scanning). Illustrative only: these examples are not a benchmark.</sub>

---

## 🤖 Teohumble Agent — check before you click

<div align="center">

[![Open the agent](https://img.shields.io/badge/CHECK%20A%20LINK-grid.edgedev--biz.net%2Fagent-5ee7a0?style=for-the-badge&labelColor=040a16)](https://grid.edgedev-biz.net/agent)

</div>

Paste a **link, domain, IP or file hash** and get a verdict in Vietnamese and English, built from:

| Signal | Source |
|---|---|
| 🌍 Global blocklists | URLhaus · OpenPhish · Phishing Army · **ChongLuaDao (VN)** |
| 🪤 First-hand evidence | Has **my honeypot** seen this IP or domain attack? When, how often, which CVEs? |
| 🏷️ Domain profile | Registrar, domain age, hosting country and network, name servers, mail setup |
| 🧭 Plain advice | "Do not open it, download from it or type anything into it.", for non-experts |

**Operator console** (passkey / WebAuthn login, owner only): shared-infrastructure mapping · bait realism · label timeline · versions vs CVE · abuse-mail drafting · operator profiling · world threats · Vietnam focus · reported IPs · system health.

<sub>Passive only: the agent looks things up, it never touches the target.</sub>

---

## 🌐 Recognized by global threat-intel platforms

<!--INTEL:START-->
<div align="center">

<a href="https://www.abuseipdb.com/user/341252"><img src="intel-abuseipdb-2.svg" width="49%" alt="AbuseIPDB account 341252: 11,174 attacker IPs reported (official badge)"></a> <a href="https://www.abuseipdb.com/user/336362"><img src="intel-abuseipdb.svg" width="49%" alt="AbuseIPDB account 336362: 141 attacker IPs reported (official badge)"></a> <a href="https://threatfox.abuse.ch/browse/tag/Teohumble/"><img src="intel-threatfox.svg" width="49%" alt="ThreatFox: 212 malware IOCs (Mirai, Mozi, Hajime, Bashlite), 263 sightings under tag Teohumble"></a> <a href="https://chongluadao.vn"><img src="intel-chongluadao.svg" width="49%" alt="ChongLuaDao.vn: 5,198 scam reports (self-reported)"></a>

</div>

Attackers caught by my sensors don't stay in my logs. They are **reported to global platforms** that SOC teams, firewalls and researchers worldwide use to block threats. Checkable on the platforms themselves: **11,174 + 141 attacker IPs** on AbuseIPDB from two reporter accounts ([341252](https://www.abuseipdb.com/user/341252) and [336362](https://www.abuseipdb.com/user/336362), official contributor badges; the two counts are shown separately because overlap between the accounts has not been checked) and **212 malware IoCs** (Mirai, Mozi, Hajime, Bashlite loaders and C2s caught by my own sensors; 263 sightings) on **abuse.ch ThreatFox** (tag [`Teohumble`](https://threatfox.abuse.ch/browse/tag/Teohumble/)).
<!-- TODO(owner): one sentence on why two AbuseIPDB accounts are used. -->
<sub>PUBLIC = the number shown here is the number the platform itself displays; click the card to check. Internal submission logs are not used for public numbers. Last read from the platforms: 2026-12-21T07:50:20Z.</sub>

🎣 **Anti-phishing for Vietnam:** I hunt scam, phishing and fake-cheat domains and report them to [ChongLuaDao.vn](https://chongluadao.vn), Vietnam's community anti-scam project: **5,198 reports** recorded so far.
<sub>SELF-REPORTED: counted from ChongLuaDao's per-report confirmation emails; the platform has no public per-contributor page to link.</sub>

<p align="center"><sub>verified on:</sub>&nbsp; <a href="https://threatfox.abuse.ch/browse/tag/Teohumble/" title="ThreatFox by abuse.ch: IOCs tagged Teohumble"><img src="https://threatfox.abuse.ch/images/threatfox_logo.svg" alt="ThreatFox by abuse.ch" height="34"></a>&nbsp;&nbsp; <a href="https://www.abuseipdb.com/user/341252" title="AbuseIPDB is an IP address blacklist for webmasters and sysadmins to report IP addresses engaging in abusive behavior on their networks"><img src="https://www.abuseipdb.com/contributor/341252.svg" alt="AbuseIPDB Contributor Badge, account 341252" height="34"></a>&nbsp;&nbsp; <a href="https://www.abuseipdb.com/user/336362" title="AbuseIPDB contributor, account 336362"><img src="https://www.abuseipdb.com/contributor/336362.svg" alt="AbuseIPDB Contributor Badge, account 336362" height="34"></a></p>
<!--INTEL:END-->

---

## ⛓️ Evidence timestamped on Bitcoin (3 of 43 manifests confirmed)

<a href="PROOF.md"><img src="bitcoin-proof.svg" width="100%" alt="3 of 43 evidence manifests confirmed on Bitcoin via OpenTimestamps, blocks 970766-970772; the other 40 are pending and not claimed"></a>

Honeypot evidence manifests are hashed (SHA-256) and anchored to the **Bitcoin blockchain** with [OpenTimestamps](https://opentimestamps.org): proof that **3 of the 43** evidence manifests existed on **2026-10-10** and hasn't been altered since, **without publishing any of it**. Only the hashes are public. Verified with a self-written, stdlib-only verifier.

<sub>Check it yourself: <a href="PROOF.md">PROOF.md</a> lists every hash and merkle root, with links to blocks <a href="https://mempool.space/block/000000000000000000002214b528760fb88c0fdf08558cdc7d9970d1404c37d1">970766</a> · <a href="https://mempool.space/block/0000000000000000000189e85080bb3bf7ec54b568cdb877c1a134aac243d8d3">970769</a> · <a href="https://mempool.space/block/000000000000000000018f79555821f756c4ebf78c40a0874ec62170acd4579e">970771</a> · <a href="https://mempool.space/block/000000000000000000006cdc13961de49fbf65cd86d7dda1cf7dafd5b42677d3">970772</a> on mempool.space.</sub>

---

## 📡 Honeypot network — live

<img src="globe.svg" width="100%" alt="Rotating Earth: where attacks come from"/>

<img src="live.svg" width="100%" alt="Live honeypot telemetry"/>

### 🎮 Command Deck: the 3D operator view

<a href="https://deck.edgedev-biz.net/"><img src="deck.png" width="100%" alt="Command Deck: 3D operator view of the honeypot network (sensor names redacted)"/></a>

<sub>An explorable 3D command room: live globe, per-service attack pads, threat walls. <a href="https://deck.edgedev-biz.net/">Open it live →</a> · sensor names / locations pixelated.</sub>

<details>
<summary>🖥️ SOC Wall screenshot (redacted)</summary>

<a href="https://grid.edgedev-biz.net/"><img src="socwall.png" width="100%" alt="SOC Wall dashboard, redacted: attacker IPs, sensor names and locations, internal agents"/></a>

<sub>Pixelated: attacker IPs, sensor names / locations and internal agents.</sub>
</details>

<details>
<summary>📋 Numbers as text</summary>

<!--STATS:START-->
> Updated automatically from the live SOC Wall · last 7 days unless noted · 2026-12-21T07:42 UTC

| | |
|---|---|
| 🔥 **High-threat IPs (score ≥ 80, 7d)** | **2,786** IPs · 17.4% of all source IPs |
| 🔥 **High-threat sessions (score ≥ 80, 7d)** | **122,537** · 4.6% of all sessions |
| 🎯 **Sessions, misdirected traffic excluded (7d)** | **2,628,405** <sub>(includes low-score scans and banner grabs; all sessions 2,657,009)</sub> |
| 🌍 **Unique source IPs (7d)** | **15,981** · top source countries listed: **25+** |
| 🗄️ **All-time sessions (all traffic)** | **59,252,973** from **134,646** IPs |
| 🧬 **Malware samples / URLs** | **154** samples · **586** URLs · **178** hosts |
| 🔑 **Credentials attempted** | **185,824** |

**Most targeted services:** VNC :5900 · RDP :3389 · HTTPS-alt · Telnet :23 · SMB :445
**Top exploit attempts:** cmd-injection · webshell-drop · gpon-rce · huawei-hg532-rce · jaws-dvr-shell
**Top source countries:** 🇺🇸 US · 🇩🇪 DE · 🇻🇳 VN · 🇸🇪 SE · 🏳️ AE
<!--STATS:END-->

</details>

---

## 🪤 What the honeypot catches

<img src="catches.svg" width="100%" alt="Exploits caught in the wild"/>

<!--CATCH:START-->
**36 distinct exploit labels** caught in the wild · **33,166** exploit attempts (7d)

<sub>Labels, not malware families: 22 of 36 labels map to a specific CVE (21 of them in CISA KEV); the rest are generic behaviour labels, which carry 80.6% of exploit attempts. The top label, `cmd-injection`, alone is 44.0%.</sub>

| Exploit | CVE | Hits (7d) |
|---|---|---:|
| Command injection | — | 14,595 |
| Webshell drop | — | 8,997 |
| GPON router RCE | `CVE-2018-10561` 🔥KEV | 2,493 |
| Huawei HG532 RCE | `CVE-2017-17215` | 1,233 |
| JAWS DVR shell | — | 1,104 |
| Path traversal | — | 882 |
| Shellshock | `CVE-2014-6271` 🔥KEV | 740 |
| curl-pipe-sh dropper | — | 715 |
| Hikvision cmd injection | `CVE-2021-36260` 🔥KEV | 675 |
| Realtek SDK miniigd RCE | `CVE-2014-8361` 🔥KEV | 426 |
| Open-proxy abuse | — | 337 |
| Confluence template RCE | `CVE-2023-22527` 🔥KEV | 305 |
| React2Shell | `CVE-2025-55182` 🔥KEV | 108 |
| Apache HTTP Server Path Traversal Vulner | `CVE-2021-41773` 🔥KEV | 66 |
| Jenkins CLI file read | `CVE-2024-23897` 🔥KEV | 64 |

- 🦠 **Malware collected:** 154 samples · 586 download URLs · 178 C2/loader hosts
- 🤖 **Botnet / tooling seen:** `mirai-loader`, `telnet-bruteforce` · webshell droppers
- 🎭 **Decoys attackers fell for:** screen sharing · remote desktop · file sharing · remote shells · TLS/HTTPS
- 🔑 **185,824 login attempts.** Favourite usernames: `Administrator`, `administrator`, `admin`, `root`, `default`, `Admin`
- 🕵️ **Attacker OPSEC fails:** brute-force tools leaked their own Windows hostnames (`WIN-77EGMHVZM9I`)
<!--CATCH:END-->

---

## 🆕 2026 watchlist — what attackers exploit right now

<!--WATCH:START-->
Actively exploited **2026** CVEs (CISA KEV) against the kind of gear my decoys imitate. 🎯 = already caught by the honeypot.

| Added | CVE | Product | |
|---|---|---|---|
| 2026-12-17 | `CVE-2026-154269` | Drupal Core |  |
| 2026-12-16 | `CVE-2025-29927` | Vercel Next.js | 🎯  |
| 2026-12-16 | `CVE-2026-41225` | F5 BIG-IP |  |
| 2026-12-16 | `CVE-2022-0342` | Zyxel Multiple Firewalls |  |
| 2026-12-16 | `CVE-2026-142383` | Fortinet FortiWeb |  |
| 2026-12-10 | `CVE-2026-147577` | Fortinet FortiAnalyzer and FortiManager |  |
| 2026-12-10 | `CVE-2026-0342` | Palo Alto Networks PAN-OS |  |
| 2026-12-09 | `CVE-2026-145717` | F5 BIG-IP APM |  |
| 2026-12-09 | `CVE-2026-144435` | F5 AI Guardrails and Red Team |  |
| 2026-12-07 | `CVE-2026-145693` | Microsoft Exchange Server |  |
| 2026-11-27 | `CVE-2026-136716` | Drupal Core |  |
| 2026-11-24 | `CVE-2026-132165` | Drupal Core |  |
| 2026-11-09 | `CVE-2026-123158` | OpenBSD OpenSSH |  |
| 2026-11-06 | `CVE-2026-19868` | SonicWall SonicOS SSLVPN |  |
| 2026-11-03 | `CVE-2026-119977` | WordPress Core |  |

<sub>72 matching 2026 KEV entries · source: CISA KEV</sub>
<!--WATCH:END-->

---

## 🗺️ Roadmap — where this is going

| Direction | Already live | Next |
|---|---|---|
| 🧩 **Threat Intelligence Platform** | Link / IP / hash checker ([agent](https://grid.edgedev-biz.net/agent)) · public [`blocklist.txt`](blocklist.txt) · [`latest.json`](latest.json) | Authenticated IOC API for SOC, SIEM and firewalls (STIX 2.1 / TAXII, plain-text feeds) |
| 🧠 **Detection & Scoring Engine** | `teobrain` 0–100 threat score on every session ([SCORING.md](SCORING.md)) | Separate severity and confidence, per-verdict explanations, a measured false-positive rate |
| 🕸️ **Attack Campaign Correlation** | Coordinated-burst alerts (many IPs, one block, minutes apart) · shared-infrastructure mapping | Group IPs, ASNs, domains and IOCs into named, tracked campaigns |
| 🇻🇳 **Vietnam Cyber Threat Map** | Sentinel watching Vietnamese sites · anti-scam reports to ChongLuaDao | A Vietnam-focused threat map: who targets VN, with what, from where |
| 🤖 **Automated SOC** | Alerts · abuse-mail drafting · automatic reporting to AbuseIPDB / ThreatFox | Incident workflow: alert → investigation → response playbooks |

<sub>Status is honest: "Already live" is running today; "Next" is planned, not shipped.</sub>

---

## 🔍 Verify it yourself

Don't trust, verify. Everything below is published openly and checkable against third parties:

| File | What it is |
|---|---|
| [`blocklist.txt`](blocklist.txt) | Attacker IPs (public sample, threat ≥ 50): look any of them up on AbuseIPDB / GreyNoise |
| [`latest.json`](latest.json) | Machine-readable snapshot of the numbers on this page |
| [`history.csv`](history.csv) | One row per refresh day (refreshes are manual, so days without a refresh have no row); git history shows when each number was published |
| [`metrics.json`](metrics.json) | **Single source of truth:** every public number with its definition, window, source and verification level |
| [`METHODOLOGY.md`](METHODOLOGY.md) | How sessions are collected, scored, labelled and redacted, and the limits |
| [`SCORING.md`](SCORING.md) | What the 0–100 score means, label provenance, false positives, known limits |
| [`PRECISION.md`](PRECISION.md) | How the false-positive rate of high scores will be measured (blind review, Wilson 95% CI); no result published until measured |
| [`ATTACK-MAPPING.md`](ATTACK-MAPPING.md) | Public labels mapped to MITRE ATT&CK techniques |
| [`CASE-STUDIES.md`](CASE-STUDIES.md) | Anonymized real cases: campaigns, brute-force OPSEC fails, misdirected traffic |
| [`TEOSEC.md`](TEOSEC.md) | teosec workstation: 31-check self-scorecard with sanitized evidence and honest limits |
| [`PRIVACY.md`](PRIVACY.md) | What is collected, what is published, what is never published |
| [`PROOF.md`](PROOF.md) + `*.manifest.ots` | Evidence manifests timestamped on Bitcoin via OpenTimestamps (blocks 970766–970772, Oct 2026): hashes only, check the merkle roots on mempool.space |

---

## 🛡️ teosec — my hardened workstation

<img src="teosec-stack.svg" width="100%" alt="teosec defense stack: six layers from firmware to app isolation; self-scorecard 22 pass, 8 manual, 1 open of 31"/>

**The other half of my work: the machine I do security work from.** teosec is a Gentoo-based Linux built from verified upstream source, with a custom kernel config and a custom signed UEFI boot stub. I designed it, attacked it myself in 3 red-team rounds (Nov 2026), and fixed the findings (reports kept private).

*Hệ điều hành tự build, tự siết, tự tấn công rồi tự vá: máy mình dùng để làm bảo mật.*

🛰️ **It is also my operations hub:** every system on this page, including the honeypot network, the SOC wall, the agent and the threat-intel reporting, is run and administered from teosec, and every admin session goes over post-quantum-protected SSH. If my own admin machine is weak, everything it manages is weak, so the hardening starts here.

<img src="teosec-ops.svg" width="100%" alt="teosec is the operations hub: every system is administered from it over post-quantum SSH"/>

| Layer | What it enforces |
|---|---|
| 🔐 **Boot & disk** | Secure Boot trusting my own keys (no Microsoft KEK/db) · signed UKI from a custom stub · TPM boot secret against evil-maid · disk unlocks **only** with a FIDO2 key + PIN |
| 👤 **Privilege** | Root needs a **physical hardware-key touch** · daily sudo is a reviewed allow-list · the AI agent runs as its own user with no root and egress only to its API |
| 🧬 **Kernel** | `lockdown=confidentiality` · KSPP options · signed modules only · no kexec / devmem · unknown USB denied · no mic, webcam or Bluetooth |
| 🧅 **Network** | Whole machine through Tor with bridges, **fail-closed** · per-user egress rules · MAC rotation · hybrid post-quantum TLS (X25519MLKEM768) and SSH (mlkem768x25519) · classical SSH fallback refused · Tor bridges limited to hybrid-PQ TLS |
| 📦 **Isolation** | Browser and risky apps in **single-use KVM VMs** · network-less VMs for malware triage · RAM mode |
| 🧱 **Firmware** | SPI flash write-locked + periodic integrity check · Intel ME left with no network path and no OS driver |

**Self-scorecard: 22 PASS · 8 MANUAL · 1 OPEN of 31 checks**, from a read-only script on the real machine → [TEOSEC.md](TEOSEC.md) · [threat model](THREAT-MODEL.md)

**Honest limits:** closed OEM firmware, and the OEM still holds the Secure Boot PK · Intel ME still runs (DMA) · only the risky apps are VM-isolated, not every app like Qubes · Tor's circuit handshake is not post-quantum (only the hop from my ISP is) · CIS/STIG never formally scored · **no external audit yet**.

### 🔮 Preparing for the quantum era

<img src="teosec-pq.svg" width="100%" alt="teosec post-quantum plan month by month, Dec 2026 to Dec 2027: crypto inventory done, SSH classical fallback refused, Tor ISP hop post-quantum; in progress: server-side enforcement, ML-KEM backups, public infra; later: dual signatures, PQ keys; NIST deprecates RSA/ECC 2030, disallows 2035"/>

A large quantum computer would break RSA and elliptic-curve crypto. The real threat is already here: **harvest now, decrypt later**, meaning traffic recorded today can be opened once that computer exists. NIST has published the replacements (ML-KEM, ML-DSA, SLH-DSA, FIPS 203–205) and plans to retire RSA/ECC from 2030. teosec is preparing **before** that day, not after.

**Status Dec 2026: ahead of the month-by-month plan.** The inventory is done and the most urgent "harvest now" paths are closed.

| Area | ✅ Done | 🎯 Goal |
|---|---|---|
| SSH key exchange | Hybrid PQ **only** (mlkem768x25519 / sntrup761x25519); classical fallback refused on every admin host, verified per host | Enforce the same on every server's sshd |
| TLS | Hybrid PQ (X25519MLKEM768) first; scripted downloads warn on classical fallback and can refuse it | Refuse fallback everywhere once mirrors (GitHub, Gentoo) support hybrid |
| SSH keys (admin login) | All admin keys hardware-bound (YubiKey, two per provider); sessions use hybrid PQ key exchange | Add an ML-DSA hybrid key next to the hardware key once servers support it; hardware keys stay ECC until FIDO2 adds PQ |
| Disk encryption | AES-256 (quantum attacks only halve its strength) | Keep 256-bit keys everywhere |
| VPN | Old non-PQ VPN removed | PQ pre-shared key if a VPN returns |
| Backups & files | Symmetric PSK layer (HKDF-SHA256 → ChaCha20-Poly1305) over every exported data chunk; offline backups scrypt + ChaCha20, so recorded copies are not exposed to quantum attacks | Hybrid ML-KEM + X25519 recipients for everything stored long-term |
| Tor | The hop from my ISP is post-quantum: only bridges that negotiate hybrid TLS (X25519MLKEM768) are allowed, verified per bridge | PQ circuit handshakes once upstream Tor ships them |
| Boot chain | Every boot image is measured with SHA-256 into the TPM; the unlock screen proves the chain is unmodified (hash-based, not broken by quantum attacks) | PQ Secure Boot signatures when firmware supports them |
| Public dashboards | Visitor → CDN already negotiates X25519MLKEM768 | Check CDN → origin once the servers are back |
| Signing what I publish | Classical | Dual signatures: classical + ML-DSA |
| Crypto inventory | ✅ Done Dec 2026: disk, boot, SSH per host and per key, TLS, Tor, TPM, browser | Recheck monthly |

<sub>🎯 Goal = planned, not shipped yet. Details: [TEOSEC.md](TEOSEC.md#-post-quantum-roadmap).</sub>


<sub>Self-assessed. The scoring script and internals (users, services, paths, hardware IDs) are deliberately private: Private Core – Public Evidence.</sub>

---

## 🧰 Projects

| Project | What it does |
|---|---|
| 🛰️ **SOC Wall** | Real-time honeypot dashboard: capture → classify → OSINT → blocklist |
| 🧱 [**agent-guard**](https://github.com/teohumble1/agent-guard) | Security gateway for AI agents: prompt-injection defense |
| 🛡️ [**avsuite**](https://github.com/teohumble1/avsuite) | Windows kernel security research suite: minifilter driver |
| 🎙️ [**voxagent**](https://github.com/teohumble1/voxagent) | Voice AI agent |
| 📰 [**vnnews-bot**](https://github.com/teohumble1/vnnews-bot) | Real-time Vietnamese news → Telegram, stdlib-only |
| 🌀 [**predator-fan-control**](https://github.com/teohumble1/predator-fan-control) | Fan control daemon + GTK4 GUI for Acer Predator Helios 18 |

---

## 🔬 Focus

`honeypots` · `threat intelligence` · `OSINT` · `malware triage` · `detection engineering` · `AI agent security` · `Windows kernel` · `Linux hardening`

---

<div align="center">

**Responsible disclosure / contact:** see [`security.txt`](https://grid.edgedev-biz.net/.well-known/security.txt)

<sub>All honeypot data is collected passively from unsolicited traffic. Victim data is never published.</sub><br/>
<sub>© 2026 Teohumble · edgedev-biz.net · content &amp; data licensed <a href="LICENSE.md">CC BY-NC 4.0</a>: credit required, no commercial use.</sub>

</div>
