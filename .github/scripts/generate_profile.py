import datetime
import json
import os
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GITHUB_USER", "SpyderendD")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
os.makedirs("assets", exist_ok=True)


def http_json(url, method="GET", body=None, headers=None):
    hdrs = {"User-Agent": "SpyderendD-Pixel-Studio"}
    if headers:
        hdrs.update(headers)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_weather():
    # Vreme live in Romania (Bucuresti) via Open-Meteo (fara API key)
    url = (
        "https://api.open-meteo.com/v1/forecast"
        "?latitude=44.4268&longitude=26.1025"
        "&current=temperature_2m,weather_code,is_day"
        "&timezone=Europe%2FBucharest"
    )
    try:
        cur = http_json(url).get("current", {})
        temp = round(float(cur.get("temperature_2m", 10)))
        code = int(cur.get("weather_code", 0))
        is_day = int(cur.get("is_day", 1)) == 1
        if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99):
            kind, label = "rain", "Ploaie"
        elif code in (71, 73, 75, 77, 85, 86):
            kind, label = "snow", "Ninsoare"
        elif code in (1, 2, 3, 45, 48):
            kind, label = "cloudy", "Noros"
        else:
            kind, label = ("sunny" if is_day else "night"), ("Senin" if is_day else "Noapte senina")
        return {"temp": temp, "kind": kind, "is_day": is_day, "label": label}
    except Exception:
        return {"temp": 12, "kind": "night", "is_day": False, "label": "Noapte senina"}


