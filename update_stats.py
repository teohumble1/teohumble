#!/usr/bin/env python3
"""Pull live numbers from the SOC Wall and rewrite the STATS block of README.md.

Stdlib only. Run manually on demand (no scheduled job; history.csv therefore has one row per
refresh day, not one per calendar day). It only reads public aggregate totals and never writes node
names, sensor IPs or sentinel data into the README. Before using the feed it refuses to run if the
public response contains operational fields (see check_public_response).
Every published number is also written to metrics.json (single source of truth); test_repo.py
checks that README / SVG / CSV agree with it.
"""
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request

URL = "https://grid.edgedev-biz.net/api/stats"
README = "README.md"
FLAGS = {"US": "🇺🇸", "DE": "🇩🇪", "VN": "🇻🇳", "SE": "🇸🇪", "RU": "🇷🇺", "NL": "🇳🇱", "CN": "🇨🇳",
         "SG": "🇸🇬", "IN": "🇮🇳", "KR": "🇰🇷", "BG": "🇧🇬", "CA": "🇨🇦", "GB": "🇬🇧", "FR": "🇫🇷",
         "BR": "🇧🇷", "HK": "🇭🇰", "JP": "🇯🇵", "IR": "🇮🇷", "UA": "🇺🇦", "HN": "🇭🇳"}
PORTS = {5900: "VNC", 3389: "RDP", 23: "Telnet", 445: "SMB", 22: "SSH", 80: "HTTP", 443: "HTTPS",
         21: "FTP", 25: "SMTP", 1433: "MSSQL", 3306: "MySQL", 6379: "Redis", 8080: "HTTP-alt"}


def svc(p):
    """Public service label. Well-known ports keep their number; anything else is shown only as a
    generic category, so the README never lists the exact non-standard ports the decoys listen on."""
    p = int(p)
    return f"{PORTS[p]} :{p}" if p in PORTS else "HTTPS-alt"


def n(x):
    return f"{int(x):,}"


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "n/a"


def nctry(d):
    """API returns only the top-25 countries; show '25+' when the list is capped."""
    k = len(d["countries"])
    return f"{k}+" if k >= 25 else str(k)


def clean(s):
    # Attacker-influenced strings: keep only safe characters so nothing can inject markdown/HTML.
    return re.sub(r"[^A-Za-z0-9 ._:+-]", "", str(s))[:40]


def render(d):
    t, i = d["totals"], d["iocs"]
    ports = " · ".join(dict.fromkeys(svc(p) for p, _ in d["ports"][:6]))
    expl = " · ".join(clean(e.split(":", 1)[-1]) for e, _ in d["exploits"][:5])
    ctry = " · ".join(f"{FLAGS.get(c, '🏳️')} {clean(c)}" for c, _ in d["countries"][:5])
    return f"""<!--STATS:START-->
> Updated automatically from the live SOC Wall · last 7 days unless noted · {clean(d.get('generated', ''))[:16]} UTC

| | |
|---|---|
| 🔥 **High-threat IPs (score ≥ 80, 7d)** | **{n(t['high_ips'])}** IPs · {pct(t['high_ips'], t['ips'])} of all source IPs |
| 🔥 **High-threat sessions (score ≥ 80, 7d)** | **{n(t['high'])}** · {pct(t['high'], t['sessions'])} of all sessions |
| 🎯 **Sessions, misdirected traffic excluded (7d)** | **{n(t['attack_sessions'])}** <sub>(includes low-score scans and banner grabs; all sessions {n(t['sessions'])})</sub> |
| 🌍 **Unique source IPs (7d)** | **{n(t['ips'])}** · top source countries listed: **{nctry(d)}** |
| 🗄️ **All-time sessions (all traffic)** | **{n(t['all_time_sessions'])}** from **{n(t['all_time_ips'])}** IPs |
| 🧬 **Malware samples / URLs** | **{n(i['samples'])}** samples · **{n(i['urls'])}** URLs · **{n(i['hosts'])}** hosts |
| 🔑 **Credentials attempted** | **{n(i['creds'])}** |

**Most targeted services:** {ports}
**Top exploit attempts:** {expl}
**Top source countries:** {ctry}
<!--STATS:END-->"""


MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def esc(s):
    return clean(s).replace("&", "&amp;").replace("<", "").replace(">", "")


