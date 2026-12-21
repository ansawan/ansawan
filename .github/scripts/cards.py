"""Builds the GitHub stats and top-languages cards for the profile README.
Runs in GitHub Actions once a day and writes assets/stats.svg and assets/top-langs.svg."""
import json, os, urllib.request
from html import escape

USER = os.environ.get("GH_USER", "ansawan")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
RED, BG, TXT, MUT, LINE = "#E11D2E", "#0d0d0d", "#ffffff", "#a3a3a3", "#262626"
FONT = "font-family:'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"

def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": USER,
                                               **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def repos():
    out, page = [], 1
    while True:
        batch = get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner")
        out += batch
        if len(batch) < 100: return out
        page += 1

def count(q):
    try: return get(f"https://api.github.com/search/issues?q={q}&per_page=1")["total_count"]
    except Exception: return 0

def commits():
    try: return get(f"https://api.github.com/search/commits?q=author:{USER}&per_page=1")["total_count"]
    except Exception: return 0

def card(w, h, title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{BG}" stroke="{RED}"/>
<text x="25" y="35" style="{FONT};font-size:18px;font-weight:700" fill="{RED}">{escape(title)}</text>
{body}</svg>'''

def stats_svg(rs, user):
    own = [r for r in rs if not r["fork"]]
    rows = [("Total stars", sum(r["stargazers_count"] for r in own)), ("Total commits", commits()),
            ("Pull requests", count(f"author:{USER}+type:pr")), ("Issues", count(f"author:{USER}+type:issue")),
            ("Public repos", len(own)), ("Followers", user.get("followers", 0))]
    body = "".join(f'<circle cx="31" cy="{66+i*24}" r="4" fill="{RED}"/>'
                   f'<text x="45" y="{71+i*24}" style="{FONT};font-size:14px" fill="{TXT}">{k}:</text>'
                   f'<text x="250" y="{71+i*24}" style="{FONT};font-size:14px;font-weight:700" fill="{TXT}">{v:,}</text>'
                   for i, (k, v) in enumerate(rows))
    return card(330, 210, f"{user.get('name') or USER}'s GitHub Stats", body)

def langs_svg(rs):
    totals = {}
    for r in rs:
        if r["fork"]: continue
        try:
            for k, v in get(r["languages_url"]).items(): totals[k] = totals.get(k, 0) + v
        except Exception: pass
    top = sorted(totals.items(), key=lambda x: -x[1])[:8]
    s = sum(v for _, v in top) or 1
    shades = [RED, "#ff4d5a", "#b3121f", "#ff8a93", "#7a0c15", "#ffffff", "#a3a3a3", "#5c5c5c"]
    bar, x = "", 25
    for i, (k, v) in enumerate(top):
        wpx = 280 * v / s
        bar += f'<rect x="{x:.1f}" y="52" width="{wpx:.1f}" height="8" fill="{shades[i]}"/>'
        x += wpx
    leg = "".join(f'<circle cx="{31+(i%2)*150}" cy="{82+(i//2)*24}" r="5" fill="{shades[i]}"/>'
                  f'<text x="{42+(i%2)*150}" y="{87+(i//2)*24}" style="{FONT};font-size:13px" fill="{TXT}">{escape(k)} '
                  f'<tspan fill="{MUT}">{100*v/s:.1f}%</tspan></text>' for i, (k, v) in enumerate(top))
    h = 100 + ((len(top) + 1) // 2) * 24
    return card(330, max(h, 210), "Most Used Languages", f'<clipPath id="c"><rect x="25" y="52" width="280" height="8" rx="4"/></clipPath><g clip-path="url(#c)">{bar}</g>{leg}')

if __name__ == "__main__":
    rs = repos(); user = get(f"https://api.github.com/users/{USER}")
    os.makedirs("assets", exist_ok=True)
    open("assets/stats.svg", "w").write(stats_svg(rs, user))
    open("assets/top-langs.svg", "w").write(langs_svg(rs))
    print("cards written")