def get_github_data():
    data = {
        "commits": 133,
        "prs": 0,
        "stars": 1,
        "repos_count": 4,
        "followers": 0,
        "this_year": 136,
        "current_streak": 0,
        "best_streak": 3,
        "latest_commit": "feat: beast mode activated",
        "weeks": [],
        "top_langs": [("JavaScript", "#f7df1e", 45), ("TypeScript", "#3178c6", 30), ("CSS", "#563d7c", 15), ("HTML", "#e34c26", 10)],
        "projects": [
            {"name": "SpyderendD", "desc": "Profile & Pixel Cyber Studio", "stars": 1, "lang": "Markdown", "color": "#00f7ff"},
            {"name": "Mera-Alin-David", "desc": "Personal portfolio & experiments", "stars": 0, "lang": "CSS", "color": "#8957e5"},
            {"name": "Sweet-Cakes-Gabriella", "desc": "Modern sweet shop web project", "stars": 0, "lang": "TypeScript", "color": "#3178c6"},
            {"name": "invatam-impreuna", "desc": "Platforma educationala pentru elevi", "stars": 0, "lang": "TypeScript", "color": "#3fb950"},
        ],
    }

    if TOKEN:
        query = """
        query($login: String!) {
          user(login: $login) {
            followers { totalCount }
            pullRequests { totalCount }
            repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: UPDATED_AT, direction: DESC}) {
              totalCount
              nodes {
                name
                description
                stargazerCount
                primaryLanguage { name color }
                languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
                  edges { size node { name color } }
                }
              }
            }
            contributionsCollection {
              totalCommitContributions
              restrictedContributionsCount
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    contributionCount
                    date
                  }
                }
              }
            }
          }
        }
        """
        try:
            res = http_json(
                "https://api.github.com/graphql",
                method="POST",
                body={"query": query, "variables": {"login": USER}},
                headers={"Authorization": f"Bearer {TOKEN}"},
            )
            u = res.get("data", {}).get("user")
            if u:
                data["followers"] = u["followers"]["totalCount"]
                data["prs"] = u["pullRequests"]["totalCount"]
                repos = u["repositories"]["nodes"]
                data["repos_count"] = u["repositories"]["totalCount"]
                data["stars"] = sum(r["stargazerCount"] for r in repos)

                cc = u["contributionsCollection"]
                data["commits"] = cc["totalCommitContributions"] + cc["restrictedContributionsCount"]
                cal = cc["contributionCalendar"]
                data["this_year"] = cal["totalContributions"]
                weeks = cal["weeks"]
                data["weeks"] = weeks[-26:]

                # Calcul streak real
                days = [d for w in weeks for d in w["contributionDays"]]
                best = 0
                run = 0
                for d in days:
                    if d["contributionCount"] > 0:
                        run += 1
                        if run > best:
                            best = run
                    else:
                        run = 0
                cur = 0
                if days:
                    idx = len(days) - 1
                    if days[idx]["contributionCount"] == 0 and idx > 0:
                        idx -= 1
                    while idx >= 0 and days[idx]["contributionCount"] > 0:
                        cur += 1
                        idx -= 1
                data["best_streak"] = best
                data["current_streak"] = cur

                # Top limbaje reale
                lang_totals = {}
                lang_colors = {}
                for r in repos:
                    for edge in r.get("languages", {}).get("edges", []):
                        lname = edge["node"]["name"]
                        lcolor = edge["node"]["color"] or "#00f7ff"
                        lang_totals[lname] = lang_totals.get(lname, 0) + edge["size"]
                        lang_colors[lname] = lcolor
                total_bytes = sum(lang_totals.values())
                if total_bytes > 0:
                    sorted_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:4]
                    data["top_langs"] = [
                        (k, lang_colors[k], max(1, round(v * 100 / total_bytes))) for k, v in sorted_langs
                    ]

                # Mapare reala pe cele 4 proiecte
                repo_map = {r["name"].lower(): r for r in repos}
                for p in data["projects"]:
                    match = repo_map.get(p["name"].lower())
                    if match:
                        p["stars"] = match["stargazerCount"]
                        if match["description"]:
                            p["desc"] = match["description"][:40]
                        if match["primaryLanguage"]:
                            p["lang"] = match["primaryLanguage"]["name"]
                            p["color"] = match["primaryLanguage"]["color"] or p["color"]
        except Exception:
            pass

    # Ultimul mesaj de commit public
    try:
        headers = {"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}
        events = http_json(f"https://api.github.com/users/{USER}/events/public", headers=headers)
        for ev in events:
            if ev.get("type") == "PushEvent":
                commits = ev.get("payload", {}).get("commits", [])
                if commits:
                    msg = commits[-1].get("message", "").splitlines()[0]
                    if msg:
                        data["latest_commit"] = msg[:28]
                        break
    except Exception:
        pass

    return data


def write_hero(weather, gh):
    sky = "#1e40af" if weather["is_day"] else "#09192f"
    celestial = (
        '<circle cx="138" cy="70" r="12" fill="#facc15"/>'
        if weather["is_day"]
        else '<rect x="128" y="60" width="20" height="20" rx="2" fill="#00f7ff" opacity="0.9"/><rect x="134" y="62" width="14" height="14" fill="#09192f"/>'
    )
    stars = ""
    if not weather["is_day"]:
        stars = (
            '<rect class="star1" x="62" y="64" width="3" height="3" fill="#e6edf3"/>'
            '<rect class="star2" x="96" y="58" width="3" height="3" fill="#00f7ff"/>'
            '<rect class="star1" x="148" y="88" width="3" height="3" fill="#e6edf3"/>'
            '<rect class="star2" x="72" y="108" width="3" height="3" fill="#79c0ff"/>'
        )
    precip = ""
    if weather["kind"] == "rain":
        precip = (
            '<g class="rain" fill="#38bdf8">'
            '<rect x="60" y="70" width="2" height="10"/><rect x="82" y="92" width="2" height="10"/>'
            '<rect x="114" y="68" width="2" height="10"/><rect x="142" y="96" width="2" height="10"/>'
            '<rect x="74" y="114" width="2" height="10"/><rect x="126" y="116" width="2" height="10"/>'
            "</g>"
        )
    elif weather["kind"] == "snow":
        precip = (
            '<g class="rain" fill="#ffffff">'
            '<rect x="62" y="72" width="4" height="4"/><rect x="92" y="94" width="4" height="4"/>'
            '<rect x="120" y="74" width="4" height="4"/><rect x="144" y="106" width="4" height="4"/>'
            "</g>"
        )

    # Carti pe raft in functie de limbajele reale
    books = ""
    bx = 662
    for idx, (lname, lcol, _) in enumerate(gh["top_langs"][:4]):
        h = 34 - (idx % 2) * 5
        books += f'<rect x="{bx}" y="{148 - h}" width="14" height="{h}" fill="{escape(lcol)}"/>'
        bx += 17

    commit_txt = escape(gh["latest_commit"])
    weather_txt = escape(f"RO · {weather['temp']}°C · {weather['label']}")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 315" width="880" height="315">
  <style>
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.45; }} }}
    @keyframes twinkle {{ 0%, 100% {{ opacity: 0.9; }} 50% {{ opacity: 0.2; }} }}
    @keyframes drift {{ 0%, 100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(12px); }} }}
    @keyframes fall {{ 0% {{ transform: translateY(-10px); opacity: 0.9; }} 100% {{ transform: translateY(20px); opacity: 0; }} }}
    @keyframes steam {{ 0% {{ transform: translateY(0px); opacity: 0.8; }} 100% {{ transform: translateY(-14px); opacity: 0; }} }}
    @keyframes breathe {{ 0%, 100% {{ transform: scaleY(1); }} 50% {{ transform: scaleY(0.92); }} }}
    .cursor {{ animation: blink 0.9s infinite; }}
    .neon {{ animation: pulse 2.6s ease-in-out infinite; }}
    .star1 {{ animation: twinkle 2.1s infinite; }}
    .star2 {{ animation: twinkle 3.1s infinite 0.7s; }}
    .cloud {{ animation: drift 7s ease-in-out infinite; }}
    .rain {{ animation: fall 1.1s linear infinite; }}
    .steam1 {{ animation: steam 2.2s ease-out infinite; }}
    .steam2 {{ animation: steam 2.2s ease-out infinite 1.1s; }}
    .cat {{ transform-origin: 700px 270px; animation: breathe 3.4s ease-in-out infinite; }}
  </style>

  <rect width="880" height="315" rx="14" fill="#0b0f17" stroke="#1f2937" stroke-width="1.5"/>
  <g stroke="#00f7ff" stroke-opacity="0.05" stroke-width="1">
    <line x1="0" y1="60" x2="880" y2="60"/><line x1="0" y1="120" x2="880" y2="120"/><line x1="0" y1="180" x2="880" y2="180"/>
    <line x1="176" y1="0" x2="176" y2="254"/><line x1="352" y1="0" x2="352" y2="254"/><line x1="528" y1="0" x2="528" y2="254"/><line x1="704" y1="0" x2="704" y2="254"/>
  </g>

  <rect x="0" y="254" width="880" height="61" fill="#070a10"/>
  <rect x="0" y="252" width="880" height="2" fill="#00f7ff" opacity="0.5"/>

  <!-- Live Weather Pill -->
  <rect x="38" y="14" width="180" height="22" rx="11" fill="#111827" stroke="#30363d"/>
  <text x="128" y="29" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" font-weight="700" fill="#79c0ff">{weather_txt}</text>

  <!-- Online Pill -->
  <rect x="690" y="14" width="168" height="24" rx="12" fill="#111827" stroke="#00f7ff" stroke-opacity="0.5"/>
  <circle class="neon" cx="706" cy="26" r="4" fill="#3fb950"/>
  <text x="718" y="30" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" font-weight="700" fill="#00f7ff">SYSTEM ONLINE</text>

  <!-- Window -->
  <rect x="38" y="44" width="136" height="108" rx="4" fill="#1e293b"/>
  <rect x="46" y="52" width="120" height="92" fill="{sky}"/>
  {stars}
  {celestial}
  <g class="cloud">
    <rect x="56" y="82" width="40" height="10" fill="#94a3b8" opacity="0.45"/>
    <rect x="64" y="76" width="22" height="8" fill="#94a3b8" opacity="0.45"/>
    <rect x="102" y="114" width="38" height="9" fill="#94a3b8" opacity="0.4"/>
  </g>
  {precip}
  <rect x="104" y="52" width="4" height="92" fill="#1e293b"/>
  <rect x="46" y="96" width="120" height="4" fill="#1e293b"/>
  <rect x="32" y="150" width="148" height="7" fill="#334155"/>

  <!-- Neon Sign -->
  <rect x="262" y="26" width="356" height="58" rx="8" fill="#0d1117" stroke="#00f7ff" stroke-width="2" class="neon"/>
  <text x="440" y="55" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="23" font-weight="800" letter-spacing="5" fill="#00f7ff">SPYDEREND</text>
  <text x="440" y="73" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="2" fill="#8b949e">MERA ALIN DAVID · BEAST MODE</text>

  <!-- Bookshelf -->
  <rect x="650" y="148" width="176" height="10" rx="2" fill="#334155"/>
  {books}
  <rect x="740" y="120" width="28" height="28" fill="#5a3d28"/>
  <rect x="740" y="120" width="28" height="8" fill="#3fb950"/>
  <rect x="784" y="122" width="24" height="4" fill="#94a3b8"/>
  <rect x="782" y="124" width="6" height="18" rx="2" fill="#00f7ff"/>
  <rect x="804" y="124" width="6" height="18" rx="2" fill="#00f7ff"/>
  <rect x="793" y="126" width="4" height="22" fill="#475569"/>

  <!-- Cyber Desk -->
  <rect x="220" y="208" width="440" height="12" rx="2" fill="#1e293b"/>
  <rect class="neon" x="224" y="220" width="432" height="3" fill="#00f7ff"/>
  <rect x="234" y="223" width="14" height="50" fill="#0f172a"/>
  <rect x="632" y="223" width="14" height="50" fill="#0f172a"/>

  <!-- Lamp -->
  <polygon points="264,142 296,142 334,208 240,208" fill="#00f7ff" opacity="0.09"/>
  <rect x="268" y="130" width="24" height="14" fill="#334155"/>
  <rect x="274" y="144" width="4" height="64" fill="#475569"/>
  <rect x="262" y="202" width="28" height="6" fill="#334155"/>

  <!-- Monitor with Live Commit -->
  <rect x="330" y="106" width="220" height="88" rx="5" fill="#1e293b" stroke="#00f7ff" stroke-opacity="0.5"/>
  <rect x="337" y="113" width="206" height="74" fill="#06090f"/>
  <text x="346" y="128" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="8.5" fill="#3fb950">$ git log -1 --oneline</text>
  <text x="346" y="142" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="8.5" fill="#00f7ff">{commit_txt}</text>
  <rect x="346" y="152" width="76" height="4" fill="#d2a8ff"/>
  <rect x="428" y="152" width="54" height="4" fill="#f7df1e"/>
  <rect x="346" y="162" width="112" height="4" fill="#3fb950"/>
  <rect x="346" y="172" width="32" height="4" fill="#8b949e"/>
  <rect class="cursor" x="384" y="170" width="6" height="8" fill="#00f7ff"/>
  <rect x="432" y="194" width="16" height="10" fill="#334155"/>
  <rect x="414" y="204" width="52" height="4" fill="#475569"/>

  <!-- Mug + Steam -->
  <rect x="580" y="190" width="16" height="18" rx="2" fill="#e6edf3"/>
  <rect x="596" y="194" width="5" height="9" fill="#e6edf3"/>
  <rect class="steam1" x="583" y="180" width="3" height="6" fill="#00f7ff"/>
  <rect class="steam2" x="590" y="178" width="3" height="7" fill="#e6edf3"/>

  <!-- Chair -->
  <rect x="414" y="222" width="52" height="32" rx="4" fill="#111827" stroke="#1f2937"/>
  <rect x="436" y="254" width="8" height="20" fill="#1e293b"/>
  <rect x="416" y="272" width="48" height="5" rx="2" fill="#1e293b"/>

  <!-- Plant -->
  <rect x="96" y="228" width="32" height="28" fill="#7c4a2d"/>
  <rect x="92" y="224" width="40" height="6" fill="#9a5b38"/>
  <rect x="109" y="204" width="6" height="20" fill="#238636"/>
  <rect x="96" y="196" width="16" height="10" fill="#3fb950"/>
  <rect x="114" y="192" width="18" height="10" fill="#56d364"/>
  <rect x="104" y="184" width="14" height="10" fill="#3fb950"/>

  <!-- Cat -->
  <g class="cat">
    <rect x="676" y="254" width="46" height="18" rx="6" fill="#d29922"/>
    <rect x="670" y="248" width="18" height="16" rx="4" fill="#e3b341"/>
    <rect x="672" y="244" width="4" height="5" fill="#e3b341"/>
    <rect x="682" y="244" width="4" height="5" fill="#e3b341"/>
    <rect x="720" y="262" width="18" height="6" rx="3" fill="#d29922"/>
  </g>