def live_svg(d):
    """Animated 'LIVE' card in the intel-card style: stat tiles, 48h sparkline, top ports.
    Pure SVG/SMIL, no JS. Everything is visible even where SMIL doesn't run."""
    t, i = d["totals"], d["iocs"]
    W, H = 900, 330
    CY, TX, GR, RD, YL = "#4dd8ff", "#e8fdff", "#5ee7a0", "#ff5f7a", "#ffcd64"
    tiles = [("SESSIONS · 7D", n(t["attack_sessions"]), TX, CY),  # misdirected excluded; not all are attacks
             ("SOURCE IPS · 7D", n(t["ips"]), TX, CY),
             ("HIGH THREAT ≥80", n(t["high"]), "#ff8fa3", RD),
             ("ALL-TIME SESSIONS", n(t["all_time_sessions"]), "#9beeff", "#b18cff"),
             ("MALWARE SAMPLES", n(i["samples"]), YL, YL),
             ("CREDS ATTEMPTED", n(i["creds"]), TX, GR)]
    o = []
    a = o.append
    for k, (label, val, col, acc) in enumerate(tiles):
        x, y = 30 + (k % 3) * 140, 66 + (k // 3) * 74
        b = f"{0.12 * k:.2f}s"
        a(f'<g><animate attributeName="opacity" values="0;1" dur="0.6s" begin="{b}"/>'
          f'<rect x="{x}" y="{y}" width="130" height="64" rx="7" fill="{acc}" fill-opacity="0.06" stroke="{acc}" stroke-opacity="0.35"/>'
          f'<rect x="{x}" y="{y + 10}" width="3" height="44" rx="1.5" fill="{acc}" filter="url(#gl)"/>'
          f'<text x="{x + 14}" y="{y + 22}" font-size="8.5" letter-spacing="1" fill="{acc}" fill-opacity="0.85"{' textLength="106" lengthAdjust="spacingAndGlyphs"' if len(label) * 8.5 * 0.64 + len(label) > 106 else ''}>{label}</text>'
          f'<text x="{x + 14}" y="{y + 49}" font-size="{19 if len(val) <= 8 else 16}" font-weight="700" fill="{col}">{val}</text></g>')

    # 48h sparkline (drop the current, partial hour)
    tl = [c for _, c in d.get("timeline", [])][:-1] or [0, 0]
    x0, x1, y0, y1 = 480, 870, 82, 196
    top = max(tl) or 1
    pts = [(x0 + (x1 - x0) * k / max(1, len(tl) - 1), y1 - (y1 - y0) * v / top) for k, v in enumerate(tl)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    pk = max(range(len(tl)), key=lambda k: tl[k])
    px, py = pts[pk]
    a(f'<text x="{x0}" y="66" font-size="9.5" letter-spacing="2" fill="{CY}" fill-opacity="0.8">SESSIONS / HOUR · LAST 48H</text>')
    for g in range(4):
        gy = y0 + (y1 - y0) * g / 3
        a(f'<line x1="{x0}" y1="{gy:.0f}" x2="{x1}" y2="{gy:.0f}" stroke="{CY}" stroke-opacity="0.08"/>')
    a(f'<polygon points="{x0},{y1} {line} {x1},{y1}" fill="url(#area)"/>')
    a(f'<polyline points="{line}" fill="none" stroke="{CY}" stroke-width="1.8" stroke-linejoin="round" filter="url(#gl)" '
      f'stroke-dasharray="1400" stroke-dashoffset="0"><animate attributeName="stroke-dashoffset" values="1400;0" dur="2s"/></polyline>')
    a(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" fill="{RD}" filter="url(#gl)"><animate attributeName="r" values="3.5;6;3.5" dur="1.6s" repeatCount="indefinite"/></circle>'
      f'<text x="{min(px + 8, x1 - 70):.1f}" y="{max(py - 6, y0 + 8):.1f}" font-size="9.5" fill="#ff8fa3">peak {n(tl[pk])}/h</text>')
    a(f'<circle r="3" fill="{TX}" filter="url(#gl)"><animateMotion dur="6s" repeatCount="indefinite" path="M{line.replace(" ", " L")}"/></circle>')
    a(f'<text x="{x0}" y="{y1 + 14}" font-size="8.5" fill="{CY}" fill-opacity="0.5">-48h</text>'
      f'<text x="{x1}" y="{y1 + 14}" font-size="8.5" text-anchor="end" fill="{CY}" fill-opacity="0.5">now</text>')

    # top ports strip
    ports = d["ports"][:5]
    pt = max((c for _, c in ports), default=1) or 1
    a(f'<text x="30" y="236" font-size="9.5" letter-spacing="2" fill="{CY}" fill-opacity="0.8">MOST TARGETED SERVICES · 7D</text>')
    for k, (p, c) in enumerate(ports):
        x, y = 30 + k * 170, 248
        w = max(4, int(150 * c / pt))
        name = esc(svc(p))
        a(f'<rect x="{x}" y="{y}" width="160" height="52" rx="7" fill="{CY}" fill-opacity="0.05" stroke="{CY}" stroke-opacity="0.25"/>'
          f'<text x="{x + 10}" y="{y + 18}" font-size="11" font-weight="700" fill="{TX}">{name}</text>'
          f'<text x="{x + 150}" y="{y + 18}" font-size="10" text-anchor="end" fill="#9beeff">{n(c)}</text>'
          f'<rect x="{x + 5}" y="{y + 32}" width="150" height="6" rx="3" fill="{CY}" fill-opacity="0.12"/>'
          f'<rect x="{x + 5}" y="{y + 32}" width="{w}" height="6" rx="3" fill="url(#bar)" filter="url(#gl)">'
          f'<animate attributeName="width" values="0;{w}" dur="1.2s" begin="{0.3 + 0.15 * k:.2f}s"/></rect>')

    gen = esc(d.get("generated", ""))[:16].replace("T", " ")
    scan = "".join(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}"/>' for y in range(0, H, 6))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{MONO}" role="img" aria-label="Teohumble honeypot live stats">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#030812"/><stop offset="1" stop-color="#071c33"/></linearGradient>
  <linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CY}" stop-opacity="0.35"/><stop offset="1" stop-color="{CY}" stop-opacity="0"/></linearGradient>
  <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1f8fff"/><stop offset="1" stop-color="{CY}"/></linearGradient>
  <linearGradient id="sh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="0.5" stop-color="#fff" stop-opacity="0.08"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  <filter id="gl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<g stroke="{CY}" stroke-opacity="0.05">{scan}</g>
<rect x="-200" y="0" width="160" height="{H}" fill="url(#sh)" transform="skewX(-20)"><animate attributeName="x" values="-200;1100" dur="6s" repeatCount="indefinite"/></rect>
</g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13" fill="none" stroke="{CY}" stroke-opacity="0.45"/>
<g stroke="{CY}" stroke-width="3" fill="none" filter="url(#gl)"><path d="M10 30 V10 H30"/><path d="M{W - 30} 10 H{W - 10} V30"/><path d="M{W - 10} {H - 30} V{H - 10} H{W - 30}"/><path d="M30 {H - 10} H10 V{H - 30}"/></g>
<circle cx="36" cy="36" r="5" fill="{GR}" filter="url(#gl)"><animate attributeName="opacity" values="1;0.25;1" dur="1.4s" repeatCount="indefinite"/></circle>
<text x="50" y="41" font-size="13" letter-spacing="3" fill="{GR}">LIVE · HONEYPOT TELEMETRY</text>
<text x="{W - 30}" y="41" font-size="10" text-anchor="end" fill="{CY}" fill-opacity="0.6">updated {gen} UTC</text>
<line x1="455" y1="62" x2="455" y2="206" stroke="{CY}" stroke-opacity="0.15"/>
{"".join(o)}
</svg>
'''


# exploit label -> (tên dễ đọc, CVE). Chỉ ghi CVE khi chắc chắn; còn lại để trống.
EXPLOITS = {
    "webshell-drop": ("Webshell drop", ""), "cmd-injection": ("Command injection", ""),
    "path-traversal": ("Path traversal", ""), "pipe-to-shell": ("curl-pipe-sh dropper", ""),
    "citrixbleed2": ("CitrixBleed 2", "CVE-2025-5777"), "citrixbleed": ("CitrixBleed", "CVE-2023-4966"),
    "react2shell": ("React2Shell", "CVE-2025-55182"), "php-rce": ("PHP RCE", ""),
    "open-proxy-abuse": ("Open-proxy abuse", ""), "nextjs-middleware-bypass": ("Next.js middleware bypass", "CVE-2025-29927"),
    "realtek-sdk-miniigd-rce": ("Realtek SDK miniigd RCE", "CVE-2014-8361"), "shellshock": ("Shellshock", "CVE-2014-6271"),
    "docker-api-abuse": ("Exposed Docker API abuse", ""), "panos-globalprotect": ("PAN-OS GlobalProtect RCE", "CVE-2024-3400"),
    "confluence-velocity-rce": ("Confluence template RCE", "CVE-2023-22527"), "tbk-dvr-cmd-injection": ("TBK DVR cmd injection", "CVE-2024-3721"),
    "struts-ognl": ("Apache Struts OGNL", ""), "jenkins-cli-file-read": ("Jenkins CLI file read", "CVE-2024-23897"),
    "ivanti-cs-authbypass": ("Ivanti Connect Secure auth bypass", "CVE-2023-46805"), "fortios-path-traversal": ("FortiOS path traversal", "CVE-2018-13379"),
    "log4shell": ("Log4Shell", "CVE-2021-44228"), "container-escape": ("Container escape", ""),
    "tr064-ntp-injection": ("TR-064 NTP injection (Mirai)", ""), "citrix-adc-traversal": ("Citrix ADC traversal", "CVE-2019-19781"),
    "confluence-setup-bypass": ("Confluence setup bypass", "CVE-2023-22515"), "ivanti-cs-saml-ssrf": ("Ivanti SAML SSRF", "CVE-2024-21893"),
    "jaws-dvr-shell": ("JAWS DVR shell", ""), "gpon-rce": ("GPON router RCE", "CVE-2018-10561"),
    "hikvision-cmd-injection": ("Hikvision cmd injection", "CVE-2021-36260"), "exchange-proxyshell": ("Exchange ProxyShell", "CVE-2021-34473"),
    "huawei-hg532-rce": ("Huawei HG532 RCE", "CVE-2017-17215"), "dahua-auth-bypass": ("Dahua auth bypass", "CVE-2021-33044"),
    "fortios-authbypass": ("FortiOS auth bypass", "CVE-2022-40684"), "apache-cve-2021-41773": ("Apache path traversal", "CVE-2021-41773"),
    "sqli": ("SQL injection", ""), "spring4shell": ("Spring4Shell", "CVE-2022-22965"),
}
# Public persona names are generic categories on purpose: exact products/personas are not published.
PERSONAS = {"persona:fortigate": "VPN gateways", "persona:globalprotect": "VPN gateways", "proto-vnc": "screen sharing",
            "proto-rdp": "remote desktop", "proto-smb": "file sharing", "proto-redis": "databases",
            "telnet-bruteforce": "remote shells", "tls": "TLS/HTTPS"}


CVE_RE = re.compile(r"CVE-(19|20)\d{2}-\d{4,7}", re.I)


def exploit_name(label):
    key = label.split(":", 1)[-1]
    m = CVE_RE.search(key)
    if m:  # honeypot label already names the CVE, e.g. cve-exploit:CVE-2026-109618
        cve = m.group(0).upper()
        return (KEV.get(cve, {}).get("name") or cve, cve)
    return EXPLOITS.get(key, (clean(key), ""))


# ── CISA KEV (Known Exploited Vulnerabilities) ───────────────────────────────
KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
KEV = {}
WATCH = re.compile(r"fortinet|fortios|forti|palo alto|pan-os|globalprotect|citrix|netscaler|ivanti|sonicwall|"
                   r"openssh|mikrotik|\bphp\b|wordpress|drupal|hikvision|dahua|d-link|zyxel|tp-link|realtek|"
                   r"f5|exchange|sharepoint|remote desktop|\bsmb\b|redis|vnc|confluence|jenkins|next\.js|react", re.I)


def load_kev():
    try:
        req = urllib.request.Request(KEV_URL, headers={"User-Agent": "teohumble-profile-updater"})
        with urllib.request.urlopen(req, timeout=90) as r:
            data = json.load(r)
    except Exception as e:  # KEV is optional: profile still renders without it
        print("KEV unavailable:", type(e).__name__)
        return
    for x in data.get("vulnerabilities", []):
        cve = str(x.get("cveID", "")).upper()
        if CVE_RE.fullmatch(cve):
            KEV[cve] = {"added": clean(x.get("dateAdded", ""))[:10],
                        "vendor": clean(x.get("vendorProject", "")), "product": clean(x.get("product", "")),
                        "name": clean(x.get("vulnerabilityName", "")),
                        "ransom": x.get("knownRansomwareCampaignUse") == "Known"}


def render_watch(d):
    year = clean(d.get("generated", ""))[:4] or "2026"
    caught = {exploit_name(l)[1] for l, _ in d["exploits"]}
    items = [(c, x) for c, x in KEV.items()
             if x["added"].startswith(year) and WATCH.search(f'{x["vendor"]} {x["product"]} {x["name"]}')]
    items.sort(key=lambda t: t[1]["added"], reverse=True)
    out = ["<!--WATCH:START-->"]
    if not items:
        out += ["_CISA KEV feed unavailable at last refresh._", "<!--WATCH:END-->"]
        return "\n".join(out)
    out += [f"Actively exploited **{year}** CVEs (CISA KEV) against the kind of gear my decoys imitate. "
            f"🎯 = already caught by the honeypot.", "",
            "| Added | CVE | Product | |", "|---|---|---|---|"]
    for c, x in items[:15]:
        tag = ("🎯 " if c in caught else "") + ("🔒 ransomware" if x["ransom"] else "")
        prod = f'{x["vendor"]} {x["product"]}'.strip()
        if x["product"].lower().startswith(x["vendor"].lower()):
            prod = x["product"]
        out.append(f'| {x["added"]} | `{c}` | {prod} | {tag} |')
    out += ["", f"<sub>{len(items)} matching {year} KEV entries · source: CISA KEV</sub>", "<!--WATCH:END-->"]
    return "\n".join(out)


def render_catches(d):
    ex = d["exploits"]
    total_ex = sum(c for _, c in ex)
    rows = []
    for label, c in ex[:15]:
        name, cve = exploit_name(label)
        kev = " 🔥KEV" if cve in KEV else ""
        rows.append(f"| {esc(name)} | {f'`{cve}`{kev}' if cve else '—'} | {n(c)} |")
    labels = {l for l, _ in d["labels"]} | {l for r in d["recent"] for l in r["labels"]}
    persona = " · ".join(dict.fromkeys(v for k, v in PERSONAS.items() if k in labels))
    families = sorted({clean(a["label"]) for a in d["attackers"] if a.get("label") and not a["label"].startswith("cve-exploit")}
                      | {clean(l) for l in labels if l in ("mirai-loader", "telnet-bruteforce")})
    users = []
    for c, _ in d["creds"][:12]:
        u = clean(c.split(":", 1)[0].split("\\")[-1])
        if u and u not in users:
            users.append(u)
    hosts = sorted({clean(c.split("\\")[0]) for c, _ in d["creds"] if "\\" in c and c.upper().startswith("WIN-")})
    i = d["iocs"]
    out = [
        "<!--CATCH:START-->",
        f"**{len(ex)} distinct exploit labels** caught in the wild · **{n(total_ex)}** exploit attempts (7d)",
        "",
        exploit_breakdown(ex),
        "",
        "| Exploit | CVE | Hits (7d) |", "|---|---|---:|", *rows,
        "",
        f"- 🦠 **Malware collected:** {n(i['samples'])} samples · {n(i['urls'])} download URLs · {n(i['hosts'])} C2/loader hosts",
    ]
    if families:
        out.append(f"- 🤖 **Botnet / tooling seen:** {', '.join(f'`{f}`' for f in families)} · webshell droppers")
    if persona:
        out.append(f"- 🎭 **Decoys attackers fell for:** {persona}")
    out.append(f"- 🔑 **{n(i['creds'])} login attempts.** Favourite usernames: {', '.join(f'`{u}`' for u in users[:6])}")
    if hosts:
        out.append(f"- 🕵️ **Attacker OPSEC fails:** brute-force tools leaked their own Windows hostnames ({', '.join(f'`{h}`' for h in hosts[:3])})")
    out.append("<!--CATCH:END-->")
    return "\n".join(out)


def exploit_breakdown(ex):
    """One honest line: how many labels map to a CVE / KEV, and how much the generic labels weigh."""
    total = sum(int(c) for _, c in ex) or 1
    cves = [exploit_name(l)[1] for l, _ in ex]
    with_cve = sum(1 for c in cves if c)
    in_kev = sum(1 for c in cves if c and c in KEV)
    generic = sum(int(c) for (l, c), cve in zip(ex, cves) if not cve)
    top_l, top_c = ex[0] if ex else ("", 0)
    kev_txt = f"{in_kev} of them in CISA KEV" if KEV else "CISA KEV unavailable at this refresh"
    return (f"<sub>Labels, not malware families: {with_cve} of {len(ex)} labels map to a specific CVE ({kev_txt}); "
            f"the rest are generic behaviour labels, which carry {pct(generic, total)} of exploit attempts. "
            f"The top label, `{clean(top_l.split(':', 1)[-1])}`, alone is {pct(int(top_c), total)}.</sub>")


def catches_svg(d):
    """Grid of exploit 'chips' that light up one after another, with a scrolling CVE ticker."""
    chips = []
    for k, (label, c) in enumerate(d["exploits"][:12]):
        name, cve = exploit_name(label)
        x, y = 24 + (k % 3) * 288, 66 + (k // 3) * 46
        hot = "#ff5f7a" if k < 3 else ("#ffcd64" if k < 6 else "#4dd8ff")
        b = f"{0.35 * k:.2f}s"
        chips.append(
            f'<g><rect x="{x}" y="{y}" width="272" height="36" rx="5" fill="{hot}" fill-opacity="0.07" stroke="{hot}" stroke-opacity="0.45">'
            f'<animate attributeName="fill-opacity" values="0.07;0.32;0.07" dur="4.2s" begin="{b}" repeatCount="indefinite"/></rect>'
            f'<text x="{x + 12}" y="{y + 15}" font-size="12" font-weight="700" fill="#e8fdff">{esc(name)[:30]}</text>'
            f'<text x="{x + 12}" y="{y + 29}" font-size="10" fill="{hot}">{esc(cve) or "in-the-wild"}</text>'
            f'<text x="{x + 262}" y="{y + 23}" font-size="12" text-anchor="end" fill="#9beeff">{n(c)}</text></g>')
    cves = [exploit_name(l)[1] for l, _ in d["exploits"] if exploit_name(l)[1]]
    ticker = "   ◆   ".join(esc(c) for c in cves) or "monitoring"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="300" viewBox="0 0 900 300" font-family="{MONO}" role="img" aria-label="Exploits caught by the Teohumble honeypot">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#030812"/><stop offset="1" stop-color="#06182c"/></linearGradient>
<clipPath id="tk"><rect x="20" y="262" width="860" height="28"/></clipPath></defs>
<rect width="900" height="300" rx="14" fill="url(#bg)"/>
<rect x="1" y="1" width="898" height="298" rx="13" fill="none" stroke="#4dd8ff" stroke-opacity="0.35"/>
<circle cx="38" cy="34" r="5" fill="#ff5f7a"><animate attributeName="opacity" values="1;0.2;1" dur="1s" repeatCount="indefinite"/></circle>
<text x="52" y="39" font-size="14" letter-spacing="3" fill="#ff8fa3">CAUGHT IN THE WILD · {len(d["exploits"])} EXPLOIT LABELS</text>
{"".join(chips)}
<g clip-path="url(#tk)"><text y="281" font-size="12" letter-spacing="1" fill="#4dd8ff" fill-opacity="0.8">{ticker}   ◆   {ticker}
<animate attributeName="x" from="880" to="-2400" dur="40s" repeatCount="indefinite"/></text></g>
</svg>
'''


# ── Rotating Earth ────────────────────────────────────────────────────────────
# Land mask: 3° dot grid (latitude → longitudes of land dots), rasterised from the SOC Wall's own world outline.
LAND_DOTS = json.loads('{"81": [-88.5, -85.5, -82.5, -79.5, -76.5, -73.5, -70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -49.5, -46.5, -43.5, -40.5, -37.5, -34.5, -31.5, -28.5, -25.5, -22.5, -19.5, -16.5, 94.5], "78.0": [-112.5, -100.5, -97.5, -85.5, -82.5, -79.5, -70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -49.5, -46.5, -43.5, -40.5, -37.5, -34.5, -31.5, -28.5, -25.5, -22.5, 13.5, 16.5, 22.5, 100.5], "75.0": [-109.5, -106.5, -100.5, -94.5, -91.5, -88.5, -85.5, -82.5, -55.5, -52.5, -49.5, -46.5, -43.5, -40.5, -37.5, -34.5, -31.5, -28.5, -25.5, -22.5, 58.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 139.5, 142.5, 148.5], "72.0": [-124.5, -121.5, -118.5, -115.5, -112.5, -109.5, -106.5, -100.5, -97.5, -88.5, -85.5, -82.5, -79.5, -76.5, -52.5, -49.5, -46.5, -43.5, -40.5, -37.5, -34.5, -31.5, -28.5, -25.5, 52.5, 70.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 121.5, 124.5, 127.5, 139.5, 142.5, 145.5, 148.5], "69.0": [-163.5, -160.5, -157.5, -154.5, -151.5, -148.5, -145.5, -142.5, -136.5, -115.5, -106.5, -100.5, -97.5, -94.5, -88.5, -79.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -25.5, -22.5, -19.5, -16.5, -13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 37.5, 40.5, 43.5, 46.5, 49.5, 52.5, 55.5, 58.5, 67.5, 73.5, 169.5], "66.0": [-169.5, -85.5, -82.5, -79.5, -76.5, -67.5, -61.5, -58.5, -55.5, -34.5, -31.5, -28.5, -25.5, -13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 37.5, 40.5], "63.0": [-163.5, -160.5, -157.5, -154.5, -151.5, -148.5, -145.5, -142.5, -139.5, -136.5, -133.5, -130.5, -127.5, -124.5, -121.5, -118.5, -115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -94.5, -91.5, -70.5, -49.5, -46.5, -43.5, 7.5, 10.5, 13.5, 16.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 43.5, 46.5, 49.5, 52.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 121.5, 124.5, 127.5, 130.5, 133.5, 136.5, 139.5, 142.5, 145.5, 148.5, 151.5, 154.5, 157.5, 160.5, 163.5, 166.5, 169.5, 172.5, 175.5, 178.5], "60.0": [-166.5, -163.5, -160.5, -157.5, -154.5, -151.5, -148.5, -139.5, -136.5, -133.5, -130.5, -127.5, -124.5, -121.5, -118.5, -115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -76.5, -73.5, -70.5, -64.5, 7.5, 10.5, 13.5, 16.5, 31.5, 34.5, 37.5, 40.5, 43.5, 46.5, 49.5, 52.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 121.5, 124.5, 127.5, 130.5, 133.5, 136.5, 139.5, 142.5, 145.5, 148.5, 151.5, 154.5, 163.5, 166.5], "57.0": [-157.5, -154.5, -130.5, -127.5, -124.5, -121.5, -118.5, -115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -94.5, -91.5, -76.5, -73.5, -70.5, -67.5, -64.5, -61.5, -4.5, 13.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 43.5, 46.5, 49.5, 52.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 121.5, 124.5, 127.5, 130.5, 133.5, 136.5, 157.5, 160.5], "54.0": [-127.5, -124.5, -121.5, -118.5, -115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -94.5, -91.5, -88.5, -85.5, -82.5, -76.5, -73.5, -70.5, -67.5, -64.5, -61.5, -58.5, -7.5, -1.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 43.5, 46.5, 49.5, 52.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 121.5, 124.5, 127.5, 130.5, 133.5, 136.5, 139.5, 142.5, 157.5], "51.0": [-127.5, -124.5, -121.5, -118.5, -115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -94.5, -91.5, -88.5, -85.5, -82.5, -79.5, -76.5, -73.5, -70.5, -67.5, -64.5, -61.5, -4.5, -1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 43.5, 46.5, 49.5, 52.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 121.5, 124.5, 127.5, 130.5, 133.5, 136.5, 139.5, 142.5], "48.0": [-124.5, -121.5, -118.5, -115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -94.5, -91.5, -88.5, -85.5, -82.5, -79.5, -76.5, -73.5, -70.5, -67.5, -58.5, -55.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 43.5, 46.5, 49.5, 52.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 121.5, 124.5, 127.5, 130.5, 133.5, 136.5, 139.5, 142.5], "45.0": [-121.5, -118.5, -115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -94.5, -91.5, -88.5, -85.5, -82.5, -79.5, -76.5, -73.5, -70.5, -67.5, -64.5, 1.5, 4.5, 7.5, 10.5, 16.5, 19.5, 22.5, 25.5, 28.5, 34.5, 37.5, 40.5, 43.5, 46.5, 52.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 121.5, 124.5, 127.5, 130.5, 133.5, 136.5, 142.5], "42.0": [-121.5, -118.5, -115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -94.5, -91.5, -88.5, -85.5, -82.5, -79.5, -76.5, -73.5, -7.5, -4.5, -1.5, 1.5, 13.5, 19.5, 22.5, 25.5, 34.5, 43.5, 46.5, 52.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 121.5, 124.5, 127.5], "39.0": [-121.5, -118.5, -115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -94.5, -91.5, -88.5, -85.5, -82.5, -79.5, -76.5, -7.5, -4.5, -1.5, 16.5, 22.5, 28.5, 31.5, 34.5, 37.5, 40.5, 43.5, 46.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 127.5], "36.0": [-121.5, -118.5, -115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -94.5, -91.5, -88.5, -85.5, -82.5, -79.5, -76.5, 1.5, 4.5, 7.5, 10.5, 37.5, 40.5, 43.5, 46.5, 49.5, 52.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 127.5, 136.5, 139.5], "33.0": [-115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -94.5, -91.5, -88.5, -85.5, -82.5, -79.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 37.5, 40.5, 43.5, 46.5, 49.5, 52.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 130.5], "30.0": [-115.5, -112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -94.5, -91.5, -85.5, -82.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 43.5, 46.5, 52.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5, 121.5], "27.0": [-112.5, -109.5, -106.5, -103.5, -100.5, -97.5, -13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 37.5, 40.5, 43.5, 46.5, 49.5, 55.5, 58.5, 61.5, 64.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 118.5], "24.0": [-106.5, -103.5, -100.5, -13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 40.5, 43.5, 46.5, 49.5, 52.5, 55.5, 67.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 88.5, 91.5, 94.5, 97.5, 100.5, 103.5, 106.5, 109.5, 112.5, 115.5, 121.5], "21.0": [-103.5, -100.5, -97.5, -88.5, -76.5, -16.5, -13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 40.5, 43.5, 46.5, 49.5, 52.5, 55.5, 58.5, 70.5, 73.5, 76.5, 79.5, 82.5, 85.5, 94.5, 97.5, 100.5, 103.5, 106.5], "18.0": [-100.5, -97.5, -94.5, -91.5, -88.5, -76.5, -13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 43.5, 46.5, 49.5, 52.5, 55.5, 73.5, 76.5, 79.5, 82.5, 94.5, 97.5, 100.5, 103.5, 121.5], "15.0": [-91.5, -88.5, -85.5, -16.5, -13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 43.5, 46.5, 49.5, 76.5, 79.5, 100.5, 103.5, 106.5, 121.5], "12.0": [-85.5, -13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 76.5, 79.5, 103.5, 106.5], "9.0": [-82.5, -79.5, -73.5, -70.5, -67.5, -64.5, -61.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 43.5, 46.5, 49.5], "6.0": [-76.5, -73.5, -70.5, -67.5, -64.5, -61.5, -58.5, -10.5, -7.5, -4.5, -1.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 43.5, 46.5, 100.5], "3.0": [-76.5, -73.5, -70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 43.5, 46.5, 97.5, 112.5, 115.5], "0.0": [-79.5, -76.5, -73.5, -70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 100.5, 103.5, 109.5, 112.5, 115.5], "-3.0": [-79.5, -76.5, -73.5, -70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -49.5, -46.5, -43.5, -40.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 103.5, 112.5, 115.5, 121.5, 133.5, 136.5, 139.5, 151.5], "-6.0": [-79.5, -76.5, -73.5, -70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -49.5, -46.5, -43.5, -40.5, -37.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 106.5, 139.5, 142.5, 145.5], "-9.0": [-76.5, -73.5, -70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -49.5, -46.5, -43.5, -40.5, -37.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 142.5, 148.5], "-12.0": [-76.5, -73.5, -70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -49.5, -46.5, -43.5, -40.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 133.5, 136.5, 142.5], "-15.0": [-73.5, -70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -49.5, -46.5, -43.5, -40.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 37.5, 40.5, 49.5, 127.5, 130.5, 133.5, 142.5], "-18.0": [-70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -49.5, -46.5, -43.5, -40.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 46.5, 124.5, 127.5, 130.5, 133.5, 136.5, 139.5, 142.5, 145.5, 178.5], "-21.0": [-67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -49.5, -46.5, -43.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 46.5, 118.5, 121.5, 124.5, 127.5, 130.5, 133.5, 136.5, 139.5, 142.5, 145.5, 148.5], "-24.0": [-67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -49.5, -46.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5, 46.5, 115.5, 118.5, 121.5, 124.5, 127.5, 130.5, 133.5, 136.5, 139.5, 142.5, 145.5, 148.5], "-27.0": [-70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, -49.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 115.5, 118.5, 121.5, 124.5, 127.5, 130.5, 133.5, 136.5, 139.5, 142.5, 145.5, 148.5, 151.5], "-30.0": [-70.5, -67.5, -64.5, -61.5, -58.5, -55.5, -52.5, 19.5, 22.5, 25.5, 28.5, 115.5, 118.5, 121.5, 124.5, 127.5, 130.5, 133.5, 136.5, 139.5, 142.5, 145.5, 148.5, 151.5], "-33.0": [-70.5, -67.5, -64.5, -61.5, -58.5, -55.5, 19.5, 22.5, 25.5, 118.5, 121.5, 136.5, 139.5, 142.5, 145.5, 148.5, 151.5], "-36.0": [-70.5, -67.5, -64.5, -61.5, -58.5, 139.5, 142.5, 145.5, 148.5], "-39.0": [-70.5, -67.5, -64.5, 175.5], "-42.0": [-73.5, -70.5, -67.5, 145.5, 172.5], "-45.0": [-73.5, -70.5, -67.5, 169.5], "-48.0": [-73.5, -70.5, -67.5], "-51.0": [-73.5, -70.5], "-54.0": [-70.5, -67.5]}')
CENTROID = {  # country → (lat, lon); unknown codes are simply not drawn
    "US": (39, -98), "CA": (56, -106), "MX": (23, -102), "BR": (-10, -52), "AR": (-34, -64), "CL": (-30, -71),
    "CO": (4, -73), "PE": (-9, -75), "VE": (7, -66), "EC": (-2, -78), "HN": (15, -86), "GT": (15, -90),
    "CR": (10, -84), "PA": (9, -80), "DO": (19, -70), "PR": (18, -66), "UY": (-33, -56),
    "GB": (54, -2), "IE": (53, -8), "FR": (46, 2), "DE": (51, 10), "NL": (52, 5), "BE": (50, 4), "LU": (50, 6),
    "ES": (40, -4), "PT": (40, -8), "IT": (43, 12), "CH": (47, 8), "AT": (47, 14), "CZ": (50, 15), "SK": (49, 20),
    "PL": (52, 19), "HU": (47, 19), "RO": (46, 25), "BG": (43, 25), "GR": (39, 22), "RS": (44, 21), "HR": (45, 16),
    "SE": (62, 15), "NO": (61, 8), "FI": (64, 26), "DK": (56, 10), "EE": (59, 26), "LV": (57, 25), "LT": (55, 24),
    "UA": (49, 32), "BY": (53, 28), "MD": (47, 28), "RU": (60, 90), "TR": (39, 35), "GE": (42, 43), "AM": (40, 45),
    "AZ": (40, 47), "KZ": (48, 68), "UZ": (41, 64), "KG": (41, 75), "IR": (32, 53), "IQ": (33, 44), "SY": (35, 38),
    "IL": (31, 35), "JO": (31, 36), "SA": (24, 45), "AE": (24, 54), "CY": (35, 33), "AF": (34, 67), "PK": (30, 70),
    "IN": (22, 79), "BD": (24, 90), "NP": (28, 84), "LK": (8, 81), "CN": (35, 104), "HK": (22, 114), "TW": (24, 121),
    "MN": (47, 103), "KR": (36, 128), "JP": (36, 138), "VN": (16, 107), "TH": (15, 101), "KH": (12, 105),
    "LA": (18, 103), "MM": (21, 96), "MY": (4, 102), "SG": (1, 104), "ID": (-2, 118), "PH": (13, 122),
    "AU": (-25, 134), "NZ": (-41, 174), "EG": (26, 30), "MA": (32, -6), "DZ": (28, 2), "TN": (34, 9),
    "NG": (9, 8), "KE": (0, 38), "ET": (9, 40), "ZA": (-29, 24), "SC": (-5, 56),
}


def globe_svg(d, frames=72, dur=40, tilt=20):
    """Tilted orthographic Earth spinning west→east, pure SVG/SMIL.
    Each 3° meridian column is one group; its projection is the affine map
    x = sin(A)·u, y = sin(φ)cos(A)·u − cos(φ)·v  (u = cos lat, v = sin lat, A = lon + θ),
    written as scale(sin A, 1)·skewY(atan(sin φ cos A)). Dots are zero-length round-capped
    strokes with vector-effect=non-scaling-stroke, so they stay round while the column squashes."""
    CX, CY, R = 215, 200, 158
    ph = math.radians(tilt)
    sp, cp = math.sin(ph), math.cos(ph)
    ks = range(frames + 1)

    def col_anim(lon):
        sc, sk, op = [], [], []
        for k in ks:
            A = math.radians(lon + 360 * k / frames)
            sc.append(f"{math.sin(A):.3f} 1")
            sk.append(f"{math.degrees(math.atan(sp * math.cos(A))):.2f}")
            z = math.cos(A)
            op.append(f"{min(1, 0.15 + 0.85 * z):.2f}" if z > -0.05 else "0")
        return (f'<animateTransform attributeName="transform" type="scale" values="{";".join(sc)}" dur="{dur}s" repeatCount="indefinite"/>'
                f'<animateTransform attributeName="transform" type="skewY" additive="sum" values="{";".join(sk)}" dur="{dur}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="{";".join(op)}" dur="{dur}s" repeatCount="indefinite"/>')

    cols = {}
    for lat_s, lons in LAND_DOTS.items():
        lat = math.radians(float(lat_s))
        u, v = R * math.cos(lat), -R * cp * math.sin(lat)
        for lon in lons:
            cols.setdefault(lon, []).append(f"M{u:.1f} {v:.1f}h0")
    land = "".join(f'<g>{col_anim(lon)}<path d="{"".join(p)}"/></g>' for lon, p in sorted(cols.items()))

    def proj(lat, lon, k):
        A = math.radians(lon + 360 * k / frames)
        la = math.radians(lat)
        x = R * math.cos(la) * math.sin(A)
        y = R * (sp * math.cos(la) * math.cos(A) - cp * math.sin(la))
        z = math.cos(la) * math.cos(A) * cp + math.sin(la) * sp
        return x, y, z

    countries = [(clean(c)[:2], v) for c, v in d["countries"] if clean(c)[:2] in CENTROID]
    top = max((v for _, v in countries), default=1) or 1
    hits = []
    for k, (c, v) in enumerate(countries[:12]):
        lat, lon = CENTROID[c]
        P = [proj(lat, lon, f) for f in ks]
        xs = ";".join(f"{x:.1f}" for x, _, _ in P)
        ys = ";".join(f"{y:.1f}" for _, y, _ in P)
        op = ";".join(("1" if z > 0.05 else "0") for _, _, z in P)
        s = 2.5 + 5.5 * math.sqrt(v / top)
        b = f"{(k * 0.37) % 2:.2f}s"
        mv = (f'<animate attributeName="cx" values="{xs}" dur="{dur}s" repeatCount="indefinite"/>'
              f'<animate attributeName="cy" values="{ys}" dur="{dur}s" repeatCount="indefinite"/>')
        hits.append(
            f'<g opacity="0"><animate attributeName="opacity" values="{op}" dur="{dur}s" repeatCount="indefinite" calcMode="discrete"/>'
            f'<circle r="{s:.1f}" fill="#ff5f7a" filter="url(#gl)">{mv}</circle>'
            f'<circle r="{s:.1f}" fill="none" stroke="#ff8fa3" stroke-width="1.6">{mv}'
            f'<animate attributeName="r" values="{s:.1f};{s * 3.4:.1f}" dur="2s" begin="{b}" repeatCount="indefinite"/>'
            f'<animate attributeName="stroke-opacity" values="0.9;0" dur="2s" begin="{b}" repeatCount="indefinite"/></circle></g>')

    # static graticule: latitude circles are fixed ellipses under rotation about the polar axis
    grat = []
    for lat in (-60, -30, 0, 30, 60):
        la = math.radians(lat)
        grat.append(f'<ellipse cx="0" cy="{-R * cp * math.sin(la):.1f}" rx="{R * math.cos(la):.1f}" ry="{R * sp * math.cos(la):.1f}"/>')
    pole = f'<line x1="0" y1="{-R * cp - 22:.1f}" x2="0" y2="{R * cp + 22:.1f}"/>'

    legend = []
    for k, (c, v) in enumerate(countries[:6]):
        y = 118 + k * 38
        w = max(6, int(290 * v / top))
        legend.append(
            f'<text x="452" y="{y + 13}" font-size="11" fill="#4dd8ff" fill-opacity="0.5">{k + 1:02d}</text>'
            f'<text x="480" y="{y + 13}" font-size="14" font-weight="700" fill="#e8fdff">{esc(c)}</text>'
            f'<rect x="516" y="{y + 1}" width="290" height="14" rx="3" fill="#ff5f7a" fill-opacity="0.08"/>'
            f'<rect x="516" y="{y + 1}" height="14" rx="3" width="{w}" fill="url(#hb)" fill-opacity="{1 - 0.1 * k:.2f}" filter="url(#gl)">'
            f'<animate attributeName="width" values="0;{w}" dur="1.2s" begin="{0.2 + 0.15 * k:.2f}s"/></rect>'
            f'<text x="866" y="{y + 13}" font-size="12" text-anchor="end" fill="#9beeff">{n(v)}</text>')

    W, H = 900, 400
    stars = "".join(f'<circle cx="{(37 * k * k + 91 * k) % 420 + 10}" cy="{(53 * k + 17 * k * k) % 380 + 10}" r="{0.6 + (k % 3) * 0.35:.2f}">'
                    f'<animate attributeName="opacity" values="0.2;0.9;0.2" dur="{3 + k % 4}s" begin="{k % 5 * 0.6:.1f}s" repeatCount="indefinite"/></circle>'
                    for k in range(1, 40))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{MONO}" role="img" aria-label="Rotating Earth with attack sources">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#030812"/><stop offset="1" stop-color="#071c33"/></linearGradient>
  <radialGradient id="sea" cx="0.38" cy="0.32" r="0.75"><stop offset="0" stop-color="#0f4a7d"/><stop offset="0.55" stop-color="#082a4d"/><stop offset="1" stop-color="#020a16"/></radialGradient>
  <radialGradient id="atm" cx="0.5" cy="0.5" r="0.5"><stop offset="0.80" stop-color="#4dd8ff" stop-opacity="0.45"/><stop offset="0.88" stop-color="#4dd8ff" stop-opacity="0.15"/><stop offset="1" stop-color="#4dd8ff" stop-opacity="0"/></radialGradient>
  <radialGradient id="shine" cx="0.32" cy="0.25" r="0.5"><stop offset="0" stop-color="#bff4ff" stop-opacity="0.22"/><stop offset="1" stop-color="#bff4ff" stop-opacity="0"/></radialGradient>
  <radialGradient id="night" cx="0.78" cy="0.72" r="0.75"><stop offset="0.35" stop-color="#000" stop-opacity="0.6"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
  <radialGradient id="rim" cx="0.5" cy="0.5" r="0.5"><stop offset="0.82" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.5"/></radialGradient>
  <linearGradient id="hb" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ff2e63"/><stop offset="1" stop-color="#ff8fa3"/></linearGradient>
  <filter id="gl" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<g stroke="#4dd8ff" stroke-opacity="0.04">{"".join(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}"/>' for y in range(0, H, 6))}</g>
<g fill="#cfefff">{stars}</g>
</g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13" fill="none" stroke="#4dd8ff" stroke-opacity="0.45"/>
<g stroke="#4dd8ff" stroke-width="3" fill="none" filter="url(#gl)"><path d="M10 30 V10 H30"/><path d="M{W - 30} 10 H{W - 10} V30"/><path d="M{W - 10} {H - 30} V{H - 10} H{W - 30}"/><path d="M30 {H - 10} H10 V{H - 30}"/></g>
<g transform="translate({CX} {CY})">
  <circle r="{R + 30}" fill="url(#atm)"><animate attributeName="r" values="{R + 26};{R + 34};{R + 26}" dur="6s" repeatCount="indefinite"/></circle>
  <g transform="rotate(-16)" fill="none" stroke="#4dd8ff" stroke-opacity="0.35">
    <ellipse rx="{R + 42}" ry="{(R + 42) * 0.22:.0f}" stroke-dasharray="2 6"/>
    <circle r="3" fill="#9beeff" stroke="none" filter="url(#gl)"><animateMotion dur="9s" repeatCount="indefinite" path="M{R + 42} 0 A{R + 42} {(R + 42) * 0.22:.0f} 0 1 1 -{R + 42} 0 A{R + 42} {(R + 42) * 0.22:.0f} 0 1 1 {R + 42} 0"/></circle>
  </g>
  <circle r="{R}" fill="url(#sea)"/>
  <g fill="none" stroke="#4dd8ff" stroke-opacity="0.13">{"".join(grat)}{pole}</g>
  <g stroke="#4dd8ff" stroke-width="2.6" stroke-linecap="round" vector-effect="non-scaling-stroke" filter="url(#gl)">{land.replace('<path d=', '<path vector-effect="non-scaling-stroke" d=')}</g>
  <circle r="{R}" fill="url(#night)"/>
  <circle r="{R}" fill="url(#rim)"/>
  {"".join(hits)}
  <circle r="{R}" fill="url(#shine)"/>
  <circle r="{R}" fill="none" stroke="#9beeff" stroke-opacity="0.6" stroke-width="1.2"/>
</g>
<circle cx="452" cy="52" r="5" fill="#ff5f7a" filter="url(#gl)"><animate attributeName="opacity" values="1;0.25;1" dur="1s" repeatCount="indefinite"/></circle>
<text x="466" y="57" font-size="13" letter-spacing="3" fill="#ff8fa3">WHERE ATTACKS COME FROM · 7D</text>
<text x="452" y="84" font-size="10.5" letter-spacing="2" fill="#4dd8ff" fill-opacity="0.7">{n(d["totals"]["sessions"])} SESSIONS · {nctry(d)} COUNTRIES</text>
<line x1="452" y1="98" x2="866" y2="98" stroke="#4dd8ff" stroke-opacity="0.15"/>
{"".join(legend)}
</svg>
'''


# ── Capabilities: plain-language "what it does" + animated pipeline ─────────
def _agent(d, prefix):
    for a in d.get("agents", []):
        if str(a.get("name", "")).lower().startswith(prefix) and a.get("state") == "active":
            return [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", str(a.get("detail", "")))]
    return None


def render_caps(d):
    t = d["totals"]
    intel, osint, sent = _agent(d, "threat-intel"), _agent(d, "osint"), _agent(d, "sentinel")
    labels = {l for l, _ in d["labels"]} | {l for r in d["recent"] for l in r["labels"]}
    persona = ", ".join(dict.fromkeys(v for k, v in PERSONAS.items() if k in labels))
    out = ["<!--CAPS:START-->",
           "> **In one sentence:** it pretends to be a juicy, vulnerable server, lets the internet's bots attack it, "
           "and turns every attack into intelligence that can be blocked, traced and shared.", "",
           "| | What it does | In plain words | Live number |", "|---|---|---|---|",
           f"| 🪤 | **Bait** | Pretends to be {persona or 'vulnerable services'} and IoT gear across a multi-region sensor network | "
           f"**{n(t['attack_sessions'])}** sessions / 7d <sub>(misdirected excluded)</sub> |",
           f"| 🧠 | **Score** | Every connection gets a 0–100 threat score from the `teobrain` scoring engine ([how](SCORING.md)) | "
           f"**{n(t['high'])}** sessions · **{n(t['high_ips'])}** IPs scored ≥ 80 |"]
    if intel:
        out.append(f"| 🔗 | **Match** | Cross-checks attackers against C2 servers & blocklists | **{n(intel[0])}** matches |")
    if osint:
        out.append(f"| 🕵️ | **Trace** | OSINT investigator profiles where each attacker comes from | "
                   f"**{n(osint[0])}** sources profiled · **{osint[1] if len(osint) > 1 else '?'}** countries |")
    out.append("| 🔎 | **Investigate domains** | Built-in agent looks up suspicious domains: phishing, scam and malware "
               "hosting | on demand |")
    out.append(f"| 🚨 | **React** | Spots coordinated campaigns, not just single bots, and raises alerts | "
               f"**{n(d.get('alerts', 0))}** alerts |")
    if sent and len(sent) >= 2:
        out.append(f"| 🛰️ | **Watch** | Sentinel monitors Vietnamese websites (schools & government first) for compromise | "
                   f"**{n(sent[0])}** sites · **{n(sent[1])}** flagged |")
    # No real-time "right now" campaign line: publishing live detections lets an attacker
    # correlate their own probes with this page (honeypot fingerprinting).
    out += ["", "<sub>Passive collection only: the honeypot never attacks back. Victim data is never published.</sub>",
            "<!--CAPS:END-->"]
    return "\n".join(out)


def pipeline_svg(d):
    """Five energy orbs in a row (size ~ log of the count); particles hop orb to orb, red attack → green intel.
    Labels and numbers sit on fixed baselines so the row reads cleanly."""
    t = d["totals"]
    intel, osint = _agent(d, "threat-intel") or [0], _agent(d, "osint") or [0]
    st = [("CAPTURE", "attacks hit the bait", t["attack_sessions"], n(t["attack_sessions"]), "sessions", "#ff5f7a"),
          ("SCORE", "teobrain 0-100", t["high"], n(t["high"]), "scored high", "#ffcd64"),
          ("MATCH", "C2 &amp; blocklists", intel[0], n(intel[0]), "intel matches", "#4dd8ff"),
          ("TRACE", "OSINT profile", osint[0], n(osint[0]), "sources traced", "#b18cff"),
          ("REACT", "alert &amp; block", d.get("alerts", 0), n(d.get("alerts", 0)), "alerts", "#5ee7a0")]
    W, H, OY = 900, 300, 150
    XS = [110, 280, 450, 620, 790]
    top = math.log10(max(st[0][2], 10))
    RS = [20 + 22 * math.log10(max(v, 1) + 1) / top for _, _, v, _, _, _ in st]
    p = []
    p.append('<g fill="#fff">' + "".join(
        f'<circle cx="{(k * 137) % W}" cy="{(k * 89) % H}" r="{0.5 + (k % 3) * 0.3:.1f}" fill-opacity="{0.12 + (k % 5) * 0.08:.2f}"/>' for k in range(80)) + '</g>')
    # connecting energy links + hopping particles
    for k in range(4):
        x1, x2 = XS[k] + RS[k] + 4, XS[k + 1] - RS[k + 1] - 4
        c1, c2 = st[k][5], st[k + 1][5]
        d_ = f"M{x1:.1f} {OY} C{x1 + 40:.1f} {OY - 18}, {x2 - 40:.1f} {OY + 18}, {x2:.1f} {OY}"
        p.append(f'<linearGradient id="lk{k}" gradientUnits="userSpaceOnUse" x1="{x1:.0f}" y1="0" x2="{x2:.0f}" y2="0"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>')
        p.append(f'<path d="{d_}" stroke="url(#lk{k})" stroke-opacity="0.18" stroke-width="8" fill="none" stroke-linecap="round"/>')
        p.append(f'<path d="{d_}" stroke="url(#lk{k})" stroke-opacity="0.8" stroke-width="1.3" fill="none"/>')
        for j in range(3):
            p.append(f'<circle r="2.6" filter="url(#gl)"><animateMotion path="{d_}" dur="1.6s" begin="-{j * 0.53 + k * 0.2:.2f}s" repeatCount="indefinite"/>'
                     f'<animate attributeName="fill" values="{c1};{c2}" dur="1.6s" begin="-{j * 0.53 + k * 0.2:.2f}s" repeatCount="indefinite"/></circle>')
    # orbs
    for k, (title, sub, _, num, unit, col) in enumerate(st):
        x, r = XS[k], RS[k]
        p.append(f'<radialGradient id="o{k}" cx="0.36" cy="0.32" r="0.8"><stop offset="0" stop-color="#ffffff" stop-opacity="0.95"/>'
                 f'<stop offset="0.25" stop-color="{col}"/><stop offset="1" stop-color="{col}" stop-opacity="0.12"/></radialGradient>')
        p.append(f'<circle cx="{x}" cy="{OY}" r="{r + 16:.1f}" fill="{col}" fill-opacity="0.16" filter="url(#bl)">'
                 f'<animate attributeName="fill-opacity" values="0.08;0.26;0.08" dur="3s" begin="{0.6 * k:.1f}s" repeatCount="indefinite"/></circle>')
        p.append(f'<circle cx="{x}" cy="{OY}" r="{r:.1f}" fill="url(#o{k})" stroke="{col}" stroke-opacity="0.7"/>')
        p.append(f'<ellipse cx="{x}" cy="{OY}" rx="{r + 9:.1f}" ry="{r * 0.28 + 3:.1f}" fill="none" stroke="{col}" stroke-opacity="0.45" transform="rotate(-16 {x} {OY})"/>')
        p.append(f'<circle r="2.2" fill="#fff" filter="url(#gl)"><animateMotion dur="{4 + k * 0.5:.1f}s" repeatCount="indefinite" '
                 f'path="M{x + r + 9:.1f} {OY} A{r + 9:.1f} {r * 0.28 + 3:.1f} 0 1 1 {x - r - 9:.1f} {OY} A{r + 9:.1f} {r * 0.28 + 3:.1f} 0 1 1 {x + r + 9:.1f} {OY}" '
                 f'rotate="0"/></circle>') if False else None
        p.append(f'<text x="{x}" y="72" text-anchor="middle" font-size="12" font-weight="700" letter-spacing="3" fill="{col}">{title}</text>')
        p.append(f'<text x="{x}" y="87" text-anchor="middle" font-size="8.5" fill="#e8fdff" fill-opacity="0.55">{sub}</text>')
        p.append(f'<text x="{x}" y="232" text-anchor="middle" font-size="17" font-weight="700" fill="#e8fdff">{num}</text>')  # num is built from ints only
        p.append(f'<text x="{x}" y="247" text-anchor="middle" font-size="8" fill="{col}" fill-opacity="0.85">{unit}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{MONO}" role="img" aria-label="How an attack flows through the honeypot over 7 days: {st[0][3]} sessions captured (misdirected traffic excluded), {st[1][3]} scored high, {st[2][3]} matched to C2 and blocklists, {st[3][3]} traced with OSINT, {st[4][3]} alerts; passive collection, never attacks back">
<defs><radialGradient id="bg" cx="0.5" cy="0.5" r="0.9"><stop offset="0" stop-color="#0c1a40"/><stop offset="0.6" stop-color="#040a1c"/><stop offset="1" stop-color="#02040b"/></radialGradient>
<filter id="gl" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="bl" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="9"/></filter></defs>
<rect width="{W}" height="{H}" rx="14" fill="url(#bg)"/>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13" fill="none" stroke="#4dd8ff" stroke-opacity="0.3"/>
<text x="30" y="34" font-size="12" letter-spacing="3" fill="#9beeff" font-weight="700">FROM ATTACK TO INTELLIGENCE · 7D</text>
{"".join(x for x in p if x)}
<text x="450" y="{H - 16}" text-anchor="middle" font-size="9.5" fill="#5ee7a0" fill-opacity="0.85">● passive collection · never attacks back · orb size = log scale</text>
</svg>
'''


# ── Global threat-intel recognition (verified from the platforms themselves) ─
ABUSEIPDB_ID = "336362"    # first account (older reports)
ABUSEIPDB_ID2 = "341252"   # second account (current reporting)
# TODO(owner): why two accounts — write the real reason in README (INTEL section) when available.
# ChongLuaDao.vn (Vietnam anti-scam community). Fill CLD_REPORTS only with a count you can prove
# (leaderboard page / account stats). None → card shows "VALID" (proven by CLD confirmation emails).
CLD_REPORTS = 5198  # Gmail count of ChongLuaDao "report recorded" emails (1 email = 1 report), 2026-12-07
CLD_URL = "https://chongluadao.vn"  # teo did not join the Scam Fighter contest → no leaderboard link
THREATFOX_TAG = "Teohumble"
# Credits awarded by abuse.ch for accepted IOCs. Fill only with the number shown in your ThreatFox account.
THREATFOX_CREDITS = None
# Fallbacks if a platform page can't be fetched: last values verified on the platform itself.
# Only numbers that anyone can check via a public link are published (teo's rule, 2026-12-07).
VERIFIED_FALLBACK = {"abuseipdb_ips": (141, "2026-12-14T05:55:31Z"), "abuseipdb_ips2": (10741, "2026-12-14T05:55:31Z"),
                     "threatfox_sightings": (263, "2026-12-14T05:55:31Z"),
                     "threatfox_iocs": (212, "2026-12-14T05:55:31Z"), "threatfox_families": (["Mirai", "Mozi", "Hajime", "Bashlite"], "2026-12-08")}


def threatfox_tag():
    url = f"https://threatfox.abuse.ch/browse/tag/{THREATFOX_TAG}/"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 teohumble-profile-updater"})
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read().decode("utf-8", "replace")
    except Exception as e:
        print("ThreatFox unavailable:", type(e).__name__)
        return None
    txt = re.sub(r"<[^>]+>", " ", t)
    m = re.search(r"Sightings:\s*([\d,]+)", txt)
    f = re.search(r"First seen:\s*(\d{4}-\d{2}-\d{2})", txt)
    l = re.search(r"Last seen:\s*(\d{4}-\d{2}-\d{2})", txt)
    if not m:
        return None
    out = {"iocs": int(m.group(1).replace(",", "")), "first": f.group(1) if f else "", "last": l.group(1) if l else ""}
    out.update(threatfox_tag_iocs() or {})
    return out


def threatfox_tag_iocs():
    """Count the IOCs listed on the public tag page (the page loads its table from /ajax/ with this query).
    Only counts and malware family names are used; IOC values are never stored or published."""
    try:
        body = urllib.parse.urlencode({"query": "tag", "tag": THREATFOX_TAG}).encode()
        req = urllib.request.Request("https://threatfox.abuse.ch/ajax/", data=body,
                                     headers={"User-Agent": "Mozilla/5.0 teohumble-profile-updater"})
        with urllib.request.urlopen(req, timeout=60) as r:
            rows = json.load(r).get("data", [])
    except Exception as e:
        print("ThreatFox IOC table unavailable:", type(e).__name__)
        return None
    fam = {}
    for row in rows:
        name = re.sub(r"<[^>]+>", " ", str(row.get("malware", ""))).strip()
        name = re.sub(r"[^A-Za-z0-9 .-]", "", name).strip()
        if name and name.lower() != "unknown malware":
            fam[name] = fam.get(name, 0) + 1
    return {"ioc_count": len({row.get("ioc_value") for row in rows}),
            "families": [k for k, _ in sorted(fam.items(), key=lambda kv: -kv[1])][:4]}


def now_utc():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def abuseipdb_count(uid=ABUSEIPDB_ID):
    """Read the reported-IP count from AbuseIPDB's own public badge (the profile page is behind a JS challenge)."""
    try:
        req = urllib.request.Request(f"https://www.abuseipdb.com/contributor/{uid}.svg",
                                     headers={"User-Agent": "Mozilla/5.0 teohumble-profile-updater"})
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read().decode("utf-8", "replace")
        m = re.search(r"(\d[\d,]*)\s*IPs", re.sub(r"<[^>]+>", " ", t))
        return int(m.group(1).replace(",", "")) if m else None
    except Exception as e:
        print("AbuseIPDB badge unavailable:", type(e).__name__)
        return None


ICONS = {  # simple original glyphs (not the platforms' logos)
    "shield": "M0 -30 L26 -19 V2 C26 19 13 28 0 33 C-13 28 -26 19 -26 2 V-19 Z",
    "target": "M0 -28 A28 28 0 1 1 -0.1 -28 Z M0 -16 A16 16 0 1 0 0.1 -16 Z",
}


def fit(text, size, ls, avail):
    """Return textLength attrs if mono text (≈0.62em + letter-spacing per char) would exceed avail px."""
    est = len(text) * (size * 0.62 + ls)
    return f' textLength="{avail:.0f}" lengthAdjust="spacingAndGlyphs"' if est > avail else ""


def intel_card(platform, number, unit, sub, color, icon, tag="VERIFIED"):
    """Intel card in the 'living core' style: a glowing orb with tilted orbits and a satellite on the left,
    a faint lattice and stars behind, the platform number on the right, status pill at the bottom."""
    num = n(number) if isinstance(number, int) else esc(number)
    W, H, CX, CY = 440, 170, 84, 86
    stars = "".join(f'<circle cx="{(k * 97 + 13) % W}" cy="{(k * 53 + 7) % H}" r="{0.4 + (k % 3) * 0.35:.2f}" '
                    f'fill-opacity="{0.15 + (k % 4) * 0.1:.2f}"/>' for k in range(46))
    hexes = []
    for row in range(5):
        for col in range(9):
            x, y = 180 + col * 30 + (15 if row % 2 else 0), 18 + row * 34
            hexes.append(f'<path d="M{x} {y - 10} l9 5 v10 l-9 5 l-9 -5 v-10 z"/>')
    orbit = lambda rx, ry, rot: (f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="none" stroke="{color}" '
                                 f'stroke-opacity="0.55" stroke-width="1.1" transform="rotate({rot})"/>')
    sat = lambda rx, ry, rot, dur, r: (
        f'<g transform="rotate({rot})"><circle r="{r}" fill="#e8fdff" filter="url(#gl)">'
        f'<animateMotion dur="{dur}s" repeatCount="indefinite" path="M{rx} 0 A{rx} {ry} 0 1 1 {-rx} 0 A{rx} {ry} 0 1 1 {rx} 0"/></circle></g>')
    pill_txt = f"{tag} · {esc(sub)}"
    pill_w = min(250, 26 + len(pill_txt) * 6.9)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{MONO}" role="img" aria-label="{esc(platform)}: {num} {esc(unit)}">
<defs>
  <radialGradient id="bg" cx="0.2" cy="0.5" r="1"><stop offset="0" stop-color="#0c1a40"/><stop offset="0.55" stop-color="#050b1e"/><stop offset="1" stop-color="#02040b"/></radialGradient>
  <radialGradient id="core" cx="0.36" cy="0.32" r="0.8"><stop offset="0" stop-color="#ffffff" stop-opacity="0.95"/><stop offset="0.28" stop-color="{color}"/><stop offset="1" stop-color="{color}" stop-opacity="0.08"/></radialGradient>
  <linearGradient id="num" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="{color}"/></linearGradient>
  <linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{color}" stop-opacity="0"/><stop offset="0.5" stop-color="{color}" stop-opacity="0.8"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient>
  <filter id="gl" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <filter id="bl" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="10"/></filter>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<g fill="#fff">{stars}</g>
<g fill="none" stroke="{color}" stroke-opacity="0.06">{"".join(hexes)}</g>
<rect x="0" y="0" width="{W}" height="1.5" fill="url(#fade)"><animate attributeName="y" values="0;{H};0" dur="7s" repeatCount="indefinite"/></rect>
</g>
<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="15.5" fill="none" stroke="{color}" stroke-opacity="0.38"/>
<g transform="translate({CX} {CY})">
  <circle r="46" fill="{color}" fill-opacity="0.2" filter="url(#bl)"><animate attributeName="fill-opacity" values="0.12;0.32;0.12" dur="3.2s" repeatCount="indefinite"/></circle>
  {orbit(56, 15, -22)}{orbit(52, 13, 38)}
  <circle r="29" fill="url(#core)" stroke="{color}" stroke-opacity="0.8"/>
  <circle r="29" fill="none" stroke="#fff" stroke-opacity="0.25" stroke-dasharray="1 4"><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="18s" repeatCount="indefinite"/></circle>
  <g transform="scale(0.5)"><path d="{ICONS[icon]}" fill="#02040b" fill-opacity="0.35" fill-rule="evenodd" stroke="#e8fdff" stroke-width="3"/>
  <path d="M-10 1 L-2 9 L12 -8" fill="none" stroke="#e8fdff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></g>
  {sat(56, 15, -22, 5.5, 2.6)}{sat(52, 13, 38, 7.5, 1.9)}
</g>
<text x="168" y="38" font-size="11" letter-spacing="3" fill="{color}" font-weight="700"{fit(esc(platform).upper(), 11, 3, 256)}>{esc(platform).upper()}</text>
<line x1="168" y1="47" x2="300" y2="47" stroke="url(#fade)" stroke-width="1"/>
<text x="166" y="94" font-size="44" font-weight="700" fill="url(#num)" filter="url(#gl)"{fit(num, 44, 0, 256)}>{num}</text>
<text x="168" y="116" font-size="12" letter-spacing="3.5" fill="#cfe9ff" fill-opacity="0.85"{fit(esc(unit).upper(), 12, 3.5, 256)}>{esc(unit).upper()}</text>
<rect x="166" y="130" width="{pill_w:.0f}" height="20" rx="10" fill="#5ee7a0" fill-opacity="0.08" stroke="#5ee7a0" stroke-opacity="0.45"/>
<circle cx="178" cy="140" r="3.5" fill="#5ee7a0"><animate attributeName="opacity" values="1;0.25;1" dur="1.4s" repeatCount="indefinite"/></circle>
<text x="188" y="144" font-size="10.5" letter-spacing="0.6" fill="#5ee7a0"{fit(pill_txt, 10.5, 0.6, pill_w - 30)}>{pill_txt}</text>
</svg>
'''


def fetch_intel():
    """Platform-verified numbers only. Falls back to the last verified value (with its date)."""
    tf, ab, ab2 = threatfox_tag(), abuseipdb_count(ABUSEIPDB_ID), abuseipdb_count(ABUSEIPDB_ID2)
    ts = now_utc()  # as_of = when the platform was actually read
    ab_v, ab_d = (ab, ts) if ab else VERIFIED_FALLBACK["abuseipdb_ips"]
    ab2_v, ab2_d = (ab2, ts) if ab2 else VERIFIED_FALLBACK["abuseipdb_ips2"]
    tf_v, tf_d = (tf["iocs"], ts) if tf else VERIFIED_FALLBACK["threatfox_sightings"]
    return {"abuseipdb_ips": ab_v, "abuseipdb_asof": ab_d, "abuseipdb_ips2": ab2_v, "abuseipdb2_asof": ab2_d,
            "threatfox_sightings": tf_v, "threatfox_asof": tf_d,
            "threatfox_first": (tf or {}).get("first", ""), "threatfox_last": (tf or {}).get("last", ""),
            "threatfox_iocs": (tf or {}).get("ioc_count") or VERIFIED_FALLBACK["threatfox_iocs"][0],
            "threatfox_families": (tf or {}).get("families") or VERIFIED_FALLBACK["threatfox_families"][0],
            "cld_reports": CLD_REPORTS if isinstance(CLD_REPORTS, int) else None}


def render_intel(it):
    ab, ab2, tf, cld = it["abuseipdb_ips"], it["abuseipdb_ips2"], it["threatfox_sightings"], it["cld_reports"]
    save_svg("intel-abuseipdb.svg", intel_card("AbuseIPDB · account 1", ab, "attacker IPs reported",
                                               f"badge, user {ABUSEIPDB_ID}", "#4dd8ff", "shield", tag="PUBLIC"))
    save_svg("intel-abuseipdb-2.svg", intel_card("AbuseIPDB · account 2", ab2, "attacker IPs reported",
                                                 f"badge, user {ABUSEIPDB_ID2}", "#4dd8ff", "shield", tag="PUBLIC"))
    tfi, fams = it["threatfox_iocs"], it["threatfox_families"]
    save_svg("intel-threatfox.svg", intel_card("ThreatFox · abuse.ch", tfi, "malware IOCs shared",
                                               " + ".join(fams), "#ff5f7a", "target", tag="PUBLIC"))
    cards = [f'<a href="https://www.abuseipdb.com/user/{ABUSEIPDB_ID2}"><img src="intel-abuseipdb-2.svg" width="49%" alt="AbuseIPDB account {ABUSEIPDB_ID2}: {n(ab2)} attacker IPs reported (official badge)"></a>',
             f'<a href="https://www.abuseipdb.com/user/{ABUSEIPDB_ID}"><img src="intel-abuseipdb.svg" width="49%" alt="AbuseIPDB account {ABUSEIPDB_ID}: {n(ab)} attacker IPs reported (official badge)"></a>',
             f'<a href="https://threatfox.abuse.ch/browse/tag/{THREATFOX_TAG}/"><img src="intel-threatfox.svg" width="49%" alt="ThreatFox: {tfi} malware IOCs ({", ".join(fams)}), {tf} sightings under tag {THREATFOX_TAG}"></a>']
    if cld:
        save_svg("intel-chongluadao.svg", intel_card("ChongLuaDao.vn · Anti-scam", cld, "scam reports recorded",
                                                     "count of CLD confirmation emails", "#5ee7a0", "shield", tag="SELF-REPORTED"))
        cards.append(f'<a href="{CLD_URL}"><img src="intel-chongluadao.svg" width="49%" alt="ChongLuaDao.vn: {n(cld)} scam reports (self-reported)"></a>')
    out = ["<!--INTEL:START-->", '<div align="center">', "", " ".join(cards), "", "</div>", "",
           "Attackers caught by my sensors don't stay in my logs. They are **reported to global platforms** "
           "that SOC teams, firewalls and researchers worldwide use to block threats. "
           f"Checkable on the platforms themselves: **{n(ab2)} + {n(ab)} attacker IPs** on AbuseIPDB from two reporter accounts "
           f"([{ABUSEIPDB_ID2}](https://www.abuseipdb.com/user/{ABUSEIPDB_ID2}) and [{ABUSEIPDB_ID}](https://www.abuseipdb.com/user/{ABUSEIPDB_ID}), "
           "official contributor badges; the two counts are shown separately because overlap between the accounts has not been checked) and "
           f"**{n(tfi)} malware IoCs** ({', '.join(fams)} loaders and C2s caught by my own sensors; {n(tf)} sightings) on "
           f"**abuse.ch ThreatFox** (tag [`{THREATFOX_TAG}`](https://threatfox.abuse.ch/browse/tag/{THREATFOX_TAG}/)).",
           "<!-- TODO(owner): one sentence on why two AbuseIPDB accounts are used. -->",
           f"<sub>PUBLIC = the number shown here is the number the platform itself displays; click the card to check. "
           f"Internal submission logs are not used for public numbers. Last read from the platforms: {esc(it['abuseipdb2_asof'])}.</sub>", ""]
    if cld:
        out += ["🎣 **Anti-phishing for Vietnam:** I hunt scam, phishing and fake-cheat domains and report them to "
                f"[ChongLuaDao.vn](https://chongluadao.vn), Vietnam's community anti-scam project: **{n(cld)} reports** "
                "recorded so far.", "<sub>SELF-REPORTED: counted from ChongLuaDao's per-report confirmation emails; "
                "the platform has no public per-contributor page to link.</sub>", ""]
    out += ['<p align="center"><sub>verified on:</sub>&nbsp; '
            f'<a href="https://threatfox.abuse.ch/browse/tag/{THREATFOX_TAG}/" title="ThreatFox by abuse.ch: IOCs tagged {THREATFOX_TAG}">'
            f'<img src="https://threatfox.abuse.ch/images/threatfox_logo.svg" alt="ThreatFox by abuse.ch" height="34"></a>&nbsp;&nbsp; '
            f'<a href="https://www.abuseipdb.com/user/{ABUSEIPDB_ID2}" title="AbuseIPDB is an IP address blacklist for webmasters and sysadmins to report IP addresses engaging in abusive behavior on their networks">'
            f'<img src="https://www.abuseipdb.com/contributor/{ABUSEIPDB_ID2}.svg" alt="AbuseIPDB Contributor Badge, account {ABUSEIPDB_ID2}" height="34"></a>&nbsp;&nbsp; '
            f'<a href="https://www.abuseipdb.com/user/{ABUSEIPDB_ID}" title="AbuseIPDB contributor, account {ABUSEIPDB_ID}">'
            f'<img src="https://www.abuseipdb.com/contributor/{ABUSEIPDB_ID}.svg" alt="AbuseIPDB Contributor Badge, account {ABUSEIPDB_ID}" height="34"></a></p>',
            "<!--INTEL:END-->"]
    return "\n".join(out)


def render_glance(d, it):
    """Recruiter-facing summary: three numbers anyone can check, each with its link and verification level."""
    t = d["totals"]
    return "\n".join([
        "<!--GLANCE:START-->",
        "<!-- TODO(owner): display name · target role · contact (email / LinkedIn) -->",
        "| | Number | Check it yourself |", "|---|---|---|",
        f"| 🛡️ **AbuseIPDB** | **{n(it['abuseipdb_ips2'])} + {n(it['abuseipdb_ips'])}** attacker IPs reported (2 accounts, not summed) | "
        f"[{ABUSEIPDB_ID2}](https://www.abuseipdb.com/user/{ABUSEIPDB_ID2}) · [{ABUSEIPDB_ID}](https://www.abuseipdb.com/user/{ABUSEIPDB_ID}) `PUBLIC` |",
        f"| 🦠 **ThreatFox** | **{n(it['threatfox_iocs'])}** malware IOCs · {n(it['threatfox_sightings'])} sightings | "
        f"[tag {THREATFOX_TAG}](https://threatfox.abuse.ch/browse/tag/{THREATFOX_TAG}/) `PUBLIC` |",
        f"| 🔥 **High-threat IPs / week** | **{n(t['high_ips'])}** IPs scored ≥ 80 ({pct(t['high_ips'], t['ips'])} of {n(t['ips'])} source IPs) | "
        "[metrics.json](metrics.json) `AGGREGATE` |",
        "<!--GLANCE:END-->"])


# ── Open data: verifiable snapshots built only from the public /api/stats ────
import csv
import ipaddress


def _public_ip(s):
    try:
        ip = ipaddress.ip_address(str(s).strip())
        return str(ip) if ip.is_global else None
    except ValueError:
        return None


def write_open_data(d):
    gen = clean(d.get("generated", ""))[:19]
    day = gen[:10]
    t, i = d["totals"], d["iocs"]
    snap = {
        "generated_utc": gen, "window_hours": d.get("window_hours"),
        "totals": {k: t[k] for k in ("sessions", "attack_sessions", "ips", "high", "high_ips", "all_time_sessions", "all_time_ips") if k in t},
        "iocs": {k: i[k] for k in ("samples", "urls", "hosts", "creds", "ips") if k in i},
        "alerts": d.get("alerts"),
        "countries": [[clean(c)[:2], int(v)] for c, v in d["countries"]],
        "ports": [[int(p), int(v)] for p, v in d["ports"]],
        "exploits": [{"label": clean(l), "name": exploit_name(l)[0], "cve": exploit_name(l)[1] or None,
                      "in_cisa_kev": exploit_name(l)[1] in KEV, "hits": int(v)} for l, v in d["exploits"]],
        "labels": [[clean(l), int(v)] for l, v in d["labels"]],
        "usernames_tried": [[clean(c.split(":", 1)[0].split("\\")[-1]), int(v)] for c, v in d["creds"]],
        "note": "Aggregates only. Sensor names/locations, operator activity and victim data are intentionally excluded.",
        "source": "Teohumble honeypot network (edgedev-biz.net)", "license": "CC BY-NC 4.0, attribution 'Teohumble' required",
    }
    with open("latest.json", "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)

    cols = ["date", "sessions_7d", "attacker_ips_7d", "high_threat_7d", "all_time_sessions", "all_time_ips",
            "malware_samples", "malware_urls", "creds_attempted", "exploit_families", "alerts"]
    row = [day, t["sessions"], t["ips"], t["high"], t["all_time_sessions"], t["all_time_ips"],
           i["samples"], i["urls"], i["creds"], len(d["exploits"]), d.get("alerts", "")]
    rows = []
    if os.path.exists("history.csv"):
        with open("history.csv", encoding="utf-8") as f:
            rows = [r for r in csv.reader(f)][1:]
    rows = [r for r in rows if r and r[0] != day] + [[str(x) for x in row]]
    rows.sort(key=lambda r: r[0])
    with open("history.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(cols); w.writerows(rows)

    seen = {}
    def add(ip, threat, label, cc):
        ip = _public_ip(ip)
        if not ip or (threat is not None and int(threat) < 50):
            return
        cur = seen.get(ip)
        if not cur or int(threat or 0) > cur[0]:
            seen[ip] = (int(threat or 0), clean(label)[:40], clean(cc)[:2])
    for a in d.get("attackers", []):
        add(a.get("ip"), a.get("threat"), a.get("label", ""), a.get("cc", ""))
    for node in d.get("nodes", []):
        for a in node.get("attackers", []):
            add(a.get("ip"), a.get("threat"), a.get("label", ""), a.get("cc", a.get("country", "")))
    # Deliberately NOT adding the real-time "recent" feed: only 7-day top attackers are published,
    # so nobody can confirm a sensor by probing it and watching this file.
    with open("blocklist.txt", "w", encoding="utf-8") as f:
        f.write(f"# Teohumble honeypot blocklist (PARTIAL public sample), generated {gen} UTC\n"
                f"# Source: 7-day top-attacker aggregates only (no real-time entries), threat score >= 50.\n"
                f"# Verify any entry yourself on AbuseIPDB / GreyNoise. Format: ip  # threat label country\n"
                f"# License: CC BY-NC 4.0 (attribution 'Teohumble' required, non-commercial).\n"
                f"# Contains one harmless watermark entry from TEST-NET-1 (192.0.2.0/24, RFC 5737).\n")
        for ip, (th, lab, cc) in sorted(seen.items(), key=lambda kv: -kv[1][0]):
            f.write(f"{ip}  # {th} {lab} {cc}\n")
        f.write("192.0.2.147  # watermark teohumble\n")
    return len(seen)



# ── Single source of truth: every public number, with definition and provenance ──
def write_metrics(d, it, nblock):
    t, i = d["totals"], d["iocs"]
    gen = clean(d.get("generated", ""))[:19]
    live = lambda id_, v, w, definition: {"id": id_, "value": v, "window": w, "definition": definition,
                                           "source": "live-api", "verification": "AGGREGATE", "as_of": gen}
    m = [
        live("attack_sessions_7d", t["attack_sessions"], "7d", "All sessions except misdirected traffic. Includes low-score "
             "scans and banner grabs, so not every one is a confirmed attack. Shown as 'sessions (misdirected traffic excluded)'"),
        live("sessions_7d", t["sessions"], "7d", "All sessions received, including misdirected traffic"),
        live("misdirected_sessions_7d", t["sessions"] - t["attack_sessions"], "7d", "Sessions that reached a sensor by mistake; not counted as attacks"),
        live("source_ips_7d", t["ips"], "7d", "Distinct source IPs"),
        live("high_threat_sessions_7d", t["high"], "7d", "Sessions with threat score >= 80"),
        live("high_threat_ips_7d", t["high_ips"], "7d", "Distinct IPs with at least one session scored >= 80"),
        live("all_time_sessions", t["all_time_sessions"], "all-time", "All sessions since the network started (all traffic)"),
        live("all_time_ips", t["all_time_ips"], "all-time", "Distinct source IPs since the network started"),
        live("malware_samples", i["samples"], "collector", "Malware files captured"),
        live("malware_urls", i["urls"], "collector", "Malware download URLs captured (not published)"),
        live("malware_hosts", i["hosts"], "collector", "Loader / C2 hosts captured (not published)"),
        live("credentials_attempted", i["creds"], "collector", "Login attempts captured (usernames only are published)"),
        live("exploit_families_7d", len(d["exploits"]), "7d", "Distinct exploit labels seen (labels, not malware families; "
             "many are generic behaviour labels without a CVE). Id kept for compatibility"),
        live("exploit_attempts_7d", sum(int(v) for _, v in d["exploits"]), "7d", "Sessions carrying an exploit label"),
        live("alerts", d.get("alerts", 0), "collector", "Campaign / burst alerts raised"),
        live("top_countries_listed", len(d["countries"]), "7d", "Countries in the feed's top list (capped at 25)"),
        live("blocklist_entries", nblock, "7d", "Public blocklist sample size (watermark excluded)"),
        {"id": "abuseipdb_ips_reported", "value": it["abuseipdb_ips"], "window": "all-time",
         "definition": f"IPs reported by AbuseIPDB account {ABUSEIPDB_ID}, as shown on its official contributor badge",
         "source": "platform-page", "verification": "PUBLIC", "as_of": it["abuseipdb_asof"],
         "link": f"https://www.abuseipdb.com/user/{ABUSEIPDB_ID}"},
        {"id": "abuseipdb_ips_reported_acc2", "value": it["abuseipdb_ips2"], "window": "all-time",
         "definition": f"IPs reported by AbuseIPDB account {ABUSEIPDB_ID2}, as shown on its official contributor badge. "
                       "Not summed with account 1: overlap between the accounts has not been checked",
         "source": "platform-page", "verification": "PUBLIC", "as_of": it["abuseipdb2_asof"],
         "link": f"https://www.abuseipdb.com/user/{ABUSEIPDB_ID2}"},
        {"id": "threatfox_iocs", "value": it["threatfox_iocs"], "window": "all-time",
         "definition": f"Distinct IOCs listed under ThreatFox tag {THREATFOX_TAG} (all reported by account teohumble)",
         "source": "platform-page", "verification": "PUBLIC", "as_of": it["threatfox_asof"],
         "link": f"https://threatfox.abuse.ch/browse/tag/{THREATFOX_TAG}/"},
        {"id": "threatfox_sightings", "value": it["threatfox_sightings"], "window": "all-time",
         "definition": f"Sightings under ThreatFox tag {THREATFOX_TAG}", "source": "platform-page",
         "verification": "PUBLIC", "as_of": it["threatfox_asof"], "link": f"https://threatfox.abuse.ch/browse/tag/{THREATFOX_TAG}/"},
    ]
    if it["cld_reports"]:
        m.append({"id": "chongluadao_reports", "value": it["cld_reports"], "window": "all-time",
                  "definition": "ChongLuaDao per-report confirmation emails received", "source": "self-reported",
                  "verification": "SELF-REPORTED", "as_of": "2026-12-07", "link": None})
    v = {x["id"]: x["value"] for x in m}
    about = ("🛡️ Teohumble: honeypot network & threat intel, run from teosec, my hardened Linux workstation (PQ-hybrid crypto). "
             f"{v['all_time_sessions'] // 1_000_000}M+ sessions captured, {v['exploit_families_7d']} exploit labels in 7 days. "
             "Free link/IP checker. "
             f"Reporting to AbuseIPDB ({v['abuseipdb_ips_reported_acc2']:,} + {v['abuseipdb_ips_reported']} IPs, 2 accounts), "
             f"ThreatFox ({v['threatfox_iocs']} malware IOCs)"
             + (f", ChongLuaDao.vn ({v['chongluadao_reports']:,} scam reports)" if "chongluadao_reports" in v else "")
             + ". Open data, CC BY-NC.")
    with open("metrics.json", "w", encoding="utf-8") as f:
        json.dump({"generated_utc": gen, "metrics": m, "about_suggested": about,
                   "rules": "Public numbers come only from this file. PUBLIC = shown by the platform itself; "
                            "AGGREGATE = computed from the honeypot's public aggregate feed; "
                            "SELF-REPORTED = owner's count without a public page."}, f, ensure_ascii=False, indent=1)
    return about


# ── Ownership watermark on every generated SVG ───────────────────────────────
OWNER = "Teohumble"
OWNER_URL = "edgedev-biz.net"
LICENSE_NAME = "CC BY-NC 4.0"


def stamp(svg):
    m = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
    w, h = (int(m.group(1)), int(m.group(2))) if m else (900, 260)
    meta = (f'<title>© {OWNER} · {OWNER_URL}</title><desc>Copyright {OWNER} ({OWNER_URL}). '
            f'Licensed {LICENSE_NAME}: attribution required, non-commercial.</desc>')
    mark = (f'<text x="{w - 14}" y="{h - 9}" text-anchor="end" font-family="{MONO}" font-size="9" '
            f'letter-spacing="1" fill="#4dd8ff" fill-opacity="0.45">© {OWNER} · {OWNER_URL}</text>')
    svg = re.sub(r"(<svg[^>]*>)", lambda m_: m_.group(1) + meta, svg, count=1)
    return svg.replace("</svg>", mark + "</svg>", 1) if "</svg>" in svg else svg


def save_svg(name, svg):
    open(name, "w", encoding="utf-8").write(stamp(svg))

# ── Guard: the public feed must not expose operational details (P0, 2026-12-14) ──
# Field names that must never appear anywhere in the public /api/stats response. If one shows up,
# the collector is leaking again: stop before anything is written, and fix the collector first.
FORBIDDEN_KEY = re.compile(r"(?i)operator|payload|hostname|provider|sensor_?ip|sensor_?name|cmdline|command|raw_|^raw$|password")
NODE_NAME_OK = re.compile(r"^S\d{1,3}$")  # nodes may only be shown as generic S1, S2, ...


def check_public_response(data):
    bad = []

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                if FORBIDDEN_KEY.search(str(k)):
                    bad.append(f"{path}.{k}")
                walk(v, f"{path}.{k}")
        elif isinstance(x, list):
            for k, v in enumerate(x[:50]):
                walk(v, f"{path}[{k}]")
    walk(data, "$")
    for k, node in enumerate(data.get("nodes", []) if isinstance(data, dict) else []):
        name = str(node.get("name", node.get("id", ""))) if isinstance(node, dict) else ""
        if name and not NODE_NAME_OK.match(name):
            bad.append(f"$.nodes[{k}].name is not a generic S<n> label")
    if bad:
        # print only paths, never values
        sys.exit("REFUSING to update: public API exposes forbidden fields:\n  " + "\n  ".join(sorted(set(bad))[:40]))


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "teohumble-profile-updater", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    check_public_response(data)
    load_kev()
    nblock = write_open_data(data)
    print("blocklist entries:", nblock)
    save_svg("live.svg", live_svg(data))
    save_svg("catches.svg", catches_svg(data))
    save_svg("globe.svg", globe_svg(data))
    save_svg("pipeline.svg", pipeline_svg(data))
    text = open(README, encoding="utf-8").read()
    new = re.sub(r"<!--STATS:START-->.*?<!--STATS:END-->", lambda _: render(data), text, flags=re.S)
    new = re.sub(r"<!--CATCH:START-->.*?<!--CATCH:END-->", lambda _: render_catches(data), new, flags=re.S)
    intel = fetch_intel()
    new = re.sub(r"<!--INTEL:START-->.*?<!--INTEL:END-->", lambda _: render_intel(intel), new, flags=re.S)
    new = re.sub(r"<!--CAPS:START-->.*?<!--CAPS:END-->", lambda _: render_caps(data), new, flags=re.S)
    new = re.sub(r"<!--GLANCE:START-->.*?<!--GLANCE:END-->", lambda _: render_glance(data, intel), new, flags=re.S)
    new = re.sub(r"<!--WATCH:START-->.*?<!--WATCH:END-->", lambda _: render_watch(data), new, flags=re.S)
    about = write_metrics(data, intel, nblock)
    print("About (paste into GitHub ⚙️ About):", about)
    if new == text:
        print("no change")
        return 0
    open(README, "w", encoding="utf-8").write(new)
    print("README updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
