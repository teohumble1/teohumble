# Case studies (anonymized)

Real observations from the honeypot network, taken from the 7-day public aggregate feed of
**2026-12-07**. Prefixes, IPs, sensor details and exact times are removed or rounded. Numbers are the values
seen that day and are not updated automatically.

---

## 1. A coordinated burst from one /24
**Observed:** about 34–40 distinct IPs from **a single /24** hit the same
HTTPS-alt decoy service within **15 minutes**.

**How it was detected:** the campaign rule watches for many sources in one network block targeting one
service inside a short window, and raises an alert. One bot is noise; forty from one block is a campaign.

**Why it matters:** blocking the single IPs is whack-a-mole. The useful indicator is the **block**, and
that block can be reported to the network's owner as one case.

**Not published:** the prefix, the target sensor, exact timestamps.

---

## 2. Brute-force tools that leak their own hostname
**Observed:** RDP credential attacks where the tool sent **its own Windows machine name** as the login
domain. One such hostname (`WIN-GH06…`) alone accounts for **over 26,000** attempts (two usernames);
another (`WIN-77EG…`) adds several thousand more.

**How it was detected:** usernames are parsed into `domain\user`. A default-style `WIN-XXXXXXXXXXX`
"domain" on an internet-facing login is the attacker's own machine, not the target's.

**Why it matters:** that hostname is a stable fingerprint of **the attacker's machine**, even when the
attacker keeps changing IPs. It links sessions that would otherwise look unrelated.

**Not published:** passwords tried.

---

## 3. Misdirected traffic that is not an attack (false-positive control)
**Observed:** about **50,800 TLS sessions** in 7 days from only **58 IPs**, more than **99%** from one
country, almost all asking for the SNI of a **large consumer app store** domain.

**How it was handled:** the requests carry a legitimate SNI that has nothing to do with the decoys, and
they contain no exploit attempt. They are classified as **misdirected** and **excluded from attack
counts**: "attack sessions" in the README is all sessions minus this traffic.

**Interpretation (hedged):** the pattern is consistent with network-level redirection of a popular domain
somewhere upstream of those clients. The cause was **not** investigated further.

**Why it matters:** without this step the public "attack" numbers would be about 2% too high. Counting
honestly is part of the evidence.

---

## 4. Mirai-family loaders
**Observed:** the single most active source of the week made **over 110,000** sessions labelled as a
Mirai-family loader and scored **80**.

**How it was detected:** the command sequence and payload match the Mirai loader family
(`mirai-loader`).

**Why it matters:** Mirai spreads by turning infected devices into new loaders, so a source like this
is often a **compromised device** rather than the operator. It is reported for cleanup rather than
treated as an actor.

**Not published:** the IP (it may be a victim device), the download URL, the binary.

<sub>© Teohumble · CC BY-NC 4.0</sub>