</svg>"""
    open("assets/hero-pixel-cyber.svg", "w", encoding="utf-8").write(svg)


def write_typing():
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 54" width="880" height="54">
  <style>
    @keyframes l1 { 0%, 22% { opacity: 1; transform: translateY(0); } 25%, 100% { opacity: 0; transform: translateY(-6px); } }
    @keyframes l2 { 0%, 24% { opacity: 0; transform: translateY(6px); } 27%, 47% { opacity: 1; transform: translateY(0); } 50%, 100% { opacity: 0; transform: translateY(-6px); } }
    @keyframes l3 { 0%, 49% { opacity: 0; transform: translateY(6px); } 52%, 72% { opacity: 1; transform: translateY(0); } 75%, 100% { opacity: 0; transform: translateY(-6px); } }
    @keyframes l4 { 0%, 74% { opacity: 0; transform: translateY(6px); } 77%, 97% { opacity: 1; transform: translateY(0); } 100% { opacity: 0; transform: translateY(-6px); } }
    .t1 { animation: l1 14s infinite; }
    .t2 { animation: l2 14s infinite; }
    .t3 { animation: l3 14s infinite; }
    .t4 { animation: l4 14s infinite; }
  </style>
  <rect width="880" height="54" rx="10" fill="#0d1117" stroke="#1f2937"/>
  <text class="t1" x="440" y="34" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="19" font-weight="700" fill="#00f7ff">Învățăm Împreună — De la elevi pentru elevi 🧠</text>
  <text class="t2" x="440" y="34" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="19" font-weight="700" fill="#00f7ff">Construim viitorul României 🇷🇴</text>
  <text class="t3" x="440" y="34" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="19" font-weight="700" fill="#3fb950">SYSTEM ONLINE — BEAST MODE ACTIVATED 🔥</text>
  <text class="t4" x="440" y="34" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="19" font-weight="700" fill="#00f7ff">Nu mai e hobby. E drumul meu. 🚀</text>
</svg>"""
    open("assets/typing.svg", "w", encoding="utf-8").write(svg)


