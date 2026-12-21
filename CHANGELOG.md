# Changelog

## 2026-12-20: numbers refreshed, outage note, new push path

### Numbers
- Stats regenerated from the public feed with `update_stats.py` (the README, SVG cards, `metrics.json`, `latest.json`,
  `history.csv` and `blocklist.txt` all come from the same run; `test_repo.py` passes).

### Outage, 2026-12-08 → 2026-12-19 (honest note)
- Network access for part of the honeypot network was suspended by the hosting provider (an account issue, now
  resolved), and several sensors ran out of disk space during that time.
- **Data gap:** three of the five sensors lost between 6 and 9 days of sessions between 9 and 18 December. The
  totals for those days are lower than real traffic; they are **not** back-filled or estimated.
- Fixed 18–19 December: evidence pulled to teosec and verified by hash before anything was deleted on the servers,
  security updates applied on every node, all nodes rebooted and re-checked.

### Tooling
- `update_stats.py`: a forbidden field in the public feed is now flagged only when it **carries data**. The feed keeps
  a `payload` key that is always empty (masked); the old check refused to run on the key name alone.
- From this date, commits are pushed from teosec over Tor with a hardware-key deploy key that can write to this
  repository only. Commits use the GitHub no-reply address and UTC time.

## 2026-12-14: evidence and accuracy pass

### Numbers re-read from the platforms (2026-12-14 05:55–05:59 UTC, official badges / tag page)
- AbuseIPDB account 336362: **141** IPs reported (unchanged). AbuseIPDB account **341252: 10,741** IPs reported (new).
  Both are `PUBLIC` in `metrics.json` (`abuseipdb_ips_reported`, new `abuseipdb_ips_reported_acc2`) with links to the
  user pages. They are **shown separately, not summed**: overlap between the two accounts has not been checked.
- ThreatFox tag `Teohumble`: **212** IOCs, **263** sightings (unchanged). `as_of` now records when the platform
  was read instead of "live".
- New card `intel-abuseipdb-2.svg`. All four intel cards redesigned ("living core" orb style), 2 × 2 layout.

### Accuracy
- `README-CV-1208.md` rewritten to match `TEOSEC.md`: no "Exceeds" CIS/STIG, no "ahead of Qubes", no "on par with
  Whonix/Tails", no fuzzing claim, no "every finding patched"; PK held by the OEM and no external audit stated.
  The old file also named the firmware vendor (hardware identifier), now removed.
- "Attack sessions" relabelled **"sessions (misdirected traffic excluded)"** in README, CAPS, `live.svg`, `pipeline.svg`:
  the count includes low-score scans and banner grabs. Metric id `attack_sessions_7d` kept; definition updated.
- Stronger numbers first: high-threat IPs (2,683 = 20.0% of source IPs) and high-threat sessions (2.6% of all
  sessions) now lead the stats table; new **At a glance** block at the top of the README (generated, `GLANCE` markers).
- "35 exploit families" → **"35 exploit labels"**, with a breakdown line: 23 labels map to a CVE (20 in CISA KEV);
  generic labels carry 90.5% of exploit attempts; `webshell-drop` alone 63.1% (2026-12-07 snapshot).
- `METHODOLOGY.md`: session counts are skewed by a few large sources (one Mirai-family source > 110,000 sessions,
  about 4%, owner review of the 2026-12-07 snapshot); blocklist description corrected (7-day top attackers only);
  `history.csv` described as one row per *refresh* day (refreshes are manual). Network start date: TODO (owner).
- `SCORING.md`: new known limit "reputation vs. behaviour (under review)": some AbuseIPDB reports show banner-grab-only
  sessions with high scores next to reputation labels; being checked in the private engine.
- Bitcoin section heading and alt text now say **3 of 43 manifests confirmed**.

### Design
- `pipeline.svg` and the four intel cards redrawn in a holographic blue style: floating holo icons on glowing
  floor platforms, soft light streaks with eased sparks, glass HUD panels; intel cards use a sphere of light dots
  with an orbit ring. Same numbers and wording.
