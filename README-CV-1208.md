# teosec — hardened workstation, compared honestly with public security tiers

A personal security-hardened Linux workstation (Gentoo base built from verified
upstream source, custom UEFI boot stub, custom kernel config), designed by me and
**self red-teamed in three rounds (Nov 2026); the findings from those rounds were fixed** (reports kept private).

## Where teosec stands

Self-assessed by a read-only script against a 30-level scale I defined myself, on the **real machine**:
**22 PASS · 0 PARTIAL · 1 OPEN · 8 MANUAL (31 checks)**. This is **not** an external audit and **not**
a formal CIS or STIG scoring run. Full evidence and limits: [TEOSEC.md](TEOSEC.md).

| Tier | Public reference | Typical users | teosec (self-assessed) |
|---|---|---|---|
| 1 | Default Windows / macOS / Ubuntu | everyone | Hardened well beyond a default install |
| 2 | CIS Benchmark Level 1 / Level 2 | companies | **Not formally scored.** Many of the same technical controls are in place |
| 3 | DISA STIG / Essential Eight ML3 | banks, government, military | **Not formally scored.** Comparable controls exist for boot chain, disk encryption, authentication, network egress |
| 4 | NSA guidance: owner-controlled Secure Boot, anti-evil-maid (Heads-style) | security specialists | **Partly:** Microsoft keys removed from Secure Boot, but **the OEM still holds the PK**; TPM-sealed boot secret; FIDO2-only disk unlock |
| 5 | Qubes OS / Whonix / Tails | journalists, targeted individuals | **Different design, not a replacement:** only the risky apps I use run in single-use VMs (Qubes isolates every app); whole-machine Tor, but not evaluated against Whonix/Tails |
| 6 | Nation-state: Common Criteria EAL4+, NSA CSfC, audited hardware | intelligence agencies | **Not reached:** closed firmware, no external audit |

## What is in place
- **Boot:** custom signed UKI stub; Secure Boot with Microsoft keys removed (the OEM still holds the PK);
  disk unlock = hardware key + PIN only; TPM secret shows the boot chain is unmodified; SPI flash write-locked.
- **Privilege:** root requires a physical hardware-key touch; the daily user's sudo is a reviewed command allow-list;
  the AI agent runs as a separate user with no root and network egress only to its own API;
  isolated root console on its own VT (closed a Wayland keystroke-injection path).
- **Network:** entire machine through Tor via self-built, verified bridges, fail-closed firewall,
  **per-user egress rules**, MAC rotation, time over Tor;
  hybrid post-quantum key exchange on the channels I manage (TLS X25519MLKEM768, SSH mlkem768x25519).
- **Isolation:** browser in single-use KVM VMs built from the host's own verified `/usr`;
  network-less VMs for malware analysis; RAM-only system mode.
- **Offense-driven:** 3 self red-team rounds (LPE, persistence, boot-chain attacks) → fixes.

## Honest limitations
Not VM-per-app for every program like Qubes (only the risky ones I use); firmware is closed OEM,
Intel ME still runs (no network path: no AMT, no Intel NIC, no MEI driver) and **the OEM still holds the Secure Boot PK**;
Tor's own circuit handshake is upstream, not post-quantum; CIS/STIG never formally scored; **no external audit yet**.
