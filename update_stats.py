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
    """Holographic LIVE telemetry: glass stat tiles, holo 48h chart with a scanning light, glowing service bars."""
    t, i = d["totals"], d["iocs"]
    W, H = 900, 330
    RD, GR, YL, PU = "#ff6b8a", "#5ee7a0", "#ffc857", "#b18cff"
    tiles = [("SESSIONS · 7D", t["attack_sessions"], H_C2),  # misdirected excluded; not all are attacks
             ("SOURCE IPS · 7D", t["ips"], H_C2),
             ("HIGH THREAT ≥80", t["high"], RD),
             ("ALL-TIME SESSIONS", t["all_time_sessions"], PU),
             ("MALWARE SAMPLES", i["samples"], YL),
             ("CREDS ATTEMPTED", i["creds"], GR)]
    o = [holo_bokeh(W, H, 22, H)]
    a = o.append
    a(f'<g fill="none" stroke="{H_C1}" stroke-opacity="0.08">' + "".join(
        f'<path d="M{20 + k * 120} {300 - (k * 31) % 60} h{24 + k % 3 * 10} l10 -10 h{30 + (k * 7) % 25}"/>' for k in range(7)) + '</g>')
    for k, (label, val, acc) in enumerate(tiles):
        x, y = 26 + (k % 3) * 142, 62 + (k // 3) * 76
        v = n(val)
        a(f'<rect x="{x}" y="{y}" width="132" height="66" rx="8" fill="url(#glass)" stroke="{acc}" stroke-opacity="0.5"/>'
          f'<path d="M{x} {y + 11} V{y + 8} A8 8 0 0 1 {x + 8} {y} H{x + 26}" fill="none" stroke="#fff" stroke-opacity="0.85" stroke-width="1.3"/>'
          f'<circle cx="{x + 118}" cy="{y + 14}" r="3" fill="{acc}" filter="url(#glow)"><animate attributeName="opacity" values="1;0.3;1" dur="{1.8 + 0.2 * k:.1f}s" repeatCount="indefinite"/></circle>'
          f'<text x="{x + 12}" y="{y + 20}" font-size="8.2" font-weight="700" letter-spacing="1.2" fill="{acc}"'
          f'{" textLength=" + chr(34) + "96" + chr(34) + " lengthAdjust=" + chr(34) + "spacingAndGlyphs" + chr(34) if len(label) > 14 else ""}>{label}</text>'
          f'<text x="{x + 11}" y="{y + 50}" font-family="{H_SANS}" font-size="{21 if len(v) <= 8 else 17}" font-weight="800" fill="url(#gnum)" filter="url(#tglow)">{v}</text>')
    # holo chart panel (48h, current partial hour dropped)
    tl = [c for _, c in d.get("timeline", [])][:-1] or [0, 0]
    x0, x1, y0, y1 = 478, 872, 92, 196
    a(f'<rect x="462" y="58" width="420" height="160" rx="10" fill="url(#glass)" stroke="{H_C2}" stroke-opacity="0.4"/>'
      f'<path d="M462 70 V67 A9 9 0 0 1 471 58 H496" fill="none" stroke="#fff" stroke-opacity="0.85" stroke-width="1.3"/>')
    top = max(tl) or 1
    pts = [(x0 + (x1 - x0) * k / max(1, len(tl) - 1), y1 - (y1 - y0) * v / top) for k, v in enumerate(tl)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    pk = max(range(len(tl)), key=lambda k: tl[k])
    px, py = pts[pk]
    a(f'<text x="{x0}" y="78" font-size="9.5" font-weight="700" letter-spacing="2" fill="{H_C2}">SESSIONS / HOUR · LAST 48H</text>')
    a('<g fill="' + H_C1 + '" fill-opacity="0.35">' + "".join(
        f'<circle cx="{x0 + (x1 - x0) * gx / 24:.1f}" cy="{y0 + (y1 - y0) * gy / 4:.1f}" r="0.9"/>' for gx in range(25) for gy in range(5)) + '</g>')
    a(f'<polygon points="{x0},{y1} {line} {x1},{y1}" fill="url(#area)"/>')
    a(f'<polyline points="{line}" fill="none" stroke="{H_C2}" stroke-opacity="0.35" stroke-width="6" stroke-linejoin="round" filter="url(#soft)"/>')
    a(f'<polyline points="{line}" fill="none" stroke="url(#lineg)" stroke-width="1.9" stroke-linejoin="round" filter="url(#glow)"/>')
    # scanning light sweeping across the chart
    a(f'<rect x="{x0}" y="{y0 - 6}" width="2" height="{y1 - y0 + 6}" fill="#fff" fill-opacity="0.55" filter="url(#glow)">'
      f'<animate attributeName="x" values="{x0};{x1}" dur="5s" repeatCount="indefinite" calcMode="spline" keyTimes="0;1" keySplines="0.45 0 0.55 1"/>'
      f'<animate attributeName="fill-opacity" values="0;0.55;0.55;0" keyTimes="0;0.1;0.9;1" dur="5s" repeatCount="indefinite"/></rect>')
    a(holo_spark("M" + line.replace(" ", " L"), 6, "0s"))
    a(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{RD}" filter="url(#glow)"/>'
      f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="none" stroke="{RD}" stroke-width="1.4"><animate attributeName="r" values="4;14" dur="2s" repeatCount="indefinite"/>'
      f'<animate attributeName="stroke-opacity" values="0.9;0" dur="2s" repeatCount="indefinite"/></circle>')
    lx = min(px + 10, x1 - 96)
    a(f'<rect x="{lx:.1f}" y="{max(py - 18, y0 - 8):.1f}" width="96" height="17" rx="8.5" fill="{RD}" fill-opacity="0.14" stroke="{RD}" stroke-opacity="0.6"/>'
      f'<text x="{lx + 48:.1f}" y="{max(py - 18, y0 - 8) + 12:.1f}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#ffb3c2">peak {n(tl[pk])}/h</text>')
    a(f'<text x="{x0}" y="{y1 + 14}" font-size="8.5" fill="{H_C2}" fill-opacity="0.6">-48h</text>'
      f'<text x="{x1}" y="{y1 + 14}" font-size="8.5" text-anchor="end" fill="{H_C2}" fill-opacity="0.6">now</text>')
    # glowing service bars
    ports = d["ports"][:5]
    pt = max((c for _, c in ports), default=1) or 1
    a(f'<text x="26" y="242" font-size="9.5" font-weight="700" letter-spacing="2" fill="{H_C2}">MOST TARGETED SERVICES · 7D</text>')
    for k, (p, c) in enumerate(ports):
        x, y = 26 + k * 172, 252
        w = max(4, int(144 * c / pt))
        a(f'<rect x="{x}" y="{y}" width="162" height="54" rx="8" fill="url(#glass)" stroke="{H_C2}" stroke-opacity="0.35"/>'
          f'<text x="{x + 10}" y="{y + 19}" font-family="{H_SANS}" font-size="12" font-weight="700" fill="#f2fbff">{esc(svc(p))}</text>'
          f'<text x="{x + 152}" y="{y + 19}" font-size="10" text-anchor="end" fill="#cfefff">{n(c)}</text>'
          f'<rect x="{x + 9}" y="{y + 33}" width="144" height="6" rx="3" fill="{H_C1}" fill-opacity="0.14"/>'
          f'<rect x="{x + 9}" y="{y + 33}" width="{w}" height="6" rx="3" fill="url(#bar)" filter="url(#glow)"/>'
          f'<rect x="{x + 9}" y="{y + 33}" width="18" height="6" rx="3" fill="#fff" fill-opacity="0.5">'
          f'<animate attributeName="x" values="{x + 9};{x + 9 + max(0, w - 18)}" dur="{2.4 + 0.3 * k:.1f}s" repeatCount="indefinite" calcMode="spline" keyTimes="0;1" keySplines="0.45 0 0.55 1"/>'
          f'<animate attributeName="fill-opacity" values="0;0.5;0" dur="{2.4 + 0.3 * k:.1f}s" repeatCount="indefinite"/></rect>')
    gen = esc(d.get("generated", ""))[:16].replace("T", " ")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{MONO}" role="img" aria-label="Teohumble honeypot live stats">
<defs>{holo_defs(W, H)}
  <linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{H_C2}" stop-opacity="0.4"/><stop offset="1" stop-color="{H_C1}" stop-opacity="0"/></linearGradient>
  <linearGradient id="lineg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{H_C1}"/><stop offset="0.6" stop-color="{H_C2}"/><stop offset="1" stop-color="#ffffff"/></linearGradient>
  <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1f7fff"/><stop offset="1" stop-color="{H_C2}"/></linearGradient>
</defs>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#bg)"/>{"".join(o[:2])}</g>
<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="13.5" fill="none" stroke="{H_C1}" stroke-opacity="0.45"/>
<circle cx="32" cy="32" r="4.5" fill="{GR}" filter="url(#glow)"><animate attributeName="opacity" values="1;0.3;1" dur="1.6s" repeatCount="indefinite"/></circle>
<circle cx="32" cy="32" r="4.5" fill="none" stroke="{GR}"><animate attributeName="r" values="4.5;11" dur="1.6s" repeatCount="indefinite"/><animate attributeName="stroke-opacity" values="0.8;0" dur="1.6s" repeatCount="indefinite"/></circle>
<text x="46" y="38" font-family="{H_SANS}" font-size="17" font-weight="800" letter-spacing="0.5" fill="url(#gtitle)" filter="url(#tglow)">LIVE · Honeypot telemetry</text>
<text x="{W - 24}" y="37" font-size="10" text-anchor="end" fill="{H_C2}" fill-opacity="0.75">updated {gen} UTC</text>
{"".join(o[2:])}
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
    """Holographic 'caught in the wild' board: glass exploit tiles (top 3 glow red), CVE + KEV badges,
    glowing hit bars, and a CVE ticker that glides with soft fades at both ends."""
    W, H = 900, 300
    ex = d["exploits"][:12]
    top = max((int(c) for _, c in ex), default=1) or 1
    tiles = []
    for k, (label, c) in enumerate(ex):
        name, cve = exploit_name(label)
        x, y = 24 + (k % 4) * 214, 66 + (k // 4) * 64
        col = "#ff6b8a" if k < 3 else ("#ffc857" if k < 6 else H_C2)
        w = max(4, int(176 * math.log10(int(c) + 1) / math.log10(top + 1)))
        kev = cve in KEV
        short = esc(name)
        tiles.append(
            f'<rect x="{x}" y="{y}" width="204" height="54" rx="8" fill="url(#glass)" stroke="{col}" stroke-opacity="{0.75 if k < 3 else 0.45}"/>'
            + (f'<rect x="{x}" y="{y}" width="204" height="54" rx="8" fill="{col}" fill-opacity="0.06" filter="url(#soft)">'
               f'<animate attributeName="fill-opacity" values="0.03;0.14;0.03" dur="3s" begin="{k * 0.4:.1f}s" repeatCount="indefinite"/></rect>' if k < 3 else "")
            + f'<path d="M{x} {y + 10} V{y + 8} A8 8 0 0 1 {x + 8} {y} H{x + 22}" fill="none" stroke="#fff" stroke-opacity="0.8" stroke-width="1.2"/>'
            f'<text x="{x + 10}" y="{y + 18}" font-size="8.5" fill="{col}" fill-opacity="0.7">{k + 1:02d}</text>'
            f'<text x="{x + 28}" y="{y + 18}" font-family="{H_SANS}" font-size="11" font-weight="800" fill="#f2fbff"{fit(short, 8.4, 0, 124)}>{short}</text>'
            f'<text x="{x + 194}" y="{y + 18}" text-anchor="end" font-size="10.5" font-weight="700" fill="#cfefff">{n(c)}</text>'
            f'<text x="{x + 10}" y="{y + 33}" font-size="8.8" fill="{col if cve else "#b9dcf2"}" fill-opacity="{1 if cve else 0.6}">{esc(cve) or "in-the-wild · no CVE"}</text>'
            + (f'<rect x="{x + 160}" y="{y + 24}" width="34" height="13" rx="6.5" fill="#ff6b8a" fill-opacity="0.16" stroke="#ff6b8a" stroke-opacity="0.7"/>'
               f'<text x="{x + 177}" y="{y + 33.5}" text-anchor="middle" font-size="7.5" font-weight="800" fill="#ffb3c2">KEV</text>' if kev else "")
            + f'<rect x="{x + 10}" y="{y + 42}" width="184" height="4" rx="2" fill="{H_C1}" fill-opacity="0.14"/>'
            f'<rect x="{x + 10}" y="{y + 42}" width="{w}" height="4" rx="2" fill="{col}" filter="url(#glow)"/>')
    cves = [exploit_name(l)[1] for l, _ in d["exploits"] if exploit_name(l)[1]]
    ticker = "   ◆   ".join(esc(c) for c in cves) or "monitoring"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{MONO}" role="img" aria-label="Exploits caught by the Teohumble honeypot">
<defs>{holo_defs(W, H)}
  <clipPath id="tkc"><rect x="26" y="264" width="848" height="24" rx="12"/></clipPath>
  <linearGradient id="tkl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#04122c"/><stop offset="1" stop-color="#04122c" stop-opacity="0"/></linearGradient>
  <linearGradient id="tkr" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#04122c" stop-opacity="0"/><stop offset="1" stop-color="#04122c"/></linearGradient>
</defs>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#bg)"/>{holo_bokeh(W, H, 20, H)}</g>
<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="13.5" fill="none" stroke="{H_C1}" stroke-opacity="0.45"/>
<circle cx="32" cy="32" r="4.5" fill="#ff6b8a" filter="url(#glow)"><animate attributeName="opacity" values="1;0.3;1" dur="1.1s" repeatCount="indefinite"/></circle>
<circle cx="32" cy="32" r="4.5" fill="none" stroke="#ff6b8a"><animate attributeName="r" values="4.5;11" dur="1.6s" repeatCount="indefinite"/><animate attributeName="stroke-opacity" values="0.8;0" dur="1.6s" repeatCount="indefinite"/></circle>
<text x="46" y="38" font-family="{H_SANS}" font-size="17" font-weight="800" fill="url(#gtitle)" filter="url(#tglow)">Caught in the wild · {len(d["exploits"])} exploit labels</text>
<text x="876" y="37" text-anchor="end" font-size="9.5" fill="{H_C2}" fill-opacity="0.75">top 12 · bar = hits (log) · 7 days</text>
{"".join(tiles)}
<rect x="24" y="264" width="852" height="24" rx="12" fill="url(#glass)" stroke="{H_C2}" stroke-opacity="0.35"/>
<g clip-path="url(#tkc)"><g><text x="880" y="280" font-size="10.5" letter-spacing="1" fill="{H_C2}">{ticker}   ◆   {ticker}</text>
<animateTransform attributeName="transform" type="translate" from="0 0" to="-3280 0" dur="45s" repeatCount="indefinite"/></g>
<rect x="26" y="264" width="60" height="24" fill="url(#tkl)"/><rect x="814" y="264" width="60" height="24" fill="url(#tkr)"/></g>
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
    """Holographic Earth spinning west→east (pure SVG/SMIL) on a glowing platform, with a glass HUD country list.
    Each 3° meridian column is one group; its projection is the affine map
    x = sin(A)·u, y = sin(φ)cos(A)·u − cos(φ)·v  (u = cos lat, v = sin lat, A = lon + θ),
    written as scale(sin A, 1)·skewY(atan(sin φ cos A)). Dots are zero-length round-capped
    strokes with vector-effect=non-scaling-stroke, so they stay round while the column squashes."""
    CX, CY, R = 215, 188, 140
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
        s = 2.5 + 5 * math.sqrt(v / top)
        b = f"{(k * 0.37) % 2:.2f}s"
        mv = (f'<animate attributeName="cx" values="{xs}" dur="{dur}s" repeatCount="indefinite"/>'
              f'<animate attributeName="cy" values="{ys}" dur="{dur}s" repeatCount="indefinite"/>')
        hits.append(
            f'<g opacity="0"><animate attributeName="opacity" values="{op}" dur="{dur}s" repeatCount="indefinite" calcMode="discrete"/>'
            f'<circle r="{s * 2.4:.1f}" fill="#ff6b8a" fill-opacity="0.25" filter="url(#soft)">{mv}</circle>'
            f'<circle r="{s:.1f}" fill="#ff6b8a" filter="url(#glow)">{mv}</circle>'
            f'<circle r="{s:.1f}" fill="none" stroke="#ffb3c2" stroke-width="1.4">{mv}'
            f'<animate attributeName="r" values="{s:.1f};{s * 3.4:.1f}" dur="2.2s" begin="{b}" repeatCount="indefinite"/>'
            f'<animate attributeName="stroke-opacity" values="0.9;0" dur="2.2s" begin="{b}" repeatCount="indefinite"/></circle></g>')

    grat = []
    for lat in (-60, -30, 0, 30, 60):
        la = math.radians(lat)
        grat.append(f'<ellipse cx="0" cy="{-R * cp * math.sin(la):.1f}" rx="{R * math.cos(la):.1f}" ry="{R * sp * math.cos(la):.1f}"/>')
    pole = f'<line x1="0" y1="{-R * cp - 18:.1f}" x2="0" y2="{R * cp + 18:.1f}"/>'

    legend = []
    for k, (c, v) in enumerate(countries[:6]):
        y = 112 + k * 38
        w = max(6, int(258 * v / top))
        legend.append(
            f'<text x="470" y="{y + 12}" font-size="10.5" fill="{H_C2}" fill-opacity="0.6">{k + 1:02d}</text>'
            f'<text x="496" y="{y + 13}" font-family="{H_SANS}" font-size="15" font-weight="800" fill="#f2fbff" filter="url(#tglow)">{esc(c)}</text>'
            f'<rect x="534" y="{y + 2}" width="258" height="10" rx="5" fill="#ff6b8a" fill-opacity="0.1"/>'
            f'<rect x="534" y="{y + 2}" width="{w}" height="10" rx="5" fill="url(#hb)" fill-opacity="{1 - 0.1 * k:.2f}" filter="url(#glow)"/>'
            f'<rect x="534" y="{y + 2}" width="16" height="10" rx="5" fill="#fff" fill-opacity="0">'
            f'<animate attributeName="x" values="534;{534 + max(0, w - 16)}" dur="{2.6 + 0.25 * k:.2f}s" repeatCount="indefinite" calcMode="spline" keyTimes="0;1" keySplines="0.45 0 0.55 1"/>'
            f'<animate attributeName="fill-opacity" values="0;0.55;0" dur="{2.6 + 0.25 * k:.2f}s" repeatCount="indefinite"/></rect>'
            f'<text x="872" y="{y + 12}" font-size="11.5" text-anchor="end" fill="#f2fbff">{n(v)}</text>')

    W, H = 900, 400
    orbit = f"M{R + 38} 0 A{R + 38} {(R + 38) * 0.22:.0f} 0 1 1 -{R + 38} 0 A{R + 38} {(R + 38) * 0.22:.0f} 0 1 1 {R + 38} 0"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{MONO}" role="img" aria-label="Rotating holographic Earth with attack sources">
<defs>{holo_defs(W, H)}
  <radialGradient id="sea" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#04163a" stop-opacity="0.92"/><stop offset="0.82" stop-color="#062456" stop-opacity="0.9"/><stop offset="1" stop-color="{H_C1}" stop-opacity="0.55"/></radialGradient>
  <radialGradient id="atm" cx="0.5" cy="0.5" r="0.5"><stop offset="0.78" stop-color="{H_C1}" stop-opacity="0.4"/><stop offset="0.88" stop-color="{H_C1}" stop-opacity="0.12"/><stop offset="1" stop-color="{H_C1}" stop-opacity="0"/></radialGradient>
  <linearGradient id="hb" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ff2e63"/><stop offset="1" stop-color="#ffb3c2"/></linearGradient>
</defs>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#bg)"/>{holo_bokeh(W, H, 24, H)}
{holo_platform(CX, CY + R + 22, R * 0.95, 20)}
<g transform="translate({CX} {CY})">
  <circle r="{R + 30}" fill="url(#atm)"><animate attributeName="r" values="{R + 26};{R + 34};{R + 26}" dur="6s" repeatCount="indefinite"/></circle>
  <g transform="rotate(-16)" fill="none"><path d="M-{R + 38} 0 A{R + 38} {(R + 38) * 0.22:.0f} 0 0 1 {R + 38} 0" stroke="{H_C2}" stroke-opacity="0.3"/></g>
  <circle r="{R}" fill="url(#sea)"/>
  <g fill="none" stroke="{H_C2}" stroke-opacity="0.16">{"".join(grat)}{pole}</g>
  <g stroke="{H_C2}" stroke-width="2.4" stroke-linecap="round" vector-effect="non-scaling-stroke" filter="url(#glow)">{land.replace('<path d=', '<path vector-effect="non-scaling-stroke" d=')}</g>
  {"".join(hits)}
  <circle r="{R}" fill="none" stroke="{H_C2}" stroke-opacity="0.85" stroke-width="1.4" filter="url(#glow)"/>
  <g transform="rotate(-16)" fill="none"><path d="M{R + 38} 0 A{R + 38} {(R + 38) * 0.22:.0f} 0 0 1 -{R + 38} 0" stroke="{H_C2}" stroke-opacity="0.85" stroke-width="1.4" filter="url(#glow)"/>
  {holo_spark(orbit, 9, "0s")}</g>
</g>
<rect x="452" y="88" width="430" height="246" rx="10" fill="url(#glass)" stroke="{H_C2}" stroke-opacity="0.4"/>
<path d="M452 100 V97 A9 9 0 0 1 461 88 H488" fill="none" stroke="#fff" stroke-opacity="0.85" stroke-width="1.3"/>
</g>
<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="13.5" fill="none" stroke="{H_C1}" stroke-opacity="0.45"/>
<circle cx="458" cy="38" r="4.5" fill="#ff6b8a" filter="url(#glow)"><animate attributeName="opacity" values="1;0.3;1" dur="1.2s" repeatCount="indefinite"/></circle>
<text x="472" y="44" font-family="{H_SANS}" font-size="18" font-weight="800" fill="url(#gtitle)" filter="url(#tglow)">Where attacks come from</text>
<text x="472" y="64" font-size="9.5" letter-spacing="2" fill="{H_C2}" fill-opacity="0.8">LAST 7 DAYS · {n(d["totals"]["sessions"])} SESSIONS · {nctry(d)} COUNTRIES</text>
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


# ── Holographic blue style (teo's reference images, 2026-12-14): soft light, glass HUD, perspective floor ──
H_C1, H_C2, H_WHITE = "#29b6ff", "#7fe3ff", "#e9f8ff"
H_ICON = {
    "radar": '<circle r="11"/><circle r="6"/><path d="M0 0 L8.5 -7"/><circle cx="5" cy="4" r="1.3"/>',
    "gauge": '<path d="M-11 5 A11 11 0 1 1 11 5"/><path d="M0 3 L6 -6"/><path d="M-7 5 H7"/>',
    "link": '<path d="M-2.5 3.5 L3.5 -2.5"/><path d="M-1 -6 L2.5 -9.5 A4.2 4.2 0 0 1 9.5 -2.5 L6 1"/><path d="M1 6 L-2.5 9.5 A4.2 4.2 0 0 1 -9.5 2.5 L-6 -1"/>',
    "search": '<circle cx="-2.5" cy="-2.5" r="7.5"/><path d="M3.5 3.5 L10 10"/>',
    "bell": '<path d="M-8 6 V-1 A8 8 0 0 1 8 -1 V6 L10 8.5 H-10 Z"/><path d="M-2.5 11.5 H2.5"/>',
    "shield": '<path d="M0 -12 L10 -8.5 V-1 C10 6.5 5 10.5 0 12 C-5 10.5 -10 6.5 -10 -1 V-8.5 Z"/><path d="M-4.5 0 L-1.2 3.3 L5 -3"/>',
    "target": '<circle r="11"/><circle r="6.5"/><circle r="2"/>',
}


def holo_defs(W, H):
    """Shared defs: soft two-stage glow (wide faint halo + tight core), bokeh blur, glass, beams."""
    return f'''<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#020a1c"/><stop offset="0.6" stop-color="#051a3d"/><stop offset="1" stop-color="#03102a"/></linearGradient>
  <radialGradient id="floorglow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{H_C1}" stop-opacity="0.2"/><stop offset="0.6" stop-color="{H_C1}" stop-opacity="0.07"/><stop offset="1" stop-color="{H_C1}" stop-opacity="0"/></radialGradient>
  <radialGradient id="disc" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#0d3b78" stop-opacity="0.9"/><stop offset="0.75" stop-color="#0b2f63" stop-opacity="0.85"/><stop offset="1" stop-color="{H_C1}" stop-opacity="0.45"/></radialGradient>
  <radialGradient id="halo" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{H_C1}" stop-opacity="0.32"/><stop offset="0.5" stop-color="{H_C1}" stop-opacity="0.1"/><stop offset="1" stop-color="{H_C1}" stop-opacity="0"/></radialGradient>
  <radialGradient id="spark" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#ffffff"/><stop offset="0.35" stop-color="{H_C2}" stop-opacity="0.7"/><stop offset="1" stop-color="{H_C1}" stop-opacity="0"/></radialGradient>
  <linearGradient id="beam" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{H_C2}" stop-opacity="0.26"/><stop offset="0.55" stop-color="{H_C2}" stop-opacity="0.08"/><stop offset="1" stop-color="{H_C2}" stop-opacity="0"/></linearGradient>
  <linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1a5ab0" stop-opacity="0.36"/><stop offset="1" stop-color="#0a2a5c" stop-opacity="0.2"/></linearGradient>
  <linearGradient id="fadeg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="0.35" stop-color="#fff" stop-opacity="0.18"/><stop offset="1" stop-color="#fff" stop-opacity="0.42"/></linearGradient>
  <mask id="floorfade"><rect x="0" y="0" width="{W}" height="{H}" fill="url(#fadeg)"/></mask>
  <filter id="glow" x="-60%" y="-60%" width="220%" height="220%">
    <feGaussianBlur in="SourceGraphic" stdDeviation="4" result="wide"/>
    <feColorMatrix in="wide" type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 0.55 0" result="wideSoft"/>
    <feGaussianBlur in="SourceGraphic" stdDeviation="1.2" result="core"/>
    <feMerge><feMergeNode in="wideSoft"/><feMergeNode in="core"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <filter id="soft" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="8"/></filter>
  <filter id="tglow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur in="SourceGraphic" stdDeviation="2.2" result="b"/>
    <feColorMatrix in="b" type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 0.45 0" result="bs"/><feMerge><feMergeNode in="bs"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <radialGradient id="pglow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{H_C2}" stop-opacity="0.55"/><stop offset="0.45" stop-color="{H_C1}" stop-opacity="0.22"/><stop offset="1" stop-color="{H_C1}" stop-opacity="0"/></radialGradient>
  <linearGradient id="rim" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{H_C2}" stop-opacity="0.45"/><stop offset="0.5" stop-color="#ffffff"/><stop offset="1" stop-color="{H_C2}" stop-opacity="0.45"/></linearGradient>
  <linearGradient id="gtitle" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#9fe6ff"/></linearGradient>
  <linearGradient id="gnum" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#9fe6ff"/></linearGradient>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath>'''


H_SANS = "Inter,'Segoe UI',Helvetica,Arial,sans-serif"


def holo_platform(x, y, rx, ry, k=0):
    """Soft holo platform: glow pool, dim back rim, bright front rim, slow inner ring, expanding ripple."""
    back = f"M{x - rx} {y} A{rx} {ry} 0 0 1 {x + rx} {y}"
    front = f"M{x + rx} {y} A{rx} {ry} 0 0 1 {x - rx} {y}"
    b = f"{k * 0.9:.1f}s"
    spl = 'calcMode="spline" keyTimes="0;1" keySplines="0.2 0.6 0.4 1"'
    return (f'<ellipse cx="{x}" cy="{y}" rx="{rx * 1.1:.0f}" ry="{ry * 2.2:.0f}" fill="url(#pglow)"/>'
            f'<path d="{back}" fill="none" stroke="{H_C2}" stroke-opacity="0.5" stroke-width="1.2"/>'
            f'<ellipse cx="{x}" cy="{y}" rx="{rx * 0.72:.0f}" ry="{ry * 0.72:.1f}" fill="none" stroke="{H_C2}" stroke-opacity="0.75" stroke-width="1.2" stroke-dasharray="2 6">'
            f'<animate attributeName="stroke-dashoffset" values="0;-48" dur="5s" repeatCount="indefinite"/></ellipse>'
            f'<ellipse cx="{x}" cy="{y}" rx="{rx * 0.3:.0f}" ry="{ry * 0.3:.1f}" fill="none" stroke="{H_C2}" stroke-width="1.2" opacity="0">'
            f'<animate attributeName="rx" values="{rx * 0.3:.0f};{rx * 1.08:.0f}" dur="3.2s" begin="{b}" repeatCount="indefinite" {spl}/>'
            f'<animate attributeName="ry" values="{ry * 0.3:.1f};{ry * 1.08:.1f}" dur="3.2s" begin="{b}" repeatCount="indefinite" {spl}/>'
            f'<animate attributeName="opacity" values="0;0.8;0" keyTimes="0;0.15;1" dur="3.2s" begin="{b}" repeatCount="indefinite"/></ellipse>'
            f'<path d="{front}" fill="none" stroke="{H_C2}" stroke-opacity="0.35" stroke-width="6" filter="url(#soft)"/>'
            f'<path d="{front}" fill="none" stroke="url(#rim)" stroke-width="2.2" filter="url(#glow)"/>')


def holo_bokeh(W, H, count=26, hmax=190):
    out = []
    for k in range(count):
        x, y = (k * 151 + 37) % W, (k * 67 + 23) % hmax
        r = 4 + (k % 5) * 2.6
        out.append(f'<circle cx="{x}" cy="{y}" r="{r:.1f}" fill="{H_C1 if k % 3 else H_C2}" fill-opacity="{0.05 + (k % 4) * 0.02:.3f}" filter="url(#soft)"/>')
    return "".join(out)


def holo_streak(uid, x1, y1, x2, y2, bend=14, w=1.4, op=0.85):
    """A light streak that fades in and out at both ends (no hard line ends)."""
    dd = f"M{x1} {y1} C{x1 + (x2 - x1) * 0.3:.1f} {y1 - bend}, {x2 - (x2 - x1) * 0.3:.1f} {y2 + bend}, {x2} {y2}"
    grad = (f'<linearGradient id="{uid}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="0" x2="{x2}" y2="0">'
            f'<stop offset="0" stop-color="{H_C2}" stop-opacity="0"/><stop offset="0.2" stop-color="{H_C2}" stop-opacity="{op}"/>'
            f'<stop offset="0.8" stop-color="{H_C2}" stop-opacity="{op}"/><stop offset="1" stop-color="{H_C2}" stop-opacity="0"/></linearGradient>')
    return dd, (grad + f'<path d="{dd}" fill="none" stroke="url(#{uid})" stroke-width="{w * 4:.1f}" stroke-opacity="0.18" stroke-linecap="round"/>'
                f'<path d="{dd}" fill="none" stroke="url(#{uid})" stroke-width="{w}" stroke-linecap="round"/>')


def holo_spark(path, dur, begin):
    """Soft spark with an eased motion (slow-in, slow-out) so the light glides instead of ticking."""
    ease = 'calcMode="spline" keyTimes="0;1" keySplines="0.45 0 0.55 1" keyPoints="0;1"'
    fade = f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.15;0.85;1" dur="{dur}s" begin="{begin}" repeatCount="indefinite"/>'
    return (f'<g opacity="0"><circle r="6" fill="url(#spark)"/><circle r="1.6" fill="#fff"/>'
            f'<animateMotion path="{path}" dur="{dur}s" begin="{begin}" repeatCount="indefinite" {ease}/>{fade}</g>')


def pipeline_svg(d):
    """Holographic pipeline: floating holo icons on glowing floor platforms, soft light streaks, glass HUD numbers.
    The white arc around each icon is the count on a log scale."""
    t = d["totals"]
    intel, osint = _agent(d, "threat-intel") or [0], _agent(d, "osint") or [0]
    st = [("CAPTURE", "attacks hit the bait", t["attack_sessions"], "sessions", "radar"),
          ("SCORE", "teobrain 0-100", t["high"], "scored high", "gauge"),
          ("MATCH", "C2 &amp; blocklists", intel[0], "intel matches", "link"),
          ("TRACE", "OSINT profile", osint[0], "sources traced", "search"),
          ("REACT", "alert &amp; block", d.get("alerts", 0), "alerts", "bell")]
    W, H = 900, 300
    XS = [102, 276, 450, 624, 798]
    IY, FY = 118, 204
    top = math.log10(max(st[0][2], 10))
    p = [holo_bokeh(W, H)]
    tr = []
    for k in range(9):
        x0, y0 = 20 + k * 100, 30 + (k * 37) % 60
        tr.append(f'<path d="M{x0} {y0} h{30 + k % 3 * 12} l14 14 h{40 + (k * 13) % 30}"/><circle cx="{x0}" cy="{y0}" r="1.8" fill="{H_C1}"/>')
    p.append(f'<g fill="none" stroke="{H_C1}" stroke-opacity="0.11" stroke-width="1">{"".join(tr)}</g>')
    VX, VY, HZ = 450, 120, 176
    g = []
    for k in range(-14, 15):
        xb = VX + k * 70
        xh = VX + (xb - VX) * (HZ - VY) / (H - VY)
        g.append(f'<line x1="{xh:.1f}" y1="{HZ}" x2="{xb:.1f}" y2="{H}"/>')
    for k in range(9):
        y = HZ + (H - HZ) * (k / 8) ** 1.7
        g.append(f'<line x1="0" y1="{y:.1f}" x2="{W}" y2="{y:.1f}"/>')
    p.append(f'<g stroke="{H_C1}" stroke-width="0.8" mask="url(#floorfade)">{"".join(g)}</g>')
    p.append(f'<ellipse cx="450" cy="{FY + 10}" rx="440" ry="54" fill="url(#floorglow)"/>')
    for k in range(4):
        x1, x2 = XS[k] + 40, XS[k + 1] - 40
        for j, (dy, op, w) in enumerate([(-5, 0.28, 0.8), (0, 0.8, 1.3), (5, 0.28, 0.8)]):
            dd, s = holo_streak(f"st{k}{j}", x1, IY + dy, x2, IY + dy, 14, w, op)
            p.append(s)
            if j == 1:
                for q in range(2):
                    p.append(holo_spark(dd, 2.2, f"-{q * 1.1 + k * 0.3:.2f}s"))
    for k, (title, sub, v, unit, ic) in enumerate(st):
        x = XS[k]
        frac = math.log10(max(v, 1) + 1) / top
        p.append(f'<path d="M{x - 32} {FY} L{x - 15} {IY + 22} H{x + 15} L{x + 32} {FY} Z" fill="url(#beam)" filter="url(#soft)"/>')
        p.append(f'<ellipse cx="{x}" cy="{FY}" rx="54" ry="13" fill="{H_C1}" fill-opacity="0.08" stroke="{H_C2}" stroke-opacity="0.85" stroke-width="1.3" filter="url(#glow)"/>')
        p.append(f'<ellipse cx="{x}" cy="{FY}" rx="40" ry="9" fill="none" stroke="{H_C2}" stroke-opacity="0.6" stroke-dasharray="3 5">'
                 f'<animate attributeName="stroke-dashoffset" values="0;-32" dur="3s" repeatCount="indefinite"/></ellipse>')
        p.append(f'<ellipse cx="{x}" cy="{FY}" rx="66" ry="17" fill="none" stroke="{H_C1}" stroke-opacity="0.25"/>')
        p.append(f'<circle cx="{x}" cy="{IY}" r="58" fill="url(#halo)"><animate attributeName="r" values="54;60;54" dur="{4 + k * 0.4:.1f}s" repeatCount="indefinite"/></circle>')
        p.append(f'<circle cx="{x}" cy="{IY}" r="30" fill="url(#disc)" stroke="{H_C2}" stroke-opacity="0.9" stroke-width="1.3" filter="url(#glow)"/>')
        p.append(f'<g transform="translate({x} {IY})"><circle r="37" fill="none" stroke="{H_C2}" stroke-opacity="0.4" stroke-width="2" stroke-dasharray="1 4.6">'
                 f'<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="{16 + k * 2}s" repeatCount="indefinite"/></circle></g>')
        circ = 2 * math.pi * 41
        p.append(f'<circle cx="{x}" cy="{IY}" r="41" fill="none" stroke="{H_WHITE}" stroke-opacity="0.9" stroke-width="1.8" stroke-linecap="round" filter="url(#glow)" '
                 f'stroke-dasharray="{circ * frac:.1f} {circ:.1f}" transform="rotate(-90 {x} {IY})"/>')
        p.append(f'<g transform="translate({x} {IY})" fill="none" stroke="{H_WHITE}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" filter="url(#glow)">{H_ICON[ic]}</g>')
        p.append(f'<text x="{x}" y="50" text-anchor="middle" font-size="12" font-weight="700" letter-spacing="3.5" fill="{H_C2}" filter="url(#glow)">{title}</text>')
        p.append(f'<text x="{x}" y="65" text-anchor="middle" font-size="8.5" fill="{H_WHITE}" fill-opacity="0.55">{sub}</text>')
        p.append(f'<rect x="{x - 66}" y="226" width="132" height="46" rx="7" fill="url(#glass)" stroke="{H_C2}" stroke-opacity="0.45"/>')
        p.append(f'<path d="M{x - 66} 236 V233 A7 7 0 0 1 {x - 59} 226 H{x - 40}" fill="none" stroke="{H_WHITE}" stroke-opacity="0.85" stroke-width="1.4"/>')
        p.append(f'<text x="{x}" y="252" text-anchor="middle" font-size="18" font-weight="700" fill="{H_WHITE}" filter="url(#glow)">{n(v)}</text>')  # ints only
        p.append(f'<text x="{x}" y="265" text-anchor="middle" font-size="8" letter-spacing="1.5" fill="{H_C2}">{unit.upper()}</text>')
    label = (f"How an attack flows through the honeypot over 7 days: {n(st[0][2])} sessions captured (misdirected traffic excluded), "
             f"{n(st[1][2])} scored high, {n(st[2][2])} matched to C2 and blocklists, {n(st[3][2])} traced with OSINT, "
             f"{n(st[4][2])} alerts; passive collection, never attacks back")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{MONO}" role="img" aria-label="{label}">
<defs>{holo_defs(W, H)}</defs>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#bg)"/>{"".join(p)}</g>
<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="13.5" fill="none" stroke="{H_C1}" stroke-opacity="0.4"/>
<text x="24" y="24" font-size="10" letter-spacing="3" fill="{H_C2}" fill-opacity="0.85">FROM ATTACK TO INTELLIGENCE · 7D</text>
<text x="876" y="24" text-anchor="end" font-size="9" letter-spacing="1" fill="{H_C2}" fill-opacity="0.6">ring = log scale · passive, never attacks back</text>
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
    """Holographic intel card: a sphere made of light dots with a soft orbit ring (like teo's 'AI sphere' reference),
    and a glass HUD panel with the platform number. Status pill: green = PUBLIC, amber = SELF-REPORTED."""
    num = n(number) if isinstance(number, int) else esc(number)
    W, H = 440, 170
    CX, CY, R = 82, 86, 46
    tilt = math.radians(18)
    dots = []
    for lat in range(-75, 76, 15):
        la = math.radians(lat)
        step = max(10, int(12 / max(math.cos(la), 0.3)))
        for lon in range(0, 360, step):
            lo = math.radians(lon + lat * 0.7)
            x = R * math.cos(la) * math.sin(lo)
            y0 = -R * math.sin(la)
            z0 = R * math.cos(la) * math.cos(lo)
            y = y0 * math.cos(tilt) - z0 * math.sin(tilt)
            z = y0 * math.sin(tilt) + z0 * math.cos(tilt)
            op = 0.18 + 0.82 * (z + R) / (2 * R)
            dots.append(f'<circle cx="{CX + x:.1f}" cy="{CY + y:.1f}" r="{0.7 + 0.9 * (z + R) / (2 * R):.2f}" fill-opacity="{op:.2f}"/>')
    ring_back = f'M{CX - 64} {CY} A64 16 0 0 1 {CX + 64} {CY}'
    ring_front = f'M{CX + 64} {CY} A64 16 0 0 1 {CX - 64} {CY}'
    full = f'M{CX + 64} {CY} A64 16 0 0 1 {CX - 64} {CY} A64 16 0 0 1 {CX + 64} {CY}'
    pill_col = "#ffc857" if tag == "SELF-REPORTED" else "#5ee7a0"
    pill = f"{tag} · {esc(sub)}"
    pw = min(238, 30 + len(pill) * 6.4)
    ic = icon if icon in H_ICON else "shield"
    body = f'''<defs>{holo_defs(W, H)}</defs>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#bg)"/>{holo_bokeh(W, H, 14, H)}
<g fill="none" stroke="{H_C1}" stroke-opacity="0.1"><path d="M300 20 h40 l12 12 h70"/><path d="M180 150 h50 l10 -10 h60"/></g></g>
<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="13.5" fill="none" stroke="{H_C1}" stroke-opacity="0.45"/>
<circle cx="{CX}" cy="{CY}" r="70" fill="url(#halo)"><animate attributeName="r" values="64;72;64" dur="4.5s" repeatCount="indefinite"/></circle>
<g transform="rotate(-14 {CX} {CY})"><path d="{ring_back}" fill="none" stroke="{H_C2}" stroke-opacity="0.35" stroke-width="1.2"/></g>
<g fill="{H_C2}" filter="url(#glow)">{"".join(dots)}</g>
<circle cx="{CX}" cy="{CY}" r="22" fill="url(#disc)" stroke="{H_C2}" stroke-opacity="0.8" stroke-width="1.2" filter="url(#glow)"/>
<g transform="translate({CX} {CY})" fill="none" stroke="{H_WHITE}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" filter="url(#glow)">{H_ICON[ic]}</g>
<g transform="rotate(-14 {CX} {CY})"><path d="{ring_front}" fill="none" stroke="{H_C2}" stroke-opacity="0.85" stroke-width="1.5" filter="url(#glow)"/>
{holo_spark(full, 4.5, "0s")}</g>
<rect x="160" y="22" width="262" height="126" rx="10" fill="url(#glass)" stroke="{H_C2}" stroke-opacity="0.45"/>
<path d="M160 34 V31 A9 9 0 0 1 169 22 H196" fill="none" stroke="{H_WHITE}" stroke-opacity="0.85" stroke-width="1.4"/>
<path d="M422 136 V139 A9 9 0 0 1 413 148 H386" fill="none" stroke="{H_WHITE}" stroke-opacity="0.85" stroke-width="1.4"/>
<text x="176" y="46" font-size="11" font-weight="700" letter-spacing="2.5" fill="{H_C2}"{fit(esc(platform).upper(), 11, 2.5, 236)}>{esc(platform).upper()}</text>
<text x="174" y="92" font-size="40" font-weight="700" fill="{H_WHITE}" filter="url(#glow)"{fit(num, 40, 0, 236)}>{num}</text>
<text x="176" y="111" font-size="10.5" letter-spacing="2.5" fill="{H_C2}"{fit(esc(unit).upper(), 10.5, 2.5, 236)}>{esc(unit).upper()}</text>
<rect x="174" y="120" width="{pw:.0f}" height="20" rx="10" fill="{pill_col}" fill-opacity="0.1" stroke="{pill_col}" stroke-opacity="0.55"/>
<circle cx="186" cy="130" r="3.2" fill="{pill_col}"><animate attributeName="opacity" values="1;0.3;1" dur="2s" repeatCount="indefinite"/></circle>
<text x="195" y="134" font-size="10" fill="{pill_col}"{fit(pill, 10, 0, pw - 30)}>{pill}</text>'''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{MONO}" '
            f'role="img" aria-label="{esc(platform)}: {num} {esc(unit)}">{body}</svg>\n')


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


# ── Performance pass: no blur filters on moving elements (they cause FPS drops) ──
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
ANIM = {f"{{{SVG_NS}}}{t}" for t in ("animate", "animateTransform", "animateMotion", "set")}
CHEAP_GLOW = ('<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">'
              '<feGaussianBlur in="SourceGraphic" stdDeviation="1.6" result="b"/>'
              '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')


def lite(svg):
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    root = ET.fromstring(svg)
    removed = 0

    def walk(el, animated_parent):
        nonlocal removed
        kids = list(el)
        self_anim = any(k.tag in ANIM for k in kids)
        moving = animated_parent or self_anim
        if "filter" in el.attrib and el.tag != f"{{{SVG_NS}}}filter":
            if moving or any(d.tag in ANIM for d in el.iter()):
                del el.attrib["filter"]
                removed += 1
        for k in kids:
            walk(k, moving)
    walk(root, False)
    out = ET.tostring(root, encoding="unicode")
    out = re.sub(r'<filter id="glow"[^>]*>.*?</filter>', CHEAP_GLOW, out, count=1, flags=re.S)
    return out + "\n", removed


def save_svg(name, svg):
    out, _ = lite(stamp(svg))
    open(name, "w", encoding="utf-8").write(out)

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
                # a forbidden key is only a leak if it carries data (the public feed keeps e.g. "payload": "" masked)
                if FORBIDDEN_KEY.search(str(k)) and v not in ("", None, [], {}, "[]", "{}"):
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