- Same holographic style for `architecture.svg` (dotted teobrain sphere, holo data stack, glass outputs),
  `bitcoin-proof.svg` (gold glass blocks on a light rail, cyan→gold merkle paths, glowing platforms),
  `globe.svg` (hologram Earth on a platform, glass country panel) and `live.svg` (glass tiles, holo 48h chart).
  The 48h curve in `live.svg` is redrawn from the previously published `live.svg` (API offline); no new numbers.
- Holographic style also for `catches.svg` (glass exploit tiles, KEV badges, glowing bars; the CVE ticker now
  animates with a transform, which fixes it not moving in Chromium), `teosec-stack.svg` and `teosec-ops.svg`
  (same text and scorecard numbers).
- Performance pass (FPS): blur filters removed from every moving element (the browser had to re-blur them each
  frame), one cheap glow filter instead of two blur passes, light streaks drawn without filters, particle spheres
  lighter (about 160 dots, 2 animations each instead of about 300 dots with 4). Animations in architecture/teosec
  cut by about 2/3, file sizes halved. `update_stats.py` applies the same pass on every refresh.
- `teosec-stack.svg`: defense rings drawn as thick glass bands (gradient, inner/outer edges, highlight); layer cards as colour glass with number blocks.

### New documents
- `PRECISION.md`: blind-review procedure for the false-positive rate (random 100–300 sessions ≥ 80, Wilson 95% CI).
  Results table is empty on purpose: nothing has been measured yet.
- `ATTACK-MAPPING.md`: public labels → MITRE ATT&CK (T1595, T1110, T1190, T1059.004, T1505.003, T1105, T1090,
  T1610, T1611). Only labels already public are mapped.

### Safety
- `update_stats.py`: new `check_public_response()`. The refresh **stops before writing anything** if the public API
  response contains operator / payload / hostname / provider / sensor-IP / command fields, or a node name that is not a
  generic `S<n>` label. Only field paths are printed, never values. The collector-side fix is still pending (see below).

### Tests (`test_repo.py`, 26 tests, all OK)
- Changed because the meaning changed: CAPS expects "sessions / 7d (misdirected excluded)" and forbids "attack
  sessions"; CATCH and About expect "exploit labels"; About expects both AbuseIPDB accounts.
- Added: `test_glance`; second AbuseIPDB card and link checks; "not been checked" (no silent summing).
- teosec overclaim test now also scans `README-CV-1208.md` and catches "Exceeds" after the standard's name and
  "ahead of / on par with" in any order. Negative control: the old CV fails 2 tests (overclaims + hardware id).

### Still open
- Public `/api/stats`, grid and deck: collector-side removal of operator activity and real-time payloads is **not
  done yet** (see the 2026-12-08 entry). The API was returning HTTP 503 on 2026-12-14, so it could not be re-checked.
- Honeypot numbers are still the 2026-12-07 snapshot (API down); they will refresh with the next `update_stats.py` run.

## 2026-12-09: teosec section (second half of the showcase)
- New README section "🛡️ teosec — my hardened workstation" (before Projects), `teosec-stack.svg` (static,
  generator kept private), `TEOSEC.md` (31-check self-scorecard, sanitized) and `THREAT-MODEL.md`.
- Toned down versus the draft: no "Exceeds CIS/STIG/Essential Eight" (never formally scored), no "ahead of Qubes",
  no "on par with Whonix/Tails for anonymity", Secure Boot stated as KEK/db-only (the OEM still holds the PK),
  asserted and duplicate checks footnoted, unproven fuzzing claim dropped.
- Scoring script not published: it maps internal users, services, paths and hardware IDs.
- `test_repo.py`: teosec tests (scorecard arithmetic, no internal identifiers, no overclaims).
- Scorecard evidence rewritten in general terms (31 rows kept); post-quantum roadmap added; `teosec-stack.svg` redesigned as concentric defense rings (icons, chips, tick ring).
- New `teosec-pq.svg` (post-quantum readiness timeline); README PQ section shows Done vs Goal; teosec named as the operations hub for the honeypot and the other systems.

## 2026-12-08 (later): ThreatFox shows verified IOC count
- ThreatFox card and README now show **212 malware IOCs** (Mirai, Mozi, Hajime, Bashlite) as listed on the public
  tag page (all reported by account `teohumble`), plus 263 sightings. The count is read from the same public
  table the tag page loads; IOC values are never stored or published. New metric `threatfox_iocs` (PUBLIC).
