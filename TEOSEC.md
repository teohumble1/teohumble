# teosec: self-scorecard (read-only checks on the real machine)

teosec is my personal hardened Linux workstation: a Gentoo base built from verified upstream source, with a custom kernel and a custom signed boot chain.

teosec is also the **operations hub**: the honeypot network, the SOC wall, the agent and the threat-intel reporting are all run and administered from it, and every admin session goes over post-quantum-protected SSH. Admin access is only as strong as the machine it comes from.

<img src="teosec-ops.svg" width="100%" alt="teosec is the operations hub: every system is administered from it over post-quantum SSH"/>

This page is a **self-assessment**. A read-only script checks the live machine against a **30-level scale I defined myself**, which runs from "default desktop" up to "nation-state assurance". It is **not** an external audit, and it is **not** a formal CIS or STIG scoring run.

<sub>Private Core – Public Evidence: the evidence is written in general terms on purpose. The script, the configuration details and the hardware identifiers stay private. Last run: 2026-12-08 (UTC).</sub>

## Result

**22 PASS · 0 PARTIAL · 1 OPEN · 8 MANUAL (31 checks)**

- **PASS** means the script checked the item on the machine.
- **MANUAL** means a script can't prove the item: a standard that was never formally scored, a step a human has to look at, or a private report.
- **OPEN** means the item is not achieved.

| # | Check | Result | Evidence (general) |
|---|---|---|---|
| 1 | Not a default install | PASS¹ | self-configured system and kernel |
| 2 | Kept up to date | MANUAL | built from source; update history kept locally |
| 3 | Firewall default-deny, inbound and outbound | PASS | both directions blocked unless allowed |
| 4 | Full-disk encryption | PASS | system and home encrypted |
| 5 | Daily user has no arbitrary root | PASS | limited admin commands only; the AI agent has none |
| 6 | Hardware-key MFA | PASS | admin actions need a hardware security key |
| 7 | CIS Benchmark Level 1 | MANUAL | not formally scored |
| 8 | CIS Benchmark Level 2 | MANUAL | not formally scored |
| 9 | DISA STIG | MANUAL | not formally scored |
| 10 | Essential Eight ML3 | MANUAL | not formally scored (written mainly for Windows fleets) |
| 11 | Zero trust: per-user network rules | PASS | each account has its own outbound policy |
| 12 | Root needs a physical key touch | PASS² | hardware key required for root |
| 13 | Disk unlocks only with hardware key + PIN | PASS | no password unlock left |
| 14 | Secure Boot with my own keys | PASS | Microsoft keys removed. **PK is still held by the OEM.** |
| 15 | Signed boot image incl. kernel options | MANUAL | signature checked separately |
| 16 | Anti evil-maid via TPM | MANUAL | boot integrity secret checked by eye |
| 17 | Kernel lockdown + hardening | PASS | lockdown on, hardening options enabled, risky features removed |
| 18 | Login session sandboxed | PASS³ | session runs under a syscall filter |
| 19 | Eavesdropping hardware removed | PASS | no camera, no internal mic, no Bluetooth |
| 20 | Unknown USB / BadUSB blocked | PASS | new USB devices are denied by default |
| 21 | Whole machine through Tor, fail-closed | PASS | no traffic leaves if Tor is down |
| 22 | Censorship-resistant bridges | PASS | bridges in use, built from source |
| 23 | Network fingerprint reduction | PASS | hardware address rotation, clock synced privately |
| 24 | RAM mode | PASS³ | read-only system, RAM mode available |
| 25 | Single-use VMs for risky apps | PASS³ | throw-away VMs for the browser and for malware analysis |
| 26 | Self red-team + fix | MANUAL | 3 rounds in Nov 2026 (reports private) |
| 27 | BIOS flash write-lock + integrity check | PASS | flash locked in hardware, checked regularly |
| 28 | Built from verified source | PASS¹ | sources verified before building |
| 29 | Post-quantum key exchange | PASS | hybrid PQ key exchange on TLS and SSH I manage; classical SSH fallback refused; Tor bridges limited to hybrid-PQ TLS (circuit handshake is upstream, not PQ) |
| 30 | Open firmware + ME disabled + external audit | **OPEN** | closed OEM firmware; no external audit |
| ME | Intel ME has no network path or OS driver | PASS | no driver, no Intel network card, no remote-management chipset |

<sub>¹ Asserted by the script, not measured. ² Same check as #6. ³ Confirms the component is set up and running; it does not prove the effect.</sub>

## Weaknesses the script found, then fixed (2026-12-08)

- `/home` still had a password unlock. **Fixed:** removed, so it now opens with the hardware key + PIN only.
- The daily user had unrestricted admin rights. **Fixed:** limited to reviewed commands (3 bypasses closed); the AI agent lost admin rights.
- An old VPN config was not post-quantum. **Fixed:** keys destroyed, config deleted (the VPN had been unused since late November).

