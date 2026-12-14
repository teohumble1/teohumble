#!/usr/bin/env python3
"""Consistency, privacy and validation tests for the Teohumble showcase repo. Stdlib only.

Run before every upload:   python3 -I test_repo.py
metrics.json is the single source of truth; everything public must agree with it, and nothing
public may leak secrets, sensor details or unverified claims.
"""
import csv
import ipaddress
import json
import os
import re
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))


def rd(name, mode="r"):
    with open(os.path.join(HERE, name), mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


def n(x):
    return f"{int(x):,}"


TEXT_EXT = (".md", ".json", ".csv", ".txt", ".svg", ".py")
FILES = sorted(f for f in os.listdir(HERE) if f.endswith(TEXT_EXT))
M = {m["id"]: m for m in json.loads(rd("metrics.json"))["metrics"]}
V = {k: m["value"] for k, m in M.items()}
README = rd("README.md")


class T1_Metrics(unittest.TestCase):
    def test_schema(self):
        for m in M.values():
            for k in ("id", "value", "window", "definition", "source", "verification", "as_of"):
                self.assertIn(k, m, m.get("id"))
            self.assertIn(m["verification"], {"PUBLIC", "AGGREGATE", "SELF-REPORTED"})
            self.assertIsInstance(m["value"], int, m["id"])
            self.assertGreaterEqual(m["value"], 0, m["id"])
            if m["verification"] == "PUBLIC":
                self.assertTrue(str(m.get("link", "")).startswith("https://"), m["id"])

    def test_internal_arithmetic(self):
        self.assertEqual(V["sessions_7d"] - V["attack_sessions_7d"], V["misdirected_sessions_7d"])
        self.assertLessEqual(V["high_threat_sessions_7d"], V["sessions_7d"])
        self.assertLessEqual(V["high_threat_ips_7d"], V["source_ips_7d"])
        self.assertLessEqual(V["source_ips_7d"], V["all_time_ips"])
        self.assertLessEqual(V["sessions_7d"], V["all_time_sessions"])

    def test_about_matches(self):
        about = json.loads(rd("metrics.json"))["about_suggested"]
        self.assertIn(f"{n(V['abuseipdb_ips_reported_acc2'])} + {V['abuseipdb_ips_reported']} IPs, 2 accounts", about)
        self.assertIn(f"{V['threatfox_iocs']} malware IOCs", about)
        self.assertIn(f"{V['exploit_families_7d']} exploit labels", about)
        self.assertNotIn("exploit families", about)  # they are labels, not malware families
        self.assertLessEqual(len(about), 350)  # GitHub About limit
        self.assertIn("teosec", about)
        self.assertEqual(about, about.strip())


class T2_ReadmeMatchesMetrics(unittest.TestCase):
    def section(self, tag):
        m = re.search(rf"<!--{tag}:START-->(.*?)<!--{tag}:END-->", README, re.S)
        self.assertIsNotNone(m, tag)
        return m.group(1)

    def test_glance(self):
        s = self.section("GLANCE")
        self.assertIn(f"**{n(V['abuseipdb_ips_reported_acc2'])} + {n(V['abuseipdb_ips_reported'])}**", s)
        self.assertIn(f"**{n(V['threatfox_iocs'])}** malware IOCs", s)
        self.assertIn(f"**{n(V['high_threat_ips_7d'])}** IPs scored ≥ 80", s)
        self.assertIn(f"{100 * V['high_threat_ips_7d'] / V['source_ips_7d']:.1f}% of {n(V['source_ips_7d'])}", s)

    def test_stats(self):
        s = self.section("STATS")
        for k in ("attack_sessions_7d", "sessions_7d", "source_ips_7d", "high_threat_sessions_7d", "high_threat_ips_7d",
                  "all_time_sessions", "all_time_ips", "malware_samples", "malware_urls", "malware_hosts",
                  "credentials_attempted"):
            self.assertIn(n(V[k]), s, k)

    def test_caps(self):
        s = self.section("CAPS")
        self.assertIn(f"**{n(V['attack_sessions_7d'])}** sessions / 7d <sub>(misdirected excluded)</sub>", s)
        self.assertNotIn("attack sessions", s)  # includes banner grabs: not all are attacks
        self.assertIn(f"**{n(V['high_threat_sessions_7d'])}** sessions · **{n(V['high_threat_ips_7d'])}** IPs scored", s)
        self.assertIn(f"**{n(V['alerts'])}** alerts", s)

    def test_catch(self):
        s = self.section("CATCH")
        self.assertIn(f"**{V['exploit_families_7d']} distinct exploit labels**", s)
        self.assertIn("Labels, not malware families:", s)
        self.assertIn(f"**{n(V['exploit_attempts_7d'])}** exploit attempts", s)

    def test_intel_public_only(self):
        s = self.section("INTEL")
        self.assertIn(n(V["abuseipdb_ips_reported"]), s)
        self.assertIn(n(V["abuseipdb_ips_reported_acc2"]), s)
        for k in ("abuseipdb_ips_reported", "abuseipdb_ips_reported_acc2"):
            self.assertIn(M[k]["link"], s, k)
        self.assertIn("not been checked", s)  # two accounts: overlap not deduplicated, so not summed
        self.assertIn(n(V["threatfox_sightings"]), s)
        self.assertIn(n(V["threatfox_iocs"]), s)
        if "chongluadao_reports" in V:
            self.assertIn(n(V["chongluadao_reports"]), s)
            self.assertIn("SELF-REPORTED", s)
        for bad in ("accepted", "14,016", "2,139", "LOGGED"):
            self.assertNotIn(bad, s, f"unverifiable intel wording/number: {bad}")


class T3_SvgMatchesMetrics(unittest.TestCase):
    def test_live(self):
        s = rd("live.svg")
        for k in ("attack_sessions_7d", "source_ips_7d", "high_threat_sessions_7d", "all_time_sessions",
                  "malware_samples", "credentials_attempted"):
            self.assertIn(f">{n(V[k])}<", s, k)

    def test_pipeline(self):
        s = rd("pipeline.svg")
        self.assertIn(f">{n(V['attack_sessions_7d'])}<", s)
        self.assertIn(f">{n(V['alerts'])}<", s)

    def test_intel_cards(self):
        self.assertIn(f"{n(V['abuseipdb_ips_reported'])} attacker IPs", rd("intel-abuseipdb.svg"))
        self.assertIn(f"{n(V['abuseipdb_ips_reported_acc2'])} attacker IPs", rd("intel-abuseipdb-2.svg"))
        self.assertIn(f"{n(V['threatfox_iocs'])} malware IOCs", rd("intel-threatfox.svg"))
        self.assertLessEqual(V["threatfox_iocs"], V["threatfox_sightings"])
        for f in ("intel-abuseipdb.svg", "intel-abuseipdb-2.svg", "intel-threatfox.svg"):
            self.assertIn(">PUBLIC · ", rd(f), f)
            self.assertNotIn("LOGGED", rd(f), f)

    def test_all_svgs_valid_and_stamped(self):
        for f in FILES:
            if f.endswith(".svg"):
                s = rd(f)
                ET.fromstring(s)  # raises on malformed XML
                self.assertIn("© Teohumble", s, f)


class T4_OpenData(unittest.TestCase):
    def test_latest_json(self):
        t = json.loads(rd("latest.json"))["totals"]
        self.assertEqual(t["sessions"], V["sessions_7d"])
        self.assertEqual(t["attack_sessions"], V["attack_sessions_7d"])
        self.assertEqual(t["ips"], V["source_ips_7d"])
        self.assertEqual(t["all_time_sessions"], V["all_time_sessions"])

    def test_history_csv(self):
        rows = list(csv.DictReader(rd("history.csv").splitlines()))
        self.assertTrue(rows)
        dates = [r["date"] for r in rows]
        self.assertEqual(dates, sorted(set(dates)), "history.csv dates must be unique and ascending")
        last = rows[-1]
        self.assertEqual(int(last["sessions_7d"]), V["sessions_7d"])
        self.assertEqual(int(last["all_time_sessions"]), V["all_time_sessions"])
        self.assertEqual(int(last["exploit_families"]), V["exploit_families_7d"])

    def test_blocklist(self):
        ips, wm = [], 0
        for line in rd("blocklist.txt").splitlines():
            if not line or line.startswith("#"):
                continue
            ip, _, meta = line.partition("#")
            ip = ip.strip()
            a = ipaddress.ip_address(ip)
            if a in ipaddress.ip_network("192.0.2.0/24"):
                wm += 1
                continue
            self.assertTrue(a.is_global, f"non-public IP in blocklist at entry {len(ips) + 1}")
            self.assertGreaterEqual(int(meta.split()[0]), 50, "threat < 50 in blocklist")
            ips.append(ip)
        self.assertEqual(wm, 1, "exactly one documented TEST-NET watermark")
        self.assertEqual(len(ips), len(set(ips)), "duplicate IPs")
        self.assertEqual(len(ips), V["blocklist_entries"])

    def test_examples_are_synthetic(self):
        doc = ipaddress.ip_network
        nets = [doc("192.0.2.0/24"), doc("198.51.100.0/24"), doc("203.0.113.0/24")]
        ex = json.loads(rd("teobrain-examples.json"))
        for e in ex["examples"]:
            inp = e["input"]
            self.assertTrue(any(ipaddress.ip_address(inp["ip"]) in x for x in nets), "example IP must be RFC 5737")
            asn = int(re.search(r"AS(\d+)", inp["org"]).group(1))
            self.assertTrue(64496 <= asn <= 64511, "example ASN must be RFC 5398")
            self.assertTrue(0 <= e["output"]["threat"] <= 100)


class T5_NoLeaks(unittest.TestCase):
    SECRET = {
        "github token": r"gh[pousr]_[A-Za-z0-9]{30,}", "aws key": r"AKIA[0-9A-Z]{16}",
        "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY",
        "credential assignment": r"(?i)(api[_-]?key|auth[_-]?key|secret|token|password)\s*[=:]\s*['\"][^'\"\s]{8,}",
        "auth header": r"(?i)Authorization:|Bearer [A-Za-z0-9]|X-Api-Key|Auth-Key:",
    }
    INFRA = {
        "sensor/provider name": r"(?i)hetzner|aws-virginia|vn-hcm|helsinki|srv-web-\d",
        "private IP": r"\b(10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+)\b",
        "internal path": r"/root/|/home/teo|/home/teohumble|/home/chung|\.sock\b",
        "internal report": r"BAO-CAO|VIEC-CHO",
        "owner email": r"[A-Za-z0-9._%+-]+@gmail\.com",
    }

    def scan(self, pats, files):
        hits = []
        for f in files:
            s = rd(f)
            for name, rx in pats.items():
                for m in re.finditer(rx, s):
                    hits.append(f"{f}:{s.count(chr(10), 0, m.start()) + 1} {name}")  # location only, never the value
        return hits

    def test_no_secrets(self):
        self.assertEqual(self.scan(self.SECRET, [f for f in FILES if f != "test_repo.py"]), [])

    def test_no_infra_metadata(self):
        self.assertEqual(self.scan(self.INFRA, [f for f in FILES if f != "test_repo.py"]), [])

    def test_no_private_api_paths_in_docs(self):
        docs = [f for f in FILES if f.endswith((".md", ".svg", ".json", ".csv", ".txt"))]
        self.assertEqual(self.scan({"api endpoint": r"edgedev-biz\.net/api/"}, docs), [])

    def test_no_fingerprinting_details(self):
        docs = [f for f in FILES if f.endswith((".md", ".svg"))]
        pats = {"non-standard decoy port": r"(?<![\d,.])(?::|port )(4443|10443|8443)\b",
                "real-time detection line": r"(?i)right now:\*{0,2}\s*detected",
                "exact sensor count": r"\b\d+ sensors\b",
                "named persona": r"(?i)fortigate vpn|globalprotect vpn"}
        self.assertEqual(self.scan(pats, docs), [])


class T6_Claims(unittest.TestCase):
    def test_no_unverified_ai_claims(self):
        # CHANGELOG.md is excluded: it quotes the removed wording to document the removal.
        docs = [f for f in FILES if f.endswith((".md", ".svg", ".json")) and f != "CHANGELOG.md"]
        bad = []
        for f in docs:
            for m in re.finditer(r"(?i)ai-driven|ai-powered|neural|machine[- ]learning|deep learning|self-learning", rd(f)):
                bad.append(f"{f}: {m.group(0)}")
        self.assertEqual(bad, [])

    def test_bitcoin_scope_stated(self):
        p = rd("PROOF.md")
        self.assertIn("3 of the 43", p)
        for f in ("20261010T123210Z.manifest.ots", "20261010T124322Z.manifest.ots", "20261010T131415Z.manifest.ots"):
            self.assertTrue(rd(f, "rb").startswith(b"\x00OpenTimestamps\x00\x00Proof\x00"), f)


class T7_Teosec(unittest.TestCase):
    """teosec section: scorecard arithmetic, no internals, no overclaims."""
    DOCS = ("TEOSEC.md", "THREAT-MODEL.md", "teosec-stack.svg", "teosec-ops.svg", "README.md", "README-CV-1208.md")

    @staticmethod
    def text(f):
        # README: only the teosec section (the honeypot part legitimately names vendors in CVE titles)
        if f == "README.md":
            return README.split("## 🛡️ teosec", 1)[1].split("## 🧰 Projects", 1)[0]
        return rd(f)

    def rows(self):
        return re.findall(r"^\| (\d+|ME) \| [^|]+ \| \**(PASS|MANUAL|OPEN|PARTIAL)\**[¹²³]* \|", rd("TEOSEC.md"), re.M)

    def test_scorecard_arithmetic(self):
        r = self.rows()
        ids = [i for i, _ in r]
        self.assertEqual(ids, [str(i) for i in range(1, 31)] + ["ME"])
        cnt = {k: sum(1 for _, v in r if v == k) for k in ("PASS", "MANUAL", "OPEN", "PARTIAL")}
        total = len(r)
        self.assertIn(f"**{cnt['PASS']} PASS · {cnt['PARTIAL']} PARTIAL · {cnt['OPEN']} OPEN · {cnt['MANUAL']} MANUAL ({total} checks)**", rd("TEOSEC.md"))
        self.assertIn(f"{cnt['PASS']} PASS · {cnt['MANUAL']} MANUAL · {cnt['OPEN']} OPEN of {total} checks", README)
        svg = rd("teosec-stack.svg")
        self.assertIn(f"{cnt['PASS']} pass, {cnt['MANUAL']} manual, {cnt['OPEN']} open of {total}", svg)

    def test_no_internal_identifiers(self):
        pats = {"internal user": r"teoclaude|uid ?1000|skuid",
                "service/unit name": r"teosec-(lyrebird|mac-xoay|gio|spi|ram|vm-tao|vm-job|uki)\b|teosec_fw",
                "local path": r"/etc/teosec|/usr/local/(s?bin|libexec)|/sys/bus/pci|efivars",
                "hardware id": r"(?i)\bHM\d{3}\b|insyde|realtek|0000:00:|00:1f\.\d",
                "kernel version": r"\b\d+\.\d+\.\d+-teosec\b",
                "bridge type": r"(?i)lyrebird|obfs4|snowflake|webtunnel"}
        bad = []
        for f in self.DOCS:
            for name, rx in pats.items():
                if re.search(rx, self.text(f)):
                    bad.append(f"{f}: {name}")
        self.assertEqual(bad, [])

    def test_no_overclaims(self):
        pats = {"exceeds unscored standard": r"(?i)exceeds?\b[^\n|]{0,40}(CIS|STIG|Essential)",
                "exceeds in a tier table": r"(?i)(CIS|STIG|Essential)[^\n]{0,120}\bexceeds?\b",
                "ahead/on par (any order)": r"(?i)\b(ahead of|on par with|better than)\b[^\n]{0,40}(qubes|whonix|tails|CIS|STIG)",
                "ahead of qubes": r"(?i)ahead of qubes",
                "anonymity parity": r"(?i)on par with (whonix|tails)",
                "only my keys": r"(?i)only my (own )?keys",
                "unproven fuzzing": r"(?i)fuzz",
                "every finding": r"(?i)every finding"}
        bad = [f"{f}: {n}" for f in self.DOCS for n, rx in pats.items() if re.search(rx, self.text(f))]
        self.assertEqual(bad, [])

    def test_limits_stated(self):
        t = rd("TEOSEC.md")
        for must in ("not** an external audit", "PK is still held by the OEM", "not formally scored", "OPEN"):
            self.assertIn(must, t)
        self.assertIn("no external audit yet", README)
        self.assertIn('"Plan" is not shipped yet', t)  # PQ roadmap must stay labelled as plans


if __name__ == "__main__":
    unittest.main(verbosity=2)
