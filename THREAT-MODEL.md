# Threat model: what gets published is only the tip

What you can read online (CVEs, news, vendor reports) covers attacks that were **detected, patched and cleared for disclosure**. Live operations, unreported zero-days and state-backed tooling usually surface only years later, if ever.

## Why the hidden part is bigger

- **Zero-days are valuable, so they are kept quiet.** A zero-click phone exploit chain sells for millions of USD. Whoever holds one uses it quietly instead of publishing it.
- **Detected ≠ disclosed.** Many incidents are reported only privately, to customers or governments.
- **Good attacks leave no trace.** Implants can live only in RAM or sit in firmware below the OS, where antivirus doesn't see them and a reinstall doesn't remove them.

## Real-world attack layers, and how far teosec gets

| Attack layer | Reality | teosec |
|---|---|---|
| Supply chain (backdoored package or library) | Rising; attackers have spent years embedded in open-source projects | Built from upstream source, hashes and signatures checked, code reviewed before use. **Upstream still has to be trusted.** |
| Browser exploitation | Entry point #1 | Browser runs in a single-use VM that only reaches Tor; a compromise stays stuck in the VM |
| Kernel privilege escalation | New bugs almost every month | User namespaces blocked for the session, lockdown, root needs a hardware-key touch, users split by task |
| Hijacked daily account / prompt-injected AI agent | Software runs with user rights; agents can be tricked | Daily user: reviewed sudo allow-list + hardware-key touch. AI agent: separate user, no root, network only to its own API. |
| Boot tampering / evil maid | Someone with the laptop for a few minutes | Own Secure Boot keys, custom stub, TPM boot secret, LUKS unlocks only with a hardware key |
| Firmware implants (UEFI, SPI) | Survive an OS reinstall | Hardware SPI write-lock + periodic check. **Intel ME and the OEM firmware stay out of reach.** |
| Network surveillance (ISP, DNS) | Sees everything by default | Whole machine through Tor + bridges, fail-closed firewall, MAC rotation, time over Tor |
| Mic / webcam / Bluetooth eavesdropping | Common in spyware | Removed at the device or driver level |
| Fake keystrokes / BadUSB | USB device claims to be a keyboard | Unknown USB blocked; isolated root console that ignores injected input |
| Harvest now, decrypt later (quantum) | Nation-state adversaries | Hybrid post-quantum key exchange on channels I manage (TLS X25519MLKEM768, SSH mlkem768x25519). **Tor's handshake is upstream and not PQ.** |

## Lessons

- Defending only with signatures of known malware fights the **visible** part. Against the hidden part, the answer is to **shrink the attack surface, isolate, and assume breach** (zero trust).
- Nobody blocks everything. The goal is to make attacking you **cost more than you're worth**, and to keep a breach from spreading to the whole machine.
