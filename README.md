<div align="center">

<img src="header.svg" width="100%" alt="TEOHUMBLE — threat hunter, honeypot operator"/>

[![SOC Wall](https://img.shields.io/badge/LIVE-SOC%20Wall-4dd8ff?style=for-the-badge&logo=cloudflare&logoColor=white&labelColor=040a16)](https://grid.edgedev-biz.net/)
[![Command Deck](https://img.shields.io/badge/3D-Command%20Deck-9beeff?style=for-the-badge&logo=threedotjs&logoColor=white&labelColor=040a16)](https://deck.edgedev-biz.net/)
[![Domain](https://img.shields.io/badge/edgedev--biz.net-040a16?style=for-the-badge&logo=globe&logoColor=4dd8ff)](https://grid.edgedev-biz.net/)

**My honeypots pose as vulnerable VPNs, RDP, VNC and IoT boxes, and catch the bots, exploits and malware that come for them.**<br/>
*Bẫy giả làm VPN, RDP, VNC, thiết bị IoT có lỗ hổng, rồi tóm gọn botnet, exploit và mã độc lao vào.*

</div>

---

## ⚡ What this honeypot does — in plain words

<img src="pipeline.svg" width="100%" alt="How an attack flows through the honeypot"/>

<!--CAPS:START-->
> **In one sentence:** it pretends to be a juicy, vulnerable server, lets the internet's bots attack it, and turns every attack into intelligence that can be blocked, traced and shared.

| | What it does | In plain words | Live number |
|---|---|---|---|
| 🪤 | **Bait** | Pretends to be FortiGate VPN, GlobalProtect VPN, VNC, RDP, SMB, Redis, Telnet, TLS/HTTPS and IoT gear on 5 sensors | **4,271,534** sessions / 7d |
| 🧠 | **Score** | Every connection gets a 0–100 threat score from the `teobrain` classifier | **94,271** scored ≥ 80 |
| 🔗 | **Match** | Cross-checks attackers against C2 servers & blocklists | **139,279** matches |
| 🕵️ | **Trace** | OSINT investigator profiles where each attacker comes from | **14,931** sources · **131** countries |
| 🔎 | **Investigate domains** | Built-in agent looks up suspicious domains: phishing, scam and malware hosting | on demand |
| 🚨 | **React** | Spots coordinated campaigns, not just single bots, and raises alerts | **4,719** alerts |
| 🛰️ | **Watch** | Sentinel monitors Vietnamese websites (schools & government first) for compromise | **18,566** sites · **144** flagged |

🔴 **Right now:** detected 36 IPs from the same `147.90.219.0/24` block hitting `http:4443` within 15 minutes.

<sub>Passive collection only: the honeypot never attacks back. Victim data is never published.</sub>
<!--CAPS:END-->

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

<a href="https://www.abuseipdb.com/user/336362"><img src="intel-abuseipdb.svg" width="49%" alt="AbuseIPDB: 141 IPs reported"></a> <a href="https://threatfox.abuse.ch/browse/tag/Teohumble/"><img src="intel-threatfox.svg" width="49%" alt="ThreatFox: 263 IOCs accepted into the abuse.ch database"></a> <a href="https://chongluadao.vn"><img src="intel-chongluadao.svg" width="49%" alt="ChongLuaDao.vn: 5,198 scam reports recorded"></a>

</div>

Attackers caught by my sensors don't stay in my logs. They are **reported to global platforms** that SOC teams, firewalls and researchers worldwide use to block threats. My indicators are live in the **abuse.ch ThreatFox** database (tag [`Teohumble`](https://threatfox.abuse.ch/browse/tag/Teohumble/)).

🎣 **Anti-phishing for Vietnam:** I hunt scam, phishing and fake-cheat domains and report them to [ChongLuaDao.vn](https://chongluadao.vn), Vietnam's community anti-scam project: **5,198 reports** recorded and credited by their team so far.

<p align="center"><sub>verified on:</sub>&nbsp; <a href="https://threatfox.abuse.ch/browse/tag/Teohumble/" title="ThreatFox by abuse.ch: IOCs tagged Teohumble"><img src="https://threatfox.abuse.ch/images/threatfox_logo.svg" alt="ThreatFox by abuse.ch" height="34"></a>&nbsp;&nbsp; <a href="https://www.abuseipdb.com/user/336362" title="AbuseIPDB is an IP address blacklist for webmasters and sysadmins to report IP addresses engaging in abusive behavior on their networks"><img src="https://www.abuseipdb.com/contributor/336362.svg" alt="AbuseIPDB Contributor Badge" height="34"></a></p>
<!--INTEL:END-->

---

## 📡 Honeypot network — live

<img src="globe.svg" width="100%" alt="Rotating Earth: where attacks come from"/>

<img src="live.svg" width="100%" alt="Live honeypot telemetry"/>

<details>
<summary>📋 Numbers as text</summary>

<!--STATS:START-->
> Updated automatically from the live SOC Wall · last 7 days unless noted · 2026-12-07T12:42 UTC

| | |
|---|---|
| 🎯 **Sessions captured (7d)** | **4,271,534** |
| 🌍 **Unique attacker IPs (7d)** | **14,932** from **25** countries |
| 🔥 **High-threat sessions (7d)** | **94,271** from **2,975** IPs |
| 🗄️ **All-time sessions** | **53,670,670** from **124,506** IPs |
| 🧬 **Malware samples / URLs** | **161** samples · **193** URLs · **128** hosts |
| 🔑 **Credentials attempted** | **180,441** |

**Most targeted services:** VNC :5900 · RDP :3389 · :4443 · Telnet :23 · :10443
**Top exploit attempts:** webshell-drop · cmd-injection · path-traversal · pipe-to-shell · citrixbleed2
**Top source countries:** 🇺🇸 US · 🇩🇪 DE · 🇻🇳 VN · 🇸🇪 SE · 🇷🇺 RU
<!--STATS:END-->

</details>

---

## 🪤 What the honeypot catches

<img src="catches.svg" width="100%" alt="Exploits caught in the wild"/>

<!--CATCH:START-->
**36 distinct exploit families** caught in the wild · **30,866** exploit attempts (7d)

| Exploit | CVE | Hits (7d) |
|---|---|---:|
| Webshell drop | — | 21,591 |
| Command injection | — | 3,579 |
| Path traversal | — | 1,311 |
| curl-pipe-sh dropper | — | 1,147 |
| CitrixBleed 2 | `CVE-2025-5777` 🔥KEV | 540 |
| React2Shell | `CVE-2025-55182` 🔥KEV | 518 |
| PHP RCE | — | 455 |
| Open-proxy abuse | — | 416 |
| Next.js middleware bypass | `CVE-2025-29927` | 318 |
| Realtek SDK miniigd RCE | `CVE-2014-8361` 🔥KEV | 313 |
| Shellshock | `CVE-2014-6271` 🔥KEV | 174 |
| Exposed Docker API abuse | — | 78 |
| Confluence template RCE | `CVE-2023-22527` 🔥KEV | 59 |
| PAN-OS GlobalProtect RCE | `CVE-2024-3400` 🔥KEV | 57 |
| TBK DVR cmd injection | `CVE-2024-3721` | 55 |

- 🦠 **Malware collected:** 161 samples · 193 download URLs · 128 C2/loader hosts
- 🤖 **Botnet / tooling seen:** `mirai-loader`, `telnet-bruteforce` · webshell droppers
- 🎭 **Decoys attackers fell for:** FortiGate VPN · GlobalProtect VPN · VNC · RDP · SMB · Redis · Telnet · TLS/HTTPS
- 🔑 **180,441 login attempts.** Favourite usernames: `administrator`, `Administrator`, `admin`, `vm_user`, `Admin`, `administrador`
- 🕵️ **Attacker OPSEC fails:** brute-force tools leaked their own Windows hostnames (`WIN-77EGMHVZM9I`, `WIN-GH06AHTDEWS`)
<!--CATCH:END-->

---

## 🆕 2026 watchlist — what attackers exploit right now

<!--WATCH:START-->
Actively exploited **2026** CVEs (CISA KEV) against the kind of gear my decoys imitate. 🎯 = already caught by the honeypot.

| Added | CVE | Product | |
|---|---|---|---|
| 2026-11-27 | `CVE-2026-136716` | Drupal Core |  |
| 2026-11-24 | `CVE-2026-132165` | Drupal Core |  |
| 2026-11-09 | `CVE-2026-123158` | OpenBSD OpenSSH |  |
| 2026-11-06 | `CVE-2026-19868` | SonicWall SonicOS SSLVPN |  |
| 2026-11-03 | `CVE-2026-119977` | WordPress Core |  |
| 2026-10-30 | `CVE-2026-118527` | Ivanti Connect Secure |  |
| 2026-10-30 | `CVE-2026-111357` | Ivanti Connect Secure |  |
| 2026-10-26 | `CVE-2026-109618` | PHP Group PHP |  |
| 2026-10-26 | `CVE-2026-109619` | PHP Group PHP |  |
| 2026-10-16 | `CVE-2025-61624` | Fortinet Multiple Products |  |
| 2026-10-14 | `CVE-2026-0322` | Palo Alto Networks PAN-OS |  |
| 2026-10-13 | `CVE-2026-104935` | Ivanti Connect Secure |  |
| 2026-10-04 | `CVE-2026-88779` | Citrix NetScaler |  |
| 2026-10-01 | `CVE-2026-104286` | Fortinet FortiMail |  |
| 2026-09-27 | `CVE-2026-88772` | Citrix NetScaler |  |

<sub>62 matching 2026 KEV entries · source: CISA KEV</sub>
<!--WATCH:END-->

---

## 🔍 Verify it yourself

Don't trust, verify. Everything below is published openly and checkable against third parties:

| File | What it is |
|---|---|
| [`blocklist.txt`](blocklist.txt) | Attacker IPs (public sample, threat ≥ 50): look any of them up on AbuseIPDB / GreyNoise |
| [`latest.json`](latest.json) | Machine-readable snapshot of the numbers on this page |
| [`history.csv`](history.csv) | One row per refresh; git history shows when each number was published |
| [`METHODOLOGY.md`](METHODOLOGY.md) | How sessions are collected, scored, labelled and redacted, and the limits |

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
