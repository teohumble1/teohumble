# Public labels → MITRE ATT&CK

> Mapping of the honeypot labels that are **already public** (README, [`SCORING.md`](SCORING.md),
> [`latest.json`](latest.json)) to MITRE ATT&CK (Enterprise) techniques. Internal labels, signatures and
> rules are not listed. A label maps to a technique only when the observed behaviour is that technique;
> the mapping describes what the attacker *tried* against a decoy, not a successful compromise.

| Public label(s) | Observed behaviour | ATT&CK technique |
|---|---|---|
| `recon-banner-grab`, `vnc-handshake` | Connects, reads the service banner, leaves | [T1595 Active Scanning](https://attack.mitre.org/techniques/T1595/) |
| `ssh-bruteforce`, `telnet-bruteforce`, `cred-capture`, `vnc-auth`, `rdp-ntlm-auth` | Repeated login attempts with guessed credentials | [T1110 Brute Force](https://attack.mitre.org/techniques/T1110/) |
| `cve-exploit:<name>` with a CVE (e.g. `citrixbleed2`, `shellshock`, `panos-globalprotect`, `react2shell`) | Request matches a known exploit for an internet-facing product | [T1190 Exploit Public-Facing Application](https://attack.mitre.org/techniques/T1190/) |
| `cve-exploit:path-traversal`, `cve-exploit:php-rce` | Generic web exploitation of the decoy application | [T1190 Exploit Public-Facing Application](https://attack.mitre.org/techniques/T1190/) |
| `cve-exploit:cmd-injection` | Shell commands injected through a web parameter | [T1190](https://attack.mitre.org/techniques/T1190/) + [T1059.004 Unix Shell](https://attack.mitre.org/techniques/T1059/004/) |
| `cve-exploit:webshell-drop` | Attempts to write a web shell onto the decoy | [T1505.003 Web Shell](https://attack.mitre.org/techniques/T1505/003/) |
| `payload-download`, `cve-exploit:pipe-to-shell` | `wget`/`curl` of a payload, often piped into `sh` | [T1105 Ingress Tool Transfer](https://attack.mitre.org/techniques/T1105/) + [T1059.004 Unix Shell](https://attack.mitre.org/techniques/T1059/004/) |
| `mirai-loader` | Mirai-family loader sequence after a successful decoy login | [T1105 Ingress Tool Transfer](https://attack.mitre.org/techniques/T1105/) + [T1059.004 Unix Shell](https://attack.mitre.org/techniques/T1059/004/) |
| `cve-exploit:open-proxy-abuse` | Tries to relay traffic through the decoy | [T1090 Proxy](https://attack.mitre.org/techniques/T1090/) |
| `cve-exploit:docker-api-abuse` | Uses an exposed Docker API to start a container | [T1610 Deploy Container](https://attack.mitre.org/techniques/T1610/) |
| `cve-exploit:container-escape` | Tries to break out of a container to the host | [T1611 Escape to Host](https://attack.mitre.org/techniques/T1611/) |

Not mapped on purpose: protocol labels (`proto-vnc`, `proto-rdp`, `tls`), which describe the wire protocol, not an
attacker technique; and reputation labels, which are context, not behaviour.

<sub>ATT&CK® is a registered trademark of The MITRE Corporation. © Teohumble · edgedev-biz.net · CC BY-NC 4.0</sub>