def write_system_core(gh):
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 325" width="880" height="325">
  <style>
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    @keyframes glow {{ 0%, 100% {{ stroke-opacity: 0.85; }} 50% {{ stroke-opacity: 0.35; }} }}
    .cursor {{ animation: blink 1s infinite; }}
    .glow {{ animation: glow 2.5s ease-in-out infinite; }}
  </style>
  <rect width="880" height="325" rx="12" fill="#0d1117"/>

  <rect x="14" y="12" width="490" height="214" rx="10" fill="#161b22" stroke="#30363d"/>
  <circle cx="34" cy="32" r="5" fill="#ff5f56"/><circle cx="50" cy="32" r="5" fill="#ffbd2e"/><circle cx="66" cy="32" r="5" fill="#27c93f"/>
  <text x="84" y="36" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" font-weight="700" fill="#00f7ff">SYSTEM_CORE.sh</text>

  <text x="32" y="66" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12.5" fill="#3fb950">&gt; USER:   <tspan fill="#e6edf3" font-weight="700">Mera Alin David</tspan></text>
  <text x="32" y="86" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12.5" fill="#3fb950">&gt; ROLE:   <tspan fill="#e6edf3">Elev clasa a 10-a · Developer în formare</tspan></text>
  <text x="32" y="106" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12.5" fill="#3fb950">&gt; STATUS: <tspan fill="#00f7ff" font-weight="700">FOCUSED // BEAST MODE ACTIVATED 🧠🔥</tspan></text>
  <line x1="32" y1="122" x2="484" y2="122" stroke="#30363d" stroke-dasharray="4 4"/>
  <text x="32" y="146" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="12.5" fill="#8b949e">🚀 Construiesc proiecte care chiar ajută oamenii</text>
  <text x="32" y="168" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="12.5" fill="#8b949e">🎮 Gaming + learning + disciplină = stilul meu</text>
  <text x="32" y="198" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" font-weight="700" fill="#00f7ff">⚡ Nu mai e hobby. E drumul meu.</text>
  <rect class="cursor" x="304" y="186" width="7" height="14" fill="#00f7ff"/>

  <rect class="glow" x="520" y="12" width="346" height="214" rx="10" fill="#161b22" stroke="#00f7ff" stroke-width="1.5"/>
  <rect x="538" y="26" width="142" height="22" rx="11" fill="#00f7ff" fill-opacity="0.14"/>
  <text x="550" y="41" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="700" fill="#00f7ff">🧩 SECRET WEAPON</text>
  <text x="540" y="74" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="15" font-weight="700" fill="#e6edf3">Daily Execution Rule</text>
  <rect x="540" y="90" width="306" height="118" rx="8" fill="#0d1117" stroke="#30363d"/>
  <text x="558" y="118" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" fill="#ff7b72">IF <tspan fill="#e6edf3">(nu_am_chef)</tspan></text>
  <text x="558" y="143" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" fill="#79c0ff">THEN <tspan fill="#e6edf3">(lucrez_oricum);</tspan></text>
  <line x1="558" y1="160" x2="826" y2="160" stroke="#21262d"/>
  <text x="558" y="184" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" font-weight="700" fill="#3fb950">RESULT = "progres real 🚀"</text>

  <!-- Live Stats Bar -->
  <rect x="14" y="238" width="852" height="74" rx="10" fill="#161b22" stroke="#30363d"/>
  <text x="54" y="274" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="24" font-weight="800" fill="#00f7ff">{gh['commits']}</text>
  <text x="54" y="294" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" fill="#8b949e">COMMITS</text>

  <text x="230" y="274" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="24" font-weight="800" fill="#e6edf3">{gh['prs']}</text>
  <text x="230" y="294" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" fill="#8b949e">PULL REQS</text>

  <text x="406" y="274" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="24" font-weight="800" fill="#f7df1e">{gh['stars']}</text>
  <text x="406" y="294" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" fill="#8b949e">STARS</text>

  <text x="572" y="274" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="24" font-weight="800" fill="#3fb950">{gh['best_streak']}d</text>
  <text x="572" y="294" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" fill="#8b949e">BEST STREAK</text>

  <text x="738" y="274" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="24" font-weight="800" fill="#d2a8ff">{gh['repos_count']}</text>
  <text x="738" y="294" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" fill="#8b949e">REPOS</text>
