# Changelog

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
