# teosec — hardened workstation, measured against public security tiers

A personal security-hardened Linux workstation (Gentoo base built from verified
upstream source, custom UEFI boot stub, custom kernel config), designed by me and
**self red-teamed in three rounds (Nov 2026), with every finding patched**.

## Where teosec stands

Scored by a read-only script against a 30-level scale, on the **real machine**:
**22 pass, 0 partial, 1 fail (level 30: open firmware + external audit), 8 manual checks** (31 items).
Full evidence: [TEOSEC.md](TEOSEC.md).

| Tier | Public reference | Typical users | teosec |
|---|---|---|---|
| 1 | Default Windows / macOS / Ubuntu | everyone | **Exceeds** |
| 2 | CIS Benchmark Level 1 / Level 2 | companies | **Exceeds** on the technical controls (no formal scoring run yet) |
| 3 | DISA STIG / Essential Eight ML3 | banks, government, military | **Exceeds** in boot chain, disk encryption, authentication, network egress (no formal scoring run yet) |
| 4 | NSA guidance: owner-controlled Secure Boot, anti-evil-maid (Heads-style) | security specialists | **Meets**: own SB keys only, TPM-sealed boot secret, FIDO2-only disk unlock |
| 5 | Qubes OS / Whonix / Tails | journalists, targeted individuals | **Ahead of Qubes on boot chain and network; every risky app I actually use runs in a single-use VM; on par with Whonix/Tails for anonymity** |
| 6 | Nation-state: Common Criteria EAL4+, NSA CSfC, audited hardware | intelligence agencies | **Approaching at the OS layer**; not reached on firmware and external audit |

## Beyond what the standards require
- **Boot:** custom signed UKI stub, Secure Boot trusting only my keys, stub blocks unsigned kernels;
  disk unlock = hardware key + PIN only; TPM secret proves the boot chain is untouched; SPI flash write-locked.
- **Privilege:** root requires a physical hardware-key touch; the daily user's sudo is a reviewed command allow-list;
  the AI agent runs as a separate user with no root and network egress only to its own API;
  isolated root console on its own VT (closed a Wayland keystroke-injection path).
- **Network:** entire machine through Tor via self-built, verified bridges, fail-closed firewall,
  **per-user egress rules**, MAC rotation, time over Tor;
  hybrid post-quantum key exchange on every channel I manage (TLS X25519MLKEM768, SSH mlkem768x25519).
- **Isolation:** browser in single-use KVM VMs built from the host's own verified `/usr`;
  network-less VMs for malware analysis; RAM-only system mode.
- **Offense-driven:** 3 self red-team rounds (LPE, persistence, boot-chain attacks) → fixes; fuzzing a browser ad-block engine.

## Honest limitations
Not VM-per-app for every program like Qubes (only the risky ones I use); firmware is closed OEM (Insyde),
Intel ME still runs (no network path: no AMT, no Intel NIC, no MEI driver) and OEM keeps the Secure Boot PK;
Tor's own handshake is upstream, not post-quantum; not externally audited.