</svg>"""
    open("assets/system-core.svg", "w", encoding="utf-8").write(svg)


def write_projects(gh):
    featured = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 164" width="880" height="164">
  <style>
    @keyframes pulseBorder { 0%, 100% { stroke-opacity: 0.9; } 50% { stroke-opacity: 0.3; } }
    .card { animation: pulseBorder 3s ease-in-out infinite; }
  </style>
  <rect width="880" height="164" rx="12" fill="#0d1117"/>
  <rect class="card" x="14" y="8" width="852" height="148" rx="10" fill="#161b22" stroke="#00f7ff" stroke-width="1.5"/>
  <rect x="34" y="30" width="84" height="84" rx="10" fill="#0d1117" stroke="#30363d"/>
  <rect x="54" y="50" width="44" height="32" rx="4" fill="#00f7ff" fill-opacity="0.2" stroke="#00f7ff"/>
  <text x="76" y="72" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="18" font-weight="800" fill="#00f7ff">&lt;/&gt;</text>
  <text x="76" y="101" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9" font-weight="700" fill="#3fb950">LIVE APP</text>
  <text x="140" y="45" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="20" font-weight="800" fill="#e6edf3">🧠 Învățăm Împreună</text>
  <rect x="380" y="28" width="186" height="22" rx="11" fill="#00f7ff" fill-opacity="0.14"/>
  <text x="473" y="43" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" font-weight="700" fill="#00f7ff">invatam-impreuna.vercel.app</text>
  <text x="140" y="72" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="13.5" fill="#8b949e">Platformă educațională de la elevi pentru elevi — monitorizare reală a progresului.</text>
  <rect x="140" y="94" width="160" height="28" rx="6" fill="#0d1117" stroke="#30363d"/><text x="220" y="112" text-anchor="middle" font-family="system-ui, sans-serif" font-size="11.5" fill="#e6edf3">🔐 Conturi + Auth</text>
  <rect x="312" y="94" width="166" height="28" rx="6" fill="#0d1117" stroke="#30363d"/><text x="395" y="112" text-anchor="middle" font-family="system-ui, sans-serif" font-size="11.5" fill="#e6edf3">📊 Progress Tracker</text>
  <rect x="490" y="94" width="170" height="28" rx="6" fill="#0d1117" stroke="#30363d"/><text x="575" y="112" text-anchor="middle" font-family="system-ui, sans-serif" font-size="11.5" fill="#e6edf3">🏆 Sistem XP + Level</text>
  <rect x="672" y="94" width="168" height="28" rx="6" fill="#0d1117" stroke="#30363d"/><text x="756" y="112" text-anchor="middle" font-family="system-ui, sans-serif" font-size="11.5" fill="#00f7ff">✨ UI Modern &amp; Curat</text>
</svg>"""
    open("assets/project-featured.svg", "w", encoding="utf-8").write(featured)

    for idx, p in enumerate(gh["projects"][:4], start=1):
        col = escape(p["color"])
        card = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 410 110" width="410" height="110">
  <rect x="1" y="1" width="408" height="108" rx="8" fill="#161b22" stroke="#30363d"/>
  <rect x="16" y="20" width="52" height="52" rx="6" fill="#0d1117" stroke="#30363d"/>
  <rect x="30" y="34" width="24" height="16" fill="{col}"/>
  <rect x="34" y="38" width="4" height="4" fill="#0d1117"/><rect x="46" y="38" width="4" height="4" fill="#0d1117"/>
  <rect x="34" y="50" width="6" height="4" fill="{col}"/><rect x="44" y="50" width="6" height="4" fill="{col}"/>
  <text x="84" y="38" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="15" font-weight="700" fill="#e6edf3">{escape(p['name'])}</text>
  <text x="84" y="58" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="12" fill="#8b949e">{escape(p['desc'])}</text>
  <text x="84" y="88" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" fill="#3fb950">★ {p['stars']}</text>
  <text x="390" y="88" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" fill="#8b949e">{escape(p['lang'])}</text>
