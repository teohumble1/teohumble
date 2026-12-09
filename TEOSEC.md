# teosec: self-scorecard (read-only, measured on the real machine)

teosec is my personal hardened Linux workstation: a Gentoo base built from verified upstream source, a custom kernel configuration and a custom signed UEFI boot stub.

This page is a **self-assessment**. A read-only script checks the live machine against a **30-level scale that I defined myself**, ordered from "default desktop" to "nation-state assurance". It is **not** an external audit, and it is **not** a formal CIS or STIG scoring run.

<sub>Private Core – Public Evidence: the scoring script is not published, because it maps internal user names, service names, paths and hardware identifiers. What is published is the check, the result and sanitized evidence. Last run: 2026-12-08 (UTC).</sub>

## Result

**22 PASS · 0 PARTIAL · 1 OPEN · 8 MANUAL (31 checks)**

- **PASS** means the script measured the property on the machine.
- **MANUAL** means a script cannot prove the item. Examples: a standard that was never formally scored, a TPM secret that a human has to look at, or a red-team report that is kept private.
- **OPEN** means the item is not achieved.

| # | Check | Result | Sanitized evidence |
|---|---|---|---|
| 1 | Not a default install | PASS¹ | self-configured kernel |
| 2 | Kept up to date | MANUAL | built from source; update history is local |
| 3 | Firewall default-deny, inbound **and** outbound | PASS | nftables input + output policy drop |
| 4 | Full-disk encryption | PASS | `/` and `/home` on dm-crypt LUKS2 |
| 5 | Daily user has no arbitrary root | PASS | daily user: sudo limited to a reviewed command list + hardware-key touch; AI-agent user: no sudo |
| 6 | Hardware-key MFA | PASS | `pam_u2f` required for sudo |
| 7 | CIS Benchmark Level 1 | MANUAL | not formally scored; see the technical controls below |
| 8 | CIS Benchmark Level 2 | MANUAL | not formally scored |
| 9 | DISA STIG | MANUAL | not formally scored |
| 10 | Essential Eight ML3 | MANUAL | not formally scored (and mainly written for Windows fleets) |
| 11 | Zero trust: per-user network egress | PASS | 6 users with their own outbound chain |
| 12 | Root needs a physical hardware-key touch | PASS² | sudo via `pam_u2f` |
| 13 | Disk unlocks only with FIDO2 + PIN | PASS | every LUKS keyslot on root and home is bound to FIDO2; no password slot |
| 14 | Secure Boot trusts my keys, not Microsoft's | PASS | Secure Boot on; KEK/db contain no Microsoft keys. **PK is still held by the OEM firmware.** |
| 15 | Signed UKI, kernel cmdline inside the signed image | MANUAL | hardened cmdline present; signature checked separately |
| 16 | Anti evil-maid via TPM secret | MANUAL | TPM2 present; the secret is shown at boot and checked by eye |
| 17 | Kernel lockdown + KSPP hardening | PASS | `lockdown=confidentiality`, `INIT_ON_FREE_DEFAULT_ON`, `MODULE_SIG_FORCE`, `HARDENED_USERCOPY`, `RANDOMIZE_BASE`, `BPF_UNPRIV_DEFAULT_OFF`, no `KEXEC`, no `DEVMEM` |
| 18 | Login session sandboxed (blocks user namespaces) | PASS³ | seccomp filter mode active on the graphical session |
| 19 | Eavesdropping hardware removed | PASS | no webcam, no internal mic, no internal Intel WiFi; Bluetooth not built into the kernel |
| 20 | Unknown USB / BadUSB blocked | PASS | `usbcore.authorized_default=2` (only internal devices trusted by default) |
| 21 | Whole machine through Tor, fail-closed | PASS | Tor mode on, Tor running, outbound policy drop |
| 22 | Censorship-resistant bridges | PASS | pluggable-transport bridge built from source, running |
| 23 | Network fingerprint reduction | PASS | MAC rotation + clock sync over Tor (timers active) |
| 24 | RAM mode | PASS³ | `/usr` read-only, RAM-mode service active |
| 25 | Single-use VMs for risky apps | PASS³ | KVM + disposable browser VM + network-less analysis VM tooling present |
| 26 | Self red-team + fix | MANUAL | 3 rounds: 2026-11-16, 11-25, 11-28 (reports private) |
| 27 | BIOS flash write-lock + integrity check | PASS | SPI `BIOS_CONTROL`: BLE, SMM_BWP and BIOS Interface Lock set; periodic flash check |
| 28 | Built from verified source | PASS¹ | OS from upstream source with hash checks; browser = official signed build, run in a VM |
| 29 | Post-quantum hybrid key exchange | PASS | local TLS handshake negotiates `X25519MLKEM768`; SSH offers `mlkem768x25519`; legacy WireGuard config without PSK removed. Tor circuit handshake is upstream (not PQ). |
| 30 | Open firmware + ME disabled + external audit | **OPEN** | closed OEM firmware; no external audit |
| ME | Intel ME has no network path or OS driver | PASS | no MEI driver in the kernel; no Intel NIC attached; consumer chipset without AMT/vPro |

<sub>¹ Asserted by the script, not measured. ² Same check as #6. ³ The script checks that the component is configured and running. It does not prove the effect.</sub>

## Weaknesses the script found, then fixed (2026-12-08)

- `/home` still had a password keyslot. **Fixed:** removed, so `/home` now unlocks only with the hardware key + PIN.
- The daily user had `sudo ALL`. **Fixed:** sudo is limited to a command list whose arguments were reviewed (this closed 3 bypasses), and the AI-agent user no longer has root.
- An old WireGuard config had no pre-shared key, so it was not PQ-hybrid. **Fixed:** keys shredded, config deleted (the VPN had been unused since 2026-11-26).

## Intel ME

- Consumer chipset: no AMT/vPro remote management.
- ME reaches the network only through an Intel NIC, and none is attached (the internal Intel WiFi was removed).
- The kernel has no MEI driver, so the OS does not talk to ME.
- **Still true:** ME runs and can read RAM via DMA. Disabling it fully needs the HAP bit set with an external SPI programmer.

## How it compares (honestly)

| Reference | Where teosec stands |
|---|---|
| Default Windows / macOS / Ubuntu | Beyond: default-deny egress, FIDO2-only disk unlock, owner-key boot, hardened kernel |
| CIS L1/L2 · DISA STIG · Essential Eight | Many technical controls overlap, but **never formally scored**, so no compliance claim |
| NSA owner-controlled Secure Boot / anti evil-maid (Heads-style) | **Partial:** KEK/db are my keys only, there is a TPM boot secret and FIDO2-only unlock; but the OEM keeps the PK and the firmware is closed (Heads uses open firmware) |
| Qubes OS | **Different trade-off.** Qubes isolates every app; teosec isolates only the risky apps I use. teosec enforces owner-key boot, a TPM secret, FIDO2-only unlock and whole-machine fail-closed Tor, which a default Qubes install does not. |
| Whonix / Tails | Routes all traffic through Tor like they do; anonymity **not independently tested**; not amnesic like Tails |
| Nation-state assurance (CC EAL4+, CSfC, audited hardware) | **Not reached:** closed firmware, no external audit |

See also: [THREAT-MODEL.md](THREAT-MODEL.md), which covers what is out there, what teosec blocks and what it can't.