## Changes since the last run (2026-12-08 → 2026-12-20)

The 30-level script has **not** been re-run; the table above is still the 2026-12-08 result. Added since then, in general terms:

- **Evidence vault.** Honeypot evidence now lives on a separate encrypted partition. A fragment is copied in only after offline analysis and a byte-for-byte hash match with the copy on the server; only then is the server copy deleted.
- **Certificate Transparency watch.** The project's domains are checked against CT logs over Tor every 6 hours; a certificate from an unexpected CA raises an alert.
- **Firmware check.** The BIOS region read from the flash chip matches the OEM's published firmware image, and the TPM event log for the firmware measurement matches the update capsule. The flash write-lock is confirmed in hardware.
- **Memory.** Full RAM test and a Rowhammer test: 0 errors. Anonymous executable memory and execution from `/tmp` and shared memory are now blocked.
- **Tor bridges.** The bridge client no longer does its own DNS lookups (addresses are pinned and fetched through Tor), and encrypted ClientHello (ECH) is required for CDN-fronted bridges.

## How it compares (honestly)

| Reference | Where teosec stands |
|---|---|
| Default Windows / macOS / Ubuntu | Beyond: default-deny traffic, hardware-key-only disk unlock, own boot keys, hardened kernel |
| CIS · DISA STIG · Essential Eight | Many technical controls overlap, but **never formally scored**, so no compliance claim |
| Owner-controlled Secure Boot / anti evil-maid | **Partial:** own boot keys, TPM check, hardware-key unlock; but the OEM keeps the PK and the firmware is closed |
| Qubes OS | **Different trade-off.** Qubes isolates every app; teosec isolates only the risky ones. teosec enforces own-key boot, a TPM check, hardware-key-only unlock and fail-closed Tor, which a default Qubes install does not. |
| Whonix / Tails | All traffic goes through Tor like theirs; anonymity **not independently tested**; not amnesic like Tails |
| Nation-state assurance | **Not reached:** closed firmware, no external audit |

## 🔮 Post-quantum roadmap

A large enough quantum computer would break RSA and elliptic-curve crypto, which today protects almost every key exchange and signature. The urgent risk is **"harvest now, decrypt later"**: encrypted traffic recorded today can be opened once such a computer exists. NIST has published the replacements (ML-KEM, ML-DSA and SLH-DSA, FIPS 203–205). Its transition draft (IR 8547) deprecates RSA and ECC from 2030 and disallows them from 2035.

**Progress (2026-12-10):** ahead of the month-by-month plan. Step 1 (inventory) done; step 2 done on the client; steps 3, 4 and 6 partly done (see below).

| Area | Today | Plan |
|---|---|---|
| SSH key exchange | ✅ Hybrid PQ only; classical fallback refused on the client, verified on every admin host | Same rule in every server's sshd |
| TLS | ✅ Hybrid PQ (X25519MLKEM768) first; scripted downloads warn on, or refuse, classical fallback | Refuse fallback everywhere once mirrors support hybrid |
| SSH keys (admin login) | Hardware-bound YubiKey keys (ECC), two per provider; session protected by hybrid PQ key exchange | Require a second ML-DSA hybrid key once servers support it |
| VPN | ✅ The old non-PQ VPN was removed | If a VPN comes back: PQ pre-shared key from day one |
| Disk encryption | ✅ Symmetric (AES-256); quantum attacks only halve its strength, so it stays safe | Keep 256-bit keys everywhere |
| Backups & file encryption | ✅ Symmetric PSK layer (HKDF-SHA256 → ChaCha20-Poly1305) over every exported chunk; offline backups scrypt + ChaCha20 | Hybrid ML-KEM + X25519 recipients for anything stored long-term |
| Tor | ✅ ISP-side hop is PQ: only bridges with hybrid TLS are used, each verified; circuit handshake still upstream (not PQ) | Adopt PQ circuits as soon as upstream Tor ships them |
| Boot chain | ✅ SHA-256 measured boot into the TPM; the unlock screen proves the chain is unmodified (hash-based, quantum-safe detection). Firmware signatures are still RSA | Move to PQ Secure Boot once firmware supports it |
| Public dashboards | ✅ Visitor → CDN negotiates X25519MLKEM768 | Verify CDN → origin |
| Code & release signing | Classical | Dual signatures (classical + ML-DSA) on artifacts I publish |
| Crypto inventory | ✅ Done: every disk, boot key, SSH host and key, TLS path, Tor, TPM and browser listed | Recheck monthly (crypto-agility) |

<sub>"Today" is what runs now; "Plan" is not shipped yet. Signatures are a lower priority than key exchange: a signature only has to resist attacks at the moment it is checked, while recorded encrypted traffic can be attacked years later.</sub>

See also: [THREAT-MODEL.md](THREAT-MODEL.md), which covers what is out there, what teosec blocks and what it can't.