</svg>"""
        open(f"assets/proj-{idx}.svg", "w", encoding="utf-8").write(card)


def write_skills(gh):
    # Top languages stacked bar
    bar_x = 40
    total_w = 800
    lang_rects = ""
    lang_legend = ""
    lx = 40
    for lname, lcol, pct in gh["top_langs"]:
        w = max(8, round(total_w * pct / 100))
        lang_rects += f'<rect x="{bar_x}" y="222" width="{w}" height="10" fill="{escape(lcol)}"/>'
        bar_x += w
        lang_legend += f'<circle cx="{lx}" cy="252" r="5" fill="{escape(lcol)}"/><text x="{lx + 11}" y="256" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11.5" fill="#e6edf3">{escape(lname)} {pct}%</text>'
        lx += 185

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 280" width="880" height="280">
  <defs>
    <linearGradient id="g1" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#f7df1e"/><stop offset="100%" stop-color="#00f7ff"/></linearGradient>
    <linearGradient id="g2" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#2ea043"/><stop offset="100%" stop-color="#00f7ff"/></linearGradient>
    <linearGradient id="g3" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#8957e5"/><stop offset="100%" stop-color="#00f7ff"/></linearGradient>
    <linearGradient id="g4" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#1f6feb"/><stop offset="100%" stop-color="#00f7ff"/></linearGradient>
  </defs>
  <rect width="880" height="280" rx="12" fill="#0d1117"/>
  <rect x="14" y="10" width="852" height="260" rx="10" fill="#161b22" stroke="#30363d"/>

  <text x="40" y="48" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13.5" font-weight="700" fill="#e6edf3">JavaScript</text>
  <rect x="175" y="35" width="560" height="16" rx="8" fill="#0d1117" stroke="#30363d"/>
  <rect x="175" y="35" width="0" height="16" rx="8" fill="url(#g1)"><animate attributeName="width" from="0" to="392" dur="1.2s" fill="freeze"/></rect>
  <text x="760" y="48" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13.5" font-weight="700" fill="#f7df1e">70%</text>

  <text x="40" y="88" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13.5" font-weight="700" fill="#e6edf3">Discipline</text>
  <rect x="175" y="75" width="560" height="16" rx="8" fill="#0d1117" stroke="#30363d"/>
  <rect x="175" y="75" width="0" height="16" rx="8" fill="url(#g2)"><animate attributeName="width" from="0" to="448" dur="1.4s" fill="freeze"/></rect>
  <text x="760" y="88" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13.5" font-weight="700" fill="#3fb950">80%</text>

  <text x="40" y="128" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13.5" font-weight="700" fill="#e6edf3">Consistency</text>
  <rect x="175" y="115" width="560" height="16" rx="8" fill="#0d1117" stroke="#30363d"/>
  <rect x="175" y="115" width="0" height="16" rx="8" fill="url(#g3)"><animate attributeName="width" from="0" to="336" dur="1.1s" fill="freeze"/></rect>
  <text x="760" y="128" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13.5" font-weight="700" fill="#d2a8ff">60%</text>

  <text x="40" y="168" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13.5" font-weight="700" fill="#e6edf3">Focus</text>
  <rect x="175" y="155" width="560" height="16" rx="8" fill="#0d1117" stroke="#30363d"/>
  <rect x="175" y="155" width="0" height="16" rx="8" fill="url(#g4)"><animate attributeName="width" from="0" to="392" dur="1.3s" fill="freeze"/></rect>
  <text x="760" y="168" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13.5" font-weight="700" fill="#00f7ff">70%</text>

  <text x="40" y="210" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11.5" font-weight="700" fill="#00f7ff">LIVE GITHUB TOP LANGUAGES</text>
  <rect x="40" y="222" width="800" height="10" rx="5" fill="#0d1117"/>
  {lang_rects}
  {lang_legend}
</svg>"""
    open("assets/skills-evolution.svg", "w", encoding="utf-8").write(svg)