- The earlier internal-log figure (324) was over-counted by about 50% versus the platform, which confirms the
  decision to publish platform numbers only.
- `test_repo.py`: CHANGELOG excluded from the AI-wording check (it quotes removed wording); ThreatFox IOC checks added.

## 2026-12-08: security-first quality pass (branch `audit/security-quality-2026-12-08`)

Guiding principle: **Private Core – Public Evidence**. Publish only numbers anyone can check, and publish
nothing that helps an attacker fingerprint the sensors.

### Security / operational secrecy
- Removed the real-time **"Right now: …"** campaign line from the README. Live detections let an attacker
  correlate their own probes with this page. The generator helper that parsed the internal alert format
  was removed as well.
- **Blocklist:** only 7-day top attackers are published; real-time "recent" entries were dropped.
- **No exact decoy details:** sensor count removed ("multi-region sensor network"); non-standard ports are
  shown only as `HTTPS-alt`; persona names replaced by generic categories (VPN gateways, remote desktop, …).
- `update_stats.py`: removed a comment that named an internal report file. That name is still in git
  history; low severity (file name only, no content).
- `METHODOLOGY.md` §9: publication delay and privacy, stated explicitly.

### Accuracy (no unverified claims)
- **Intel cards now show only platform-displayed numbers:** AbuseIPDB **141** IPs (official badge) and
  ThreatFox **263** sightings (tag page), both checked 2026-12-08 and tagged `PUBLIC`. The previous
  log-based figures (2,139 / 14,016 / 324) and the wording "accepted by the platform" were removed: the
  logger did not check platform responses.
- ChongLuaDao count is tagged **SELF-REPORTED**, with how it was counted.
- **Removed unverified AI/ML wording:** "AI-driven", "neural scoring", "learning from every attack" (header,
  About suggestion, roadmap). `teobrain` is described as a scoring engine.
- **Attack vs. all sessions:** attack claims now use `attack_sessions` (misdirected traffic excluded). All
  sessions are still shown and labelled as such.
- "25+" countries is explained (the feed lists only the top 25). `history.csv` is described correctly
  (one row per day).
- `architecture.svg`: "Public = aggregates + attacker-IP sample only".
- Fixed `pipeline.svg` numbers losing their thousands separators.

### Single source of truth
- New **`metrics.json`**: every public number with id, value, window, definition, source, verification
  (`PUBLIC` / `AGGREGATE` / `SELF-REPORTED`), as-of date and link. It also holds a generated GitHub
  **About** text (`about_suggested`) that matches the numbers.

### Documentation
- New `SCORING.md`: score bands, label provenance, known limits. Severity and confidence are not
  separated yet, and **the false-positive rate is not measured yet** (stated, not invented).
- New `CASE-STUDIES.md`: 4 anonymized real cases (/24 burst campaign, brute-force hostname leak,
  misdirected TLS traffic excluded as false positives, Mirai-family loader).
- New `PRIVACY.md`: what is collected, published, never published; retention; corrections contact.
- README: links to the new docs and `metrics.json`; examples marked "illustrative, not a benchmark".

### Tests
- New `test_repo.py` (stdlib, `python3 -I test_repo.py`), 21 tests:
  - metrics schema and arithmetic;
  - README / SVG / JSON / CSV agree with `metrics.json`;
  - blocklist validity (public IPs only, threat ≥ 50, no duplicates, one watermark);
  - synthetic examples use RFC 5737 IPs and RFC 5398 ASNs;
  - no secrets, sensor/provider names, private IPs, internal paths or API paths;
  - no fingerprinting details;
  - no unverified AI claims;
  - Bitcoin proof scope.
- **Result on this branch: 21/21 OK.** Negative control: the same tests on the previous `main` →
  13 failures (expected).

### Not changed (needs owner approval or other systems)
- `update_stats.py` stays public (moving it private = owner decision).
- Public `/api/stats`, grid and deck still expose sensor names, operator activity and real-time payloads.
  This must be fixed on the collector (teosec task note).
- `socwall.png`: the dashboard globe renders oval (dashboard bug); kept as-is.