def write_activity_and_mission(gh):
    cells = ""
    weeks = gh["weeks"]
    for col in range(26):
        days = weeks[col]["contributionDays"] if col < len(weeks) else []
        for row in range(7):
            cnt = days[row]["contributionCount"] if row < len(days) else 0
            if cnt == 0:
                fill = "#21262d"
            elif cnt <= 2:
                fill = "#0e4429"
            elif cnt <= 5:
                fill = "#006d32"
            elif cnt <= 9:
                fill = "#26a641"
            else:
                fill = "#00f7ff"
            x = 38 + col * 16
            y = 46 + row * 16
            cells += f'<rect x="{x}" y="{y}" width="12" height="12" rx="2" fill="{fill}"/>'

    updated = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    activity = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 185" width="880" height="185">
  <rect width="880" height="185" rx="12" fill="#0d1117"/>
  <rect x="14" y="10" width="852" height="165" rx="10" fill="#161b22" stroke="#30363d"/>
  <text x="38" y="34" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11" font-weight="700" fill="#3fb950">LAST 26 WEEKS CONTRIBUTIONS</text>
  {cells}
  <text x="510" y="58" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" fill="#8b949e">CURRENT STREAK</text>
  <text x="510" y="78" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="18" font-weight="700" fill="#00f7ff">{gh['current_streak']} days</text>
  <text x="510" y="104" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" fill="#8b949e">BEST STREAK</text>
  <text x="510" y="124" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="18" font-weight="700" fill="#3fb950">{gh['best_streak']} days</text>
  <text x="700" y="58" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" fill="#8b949e">THIS YEAR</text>
  <text x="700" y="78" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="18" font-weight="700" fill="#e6edf3">{gh['this_year']}</text>
  <text x="700" y="104" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="10.5" fill="#8b949e">AUTO-UPDATED</text>
  <text x="700" y="122" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11" fill="#8b949e">{updated}</text>
</svg>"""
    open("assets/activity.svg", "w", encoding="utf-8").write(activity)

    mission = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 250" width="880" height="250">
  <style>
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }
    .dot { animation: pulse 2s ease-in-out infinite; }
  </style>
  <rect width="880" height="250" rx="12" fill="#0d1117"/>
  <rect x="14" y="12" width="490" height="156" rx="10" fill="#161b22" stroke="#30363d"/>
  <text x="34" y="38" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13.5" font-weight="700" fill="#00f7ff">🎯 MISSION 2026</text>
  <circle class="dot" cx="42" cy="64" r="4" fill="#3fb950"/><text x="58" y="68" font-family="system-ui, sans-serif" font-size="13" fill="#e6edf3">Launch powerful project 🚀</text>
  <circle class="dot" cx="42" cy="90" r="4" fill="#00f7ff"/><text x="58" y="94" font-family="system-ui, sans-serif" font-size="13" fill="#e6edf3">Become advanced in JavaScript 💻</text>
  <circle class="dot" cx="42" cy="116" r="4" fill="#ff5f56"/><text x="58" y="120" font-family="system-ui, sans-serif" font-size="13" fill="#e6edf3">Evolve YouTube SpyderendD 🎥</text>
  <circle class="dot" cx="42" cy="142" r="4" fill="#d2a8ff"/><text x="58" y="146" font-family="system-ui, sans-serif" font-size="13" fill="#e6edf3">Build discipline daily 🧠</text>

  <rect x="520" y="12" width="346" height="156" rx="10" fill="#161b22" stroke="#30363d"/>
  <text x="540" y="38" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13.5" font-weight="700" fill="#3fb950">🎮 SIDE WORLD</text>
  <rect x="540" y="54" width="18" height="18" fill="#5a3d28"/><rect x="540" y="54" width="18" height="6" fill="#3fb950"/>
  <text x="568" y="68" font-family="system-ui, sans-serif" font-size="13" fill="#e6edf3">Minecraft builder</text>
  <text x="540" y="98" font-family="system-ui, sans-serif" font-size="13" fill="#e6edf3">🎧  Coding + music sessions</text>
  <rect x="540" y="116" width="162" height="30" rx="6" fill="#0d1117" stroke="#00f7ff" stroke-opacity="0.6"/>
  <text x="621" y="135" text-anchor="middle" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="12.5" font-weight="700" fill="#00f7ff">🔥 BUILD &gt; SCROLL</text>

  <rect x="14" y="182" width="852" height="54" rx="10" fill="#161b22" stroke="#00f7ff" stroke-opacity="0.45"/>
  <text x="440" y="214" text-anchor="middle" font-family="system-ui, sans-serif" font-size="13.5" font-style="italic" font-weight="600" fill="#e6edf3">„Nu trebuie să fii expert ca să începi, dar trebuie să începi ca să devii expert.”</text>
</svg>"""
    open("assets/mission-2026.svg", "w", encoding="utf-8").write(mission)


if __name__ == "__main__":
    weather = get_weather()
    gh = get_github_data()
    write_hero(weather, gh)
    write_typing()
    write_system_core(gh)
    write_projects(gh)
    write_skills(gh)
    write_activity_and_mission(gh)
