#!/usr/bin/env python3
"""
profile/render.py - builds an animated GitHub profile README as a stack of SVG cards.

  python profile/render.py            # animated cards  -> profile/cards/*.svg
  STATIC=1 python profile/render.py   # final-frame cards -> profile/cards/static/*.svg

Data: GitHub GraphQL API (needs GITHUB_TOKEN). Without a token it falls back to
deterministic sample data so you can preview locally.
Edit the ME block below to change your details. Everything else is generated.
"""
import os, io, re, json, math, base64, random, html, datetime as dt
import urllib.request, urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_ROOT = HERE / "cards"
USER = os.environ.get("GH_USER") or "rekandlal"
TOKEN = os.environ.get("GITHUB_TOKEN")

# --------------------------------------------------------------------------- #
# YOUR DETAILS (from your resume + README) - edit freely
# --------------------------------------------------------------------------- #
ME = {
    "name": "Abhishekh Vishwakarma",
    "user": USER,
    "roles": ["Java Backend Developer", "Spring Boot Engineer",
              "Microservices Builder", "GenAI + RAG Explorer"],
    "location": "Mumbai, Maharashtra, India",
    "college": "Thakur College of Engineering and Technology",
    "years": "B.E. IT, 2023 - 2027, CGPA 9.66",
    "learning": "Now building a GenAI Codebase Intelligence Platform",
    "status": "Open to fresher roles",
    "email": "rekandlal11@gmail.com",
    "linkedin": "https://www.linkedin.com/in/abhishekh-vishwakarma-13aa1b297/",
    "x": "https://x.com/rekandlal11",
    "leetcode": "https://leetcode.com/u/looper01/",
    # TODO: replace these with your real profile links
    "geeksforgeeks": "https://www.geeksforgeeks.org/user/YOUR_GFG_USERNAME/",
    "codeforces": "https://codeforces.com/profile/looper01",
    "codechef": "https://www.codechef.com/users/looper01",
    "orbit": ["java", "springboot", "mysql", "postgresql", "docker", "git", "python", "nextdotjs"],
    # problems solved per platform (None shows a dash). Resume says 780+ in total.
    "cp_total": "780+",
    "cp": [
        {"name": "LeetCode", "slug": "leetcode", "count": None, "handle": "looper01"},
        {"name": "Codeforces", "slug": "codeforces", "count": None, "handle": "looper01"},
        {"name": "GeeksforGeeks", "slug": "geeksforgeeks", "count": None, "handle": None},
        {"name": "CodeChef", "slug": "codechef", "count": None, "handle": "looper01"},
    ],
    # TODO: check the repo slugs and descriptions
    "projects": [
        {"repo": "GenAI Codebase Intelligence Platform", "slug": "genai-codebase-intelligence-platform",
         "desc": "Ask questions about any GitHub repo in plain English. RAG pipeline with pgvector search behind Spring Boot APIs.",
         "lang": "Java", "tech": ["Spring Boot", "pgvector", "Next.js"]},
        {"repo": "Offline UPI Mesh Network", "slug": "offline-upi-mesh-network",
         "desc": "Offline-to-online payment sync with idempotent settlement APIs that survive network drops.",
         "lang": "Java", "tech": ["Spring Boot", "JUnit"]},
        {"repo": "MedSahi", "slug": "MedSahi",
         "desc": "Healthcare platform with a Spring Boot backend, secure JWT auth and role-based access.",
         "lang": "Java", "tech": ["Spring Security", "MySQL"]},
        {"repo": "Academix", "slug": "Academix",
         "desc": "Academic management project built on the Java and Spring Boot stack.",
         "lang": "Java", "tech": ["Spring Boot", "MySQL"]},
    ],
    "stack": [
        ("LANGUAGES + WEB", "#FF8A3D", ["java", "python", "cplusplus", "javascript", "html5", "css3",
                                        "nextdotjs", "react", "tailwindcss"]),
        ("BACKEND + DATA", "#8FD694", ["springboot", "spring", "springsecurity", "jsonwebtokens", "hibernate",
                                       "mysql", "postgresql", "mongodb", "flyway", "apachemaven", "junit5", "postman"]),
        ("TOOLS + AI", "#FF9EB1", ["git", "github", "githubactions", "docker", "intellijidea", "visualstudiocode",
                                   "googlegemini", "claude", "rag", "llm", "vectordatabase"]),
    ],
}

STACK_LABELS = {
    "java": "Java",
    "python": "Python",
    "cplusplus": "C++",
    "javascript": "JavaScript",
    "html5": "HTML5",
    "css3": "CSS3",
    "nextdotjs": "Next.js",
    "react": "React",
    "tailwindcss": "Tailwind CSS",
    "springboot": "Spring Boot",
    "spring": "Spring",
    "springsecurity": "Spring Security",
    "jsonwebtokens": "JWT",
    "hibernate": "Hibernate",
    "mysql": "MySQL",
    "postgresql": "PostgreSQL",
    "mongodb": "MongoDB",
    "flyway": "Flyway",
    "apachemaven": "Maven",
    "junit5": "JUnit 5",
    "postman": "Postman",
    "git": "Git",
    "github": "GitHub",
    "githubactions": "GitHub Actions",
    "docker": "Docker",
    "intellijidea": "IntelliJ IDEA",
    "visualstudiocode": "VS Code",
    "googlegemini": "Gemini",
    "claude": "Claude",
    "rag": "RAG",
    "llm": "LLM",
    "vectordatabase": "Vector Database",
}

# palette
BG, BORDER, TEXT, MUTED = "#0F1012", "#262928", "#F3EEE6", "#A29C94"
TANG, BUTTER, SAGE, BLUSH = "#FF8A3D", "#FFD45C", "#8FD694", "#FF9EB1"
HEAT = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]
CONTRIBUTION_HEAT = ["#161B22", "#0E4429", "#006D32", "#26A641", "#39D353"]
INK = "#17130B"

STATIC = os.environ.get("STATIC") == "1"
ICONS = json.loads((HERE / "icons.json").read_text())
SAMPLE = False


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def esc(s): return html.escape(str(s), quote=True)
def r(v): return f"{round(v, 2):g}"


def hex2rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def rgb2hex(c): return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(x)))) for x in c)
def mix(a, b, t): A, B = hex2rgb(a), hex2rgb(b); return rgb2hex([A[i] + (B[i] - A[i]) * t for i in range(3)])
def shade(h, f): return rgb2hex([x * f for x in hex2rgb(h)])


def kf(pts, L):
    """[(t, value)] -> (values, keyTimes) strings spanning the full loop 0..L."""
    pts = sorted(((min(max(t, 0), L), v) for t, v in pts), key=lambda p: p[0])
    if pts[0][0] > 0: pts.insert(0, (0, pts[0][1]))
    if pts[-1][0] < L: pts.append((L, pts[-1][1]))
    f = lambda v: v if isinstance(v, str) else r(v)
    return ";".join(f(v) for _, v in pts), ";".join(f"{t / L:.4g}" for t, _ in pts)


def A(attr, pts, L, extra=""):
    if STATIC: return ""
    v, k = kf(pts, L)
    return f'<animate attributeName="{attr}" values="{v}" keyTimes="{k}" dur="{L:g}s" repeatCount="indefinite" {extra}/>'


def AT(kind, pts, L, attr="transform"):
    if STATIC: return ""
    v, k = kf(pts, L)
    return (f'<animateTransform attributeName="{attr}" type="{kind}" values="{v}" keyTimes="{k}" '
            f'dur="{L:g}s" repeatCount="indefinite"/>')


def SPIN(cx, cy, dur, rev=False):
    if STATIC: return ""
    a, b = (360, 0) if rev else (0, 360)
    return (f'<animateTransform attributeName="transform" type="rotate" from="{a} {r(cx)} {r(cy)}" '
            f'to="{b} {r(cx)} {r(cy)}" dur="{dur}s" repeatCount="indefinite"/>')


def ease(t0, t1, v0, v1, n=4):
    """eased (ease-out) points for a scalar tween"""
    return [(t0 + (t1 - t0) * i / n, v0 + (v1 - v0) * (1 - (1 - i / n) ** 3)) for i in range(n + 1)]


def appear(t0, t1, hold_end, fade_end, L):
    """opacity points: hidden, fades in t0..t1, holds, fades out by fade_end"""
    return [(0, 0), (t0, 0), (t1, 1), (hold_end, 1), (fade_end, 0), (L, 0)]


# fonts -------------------------------------------------------------------- #
FONTS = {  # key: (npm package, file, css weight, family name)
    "b5": ("bricolage-grotesque", "bricolage-grotesque-latin-500-normal.woff", "F500"),
    "b7": ("bricolage-grotesque", "bricolage-grotesque-latin-700-normal.woff", "F700"),
    "b8": ("bricolage-grotesque", "bricolage-grotesque-latin-800-normal.woff", "F800"),
    "m": ("fragment-mono", "fragment-mono-latin-400-normal.woff", "FM"),
}
FONT_BASES = [HERE / "fonts", HERE / ".fonts" / "node_modules" / "@fontsource", HERE / "node_modules" / "@fontsource"]
_fcache = {}


def font(k):
    if k in _fcache: return _fcache[k]
    pkg, fn, _ = FONTS[k]
    obj = None
    for base in FONT_BASES:
        p = base / pkg / "files" / fn
        if p.exists():
            try:
                from fontTools.ttLib import TTFont
                f = TTFont(str(p))
                obj = (p, f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm)
            except Exception as e:
                print("font load failed", p, e)
            break
    _fcache[k] = obj
    return obj


def tw(s, size, k):
    """exact text width from the font's hmtx table (fallback: rough estimate)"""
    o = font(k)
    if not o: return len(s) * size * (0.6 if k == "m" else 0.54)
    _, cm, hm, upem = o
    w = 0
    for ch in s:
        g = cm.get(ord(ch))
        w += hm[g][0] if g else upem * 0.5
    return w / upem * size


def subset_b64(path, chars):
    from fontTools import subset
    opts = subset.Options()
    opts.flavor = "woff"; opts.layout_features = ["kern"]; opts.name_IDs = []; opts.notdef_outline = False
    f = subset.load_font(str(path), opts)
    s = subset.Subsetter(opts); s.populate(text="".join(sorted(chars))); s.subset(f)
    buf = io.BytesIO(); subset.save_font(f, buf, opts)
    return base64.b64encode(buf.getvalue()).decode()


def wrap(text, maxw, size, k):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if tw(t, size, k) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


# the card ------------------------------------------------------------------ #
class Card:
    def __init__(self, w, h=0, title="", frame=True, label=None):
        self.w, self.h, self.title, self.frame = w, h, title, frame
        self.body, self.defs = [], []
        self.chars = {k: set() for k in FONTS}
        self.n = 0
        self.label = label

    def uid(self, p="g"): self.n += 1; return f"{p}{self.n}"
    def add(self, *xs): self.body.extend(xs)
    def d(self, *xs): self.defs.extend(xs)

    def T(self, x, y, t, size=16, k="b7", fill=TEXT, anchor="start", extra=""):
        self.chars[k].update(t)
        fam = FONTS[k][2]
        stack = "ui-monospace,Menlo,Consolas,monospace" if k == "m" else "'Segoe UI',Helvetica,Arial,sans-serif"
        return (f'<text x="{r(x)}" y="{r(y)}" font-family="{fam},{stack}" font-size="{r(size)}" '
                f'fill="{fill}" text-anchor="{anchor}" {extra}>{esc(t)}</text>')

    def t(self, *a, **kw): s = self.T(*a, **kw); self.add(s); return s

    def header(self, text, right=None):
        """three colour dashes + small mono label, like the reference design"""
        self.add(f'<rect x="32" y="30" width="22" height="4" rx="2" fill="{TANG}"/>'
                 f'<rect x="58" y="30" width="22" height="4" rx="2" fill="{BUTTER}"/>'
                 f'<rect x="84" y="30" width="22" height="4" rx="2" fill="{SAGE}"/>')
        self.t(32, 62, text, 13, "m", TANG)
        if right: self.t(self.w - 32, 40, right, 12, "m", MUTED, "end")

    def svg(self):
        css = []
        for k, chars in self.chars.items():
            o = font(k)
            if o and chars:
                css.append(f"@font-face{{font-family:{FONTS[k][2]};src:url(data:font/woff;base64,"
                           f"{subset_b64(o[0], chars)}) format('woff');}}")
        frame = (f'<rect x="1" y="1" width="{self.w - 2}" height="{self.h - 2}" rx="18" fill="{BG}" '
                 f'stroke="{BORDER}" stroke-width="2"/>') if self.frame else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" '
                f'aria-label="{esc(self.label or self.title)}">'
                f'<title>{esc(self.label or self.title)}</title>'
                f'<defs>{"".join(self.defs)}</defs><style>{"".join(css)}</style>'
                f'{frame}{"".join(self.body)}</svg>')


def logo(slug, size, color=None, cx=0, cy=0):
    """brand logo from icons.json, centred on (cx, cy)"""
    i = ICONS.get(slug)
    if not i: return ""
    col = color or "#" + i["hex"]
    if "path" not in i:  # monogram fallback for brands simple-icons dropped
        return (f'<text x="{r(cx)}" y="{r(cy + size * 0.18)}" text-anchor="middle" font-family="Arial,sans-serif" '
                f'font-weight="800" font-size="{r(size * 0.62)}" fill="{col}">{esc(i["mono"])}</text>')
    s = size / 24
    return (f'<path transform="translate({r(cx - size / 2)} {r(cy - size / 2)}) scale({s:.4f})" '
            f'd="{i["path"]}" fill="{col}"/>')


def brand_hex(slug):
    h = ICONS.get(slug, {}).get("hex", "FFFFFF")
    c = hex2rgb(h)
    if sum(c) > 690: return shade("#" + h, 0.6)  # near-white logos vanish on cream
    return "#" + h


# --------------------------------------------------------------------------- #
# data
# --------------------------------------------------------------------------- #
def http(url, data=None, headers=None, timeout=25):
    req = urllib.request.Request(url, data=data, headers=headers or {"User-Agent": "profile-render"})
    with urllib.request.urlopen(req, timeout=timeout) as f: return f.read()


def gql(query, variables=None):
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    raw = http("https://api.github.com/graphql", body,
               {"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "profile-render"})
    j = json.loads(raw)
    if "errors" in j: raise RuntimeError(j["errors"])
    return j["data"]


QUERY = """
query($login:String!){ user(login:$login){
  createdAt followers{totalCount}
  contributionsCollection{ totalCommitContributions totalPullRequestContributions totalIssueContributions
    restrictedContributionsCount contributionYears
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } } }
  repositoriesContributedTo(first:1){totalCount}
  repositories(ownerAffiliations:[OWNER], privacy:PUBLIC, isFork:false, first:100){ totalCount
    nodes{ stargazerCount languages(first:6, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name color } } } } }
}}"""


QUERY_YEAR = """
query($login:String!, $from:DateTime!, $to:DateTime!){ user(login:$login){
  contributionsCollection(from:$from, to:$to){ totalCommitContributions totalPullRequestContributions
    totalIssueContributions restrictedContributionsCount
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } } }
}}"""


QUERY_RECENT = """
query($login:String!){ user(login:$login){
  repositories(first:5, privacy:PUBLIC, ownerAffiliations:[OWNER], orderBy:{field:PUSHED_AT, direction:DESC}){ nodes{
    name pushedAt primaryLanguage{ name color }
    defaultBranchRef{ target{ ... on Commit{ messageHeadline committedDate } } } } }
}}"""


def recent_pushes():
    out = []
    for n in gql(QUERY_RECENT, {"login": USER})["user"]["repositories"]["nodes"]:
        t = ((n.get("defaultBranchRef") or {}).get("target")) or {}
        lang = n.get("primaryLanguage") or {}
        out.append((n["name"], t.get("messageHeadline") or "no commits yet", t.get("committedDate") or n["pushedAt"],
                    lang.get("name") or "", lang.get("color") or "#8b949e"))
    return out


def whole_history(years):
    """every contribution year (GitHub limits one query to 12 months) -> {date: count} + lifetime totals"""
    days, tot = {}, {"commits": 0, "prs": 0, "issues": 0}
    now = dt.datetime.utcnow()
    for y in sorted(years):
        end = min(dt.datetime(y, 12, 31, 23, 59, 59), now)
        c = gql(QUERY_YEAR, {"login": USER, "from": f"{y}-01-01T00:00:00Z",
                             "to": end.strftime("%Y-%m-%dT%H:%M:%SZ")})["user"]["contributionsCollection"]
        tot["commits"] += c["totalCommitContributions"] + c["restrictedContributionsCount"]
        tot["prs"] += c["totalPullRequestContributions"]; tot["issues"] += c["totalIssueContributions"]
        for w in c["contributionCalendar"]["weeks"]:
            for x in w["contributionDays"]:
                days[dt.date.fromisoformat(x["date"])] = x["contributionCount"]
    return sorted(days.items()), tot


def check_token_owner():
    """the built-in Actions token only sees PUBLIC data; warn loudly if so"""
    try:
        me = gql("{ viewer { login } }")["viewer"]["login"]
    except Exception:
        me = None
    if (me or "").lower() != USER.lower():
        print("WARNING: token is not your own personal token -> PRIVATE contributions are NOT counted. "
              "Add a PAT (read:user + repo) as repo secret PROFILE_TOKEN.")


def streaks(days):
    """days: list of (date, count). Returns total, current, longest with date ranges."""
    total = sum(c for _, c in days)
    best = (0, None, None); run = 0; start = None
    for i, (d, c) in enumerate(days):
        if c > 0:
            if run == 0: start = d
            run += 1
            if run > best[0]: best = (run, start, d)
        else: run = 0
    cur, i = 0, len(days) - 1
    if i >= 0 and days[i][1] == 0: i -= 1  # today may not have commits yet
    end = days[i][0] if i >= 0 else None
    while i >= 0 and days[i][1] > 0: cur += 1; i -= 1
    cs = days[i + 1][0] if cur else None
    return {"total": total, "range": (days[0][0], days[-1][0]),
            "cur": (cur, cs, end if cur else None), "best": best}


def sample_data():
    rnd = random.Random(7)
    today = dt.date.today()
    start = today - dt.timedelta(days=today.weekday() + 1 + 52 * 7)  # a Sunday, 53 weeks back
    weeks, d = [], start
    for w in range(53):
        wk = []
        for _ in range(7):
            if d <= today:
                base = rnd.random()
                c = 0 if base < 0.32 else int(rnd.expovariate(1 / 4)) + (1 if base > 0.5 else 0)
                if w > 44 and base > 0.2: c += rnd.randint(1, 6)
                wk.append((d, c))
            d += dt.timedelta(days=1)
        weeks.append(wk)
    return {"weeks": weeks, "commits": 412, "prs": 38, "issues": 11, "stars": 17, "repos": 24,
            "followers": 9, "contrib_to": 6, "years": 2,
            "langs": [("Java", 52.0, "#b07219"), ("JavaScript", 18.0, "#f1e05a"), ("HTML", 11.0, "#e34c26"),
                      ("Python", 8.0, "#3572A5"), ("CSS", 6.0, "#563d7c"), ("Other", 5.0, "#8b949e")],
            "recent": [("MedSahi", "add JWT role checks", (dt.datetime.utcnow() - dt.timedelta(hours=3)).isoformat() + "Z", "Java", "#b07219"),
                       ("Academix", "fix login redirect", (dt.datetime.utcnow() - dt.timedelta(days=2)).isoformat() + "Z", "Java", "#b07219")],
            "achievements": [("Pull Shark", 2), ("Quickdraw", 1), ("YOLO", 1), ("Starstruck", 1)]}


def scrape_achievements():
    try:
        h = http(f"https://github.com/{USER}?tab=achievements", headers={"User-Agent": "Mozilla/5.0"}).decode("utf8", "ignore")
    except Exception as e:
        print("achievements scrape failed:", e); return None
    out, seen = [], set()
    for m in re.finditer(r'alt="Achievement: ([^"]+)"', h):
        name = m.group(1).strip()
        if name in seen: continue
        seen.add(name)
        t = re.search(r">\s*x(\d+)\s*<", h[m.end(): m.end() + 900])
        out.append((name, int(t.group(1)) if t else 1))
    return out


def fetch():
    global SAMPLE
    if not TOKEN:
        print("GITHUB_TOKEN not set -> using sample data"); SAMPLE = True; return sample_data()
    try:
        check_token_owner()
        u = gql(QUERY, {"login": USER})["user"]
        cc = u["contributionsCollection"]
        try:
            all_days, life = whole_history(cc["contributionYears"])
        except Exception as e:
            print("full-history fetch failed, using last 12 months only:", e); all_days, life = None, None
        weeks = [[(dt.date.fromisoformat(x["date"]), x["contributionCount"]) for x in w["contributionDays"]]
                 for w in cc["contributionCalendar"]["weeks"]]
        bytes_by, color = {}, {}
        stars = 0
        for n in u["repositories"]["nodes"]:
            stars += n["stargazerCount"]
            for e in n["languages"]["edges"]:
                nm = e["node"]["name"]; bytes_by[nm] = bytes_by.get(nm, 0) + e["size"]; color[nm] = e["node"]["color"] or "#8b949e"
        tot = sum(bytes_by.values()) or 1
        top = sorted(bytes_by.items(), key=lambda x: -x[1])
        langs = [(n, b * 100 / tot, color[n]) for n, b in top[:5]]
        rest = sum(b for _, b in top[5:])
        if rest: langs.append(("Other", rest * 100 / tot, "#8b949e"))
        yrs = max(1, dt.date.today().year - int(u["createdAt"][:4]))
        data = {"weeks": weeks, "all_days": all_days, "life": life,
                "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"], "prs": cc["totalPullRequestContributions"],
                "issues": cc["totalIssueContributions"], "stars": stars, "repos": u["repositories"]["totalCount"],
                "followers": u["followers"]["totalCount"], "contrib_to": u["repositoriesContributedTo"]["totalCount"],
                "years": yrs, "langs": langs or sample_data()["langs"]}
        try: data["recent"] = recent_pushes()
        except Exception as e: print("recent pushes failed:", e); data["recent"] = []
        ach = scrape_achievements()
        data["achievements"] = ach if ach else []
        return data
    except Exception as e:
        print("GraphQL failed -> sample data:", e); SAMPLE = True; return sample_data()


def avatar():
    """returns (jpeg_b64, GxG colour grid). Falls back to a generated gradient."""
    from PIL import Image
    try:
        im = Image.open(io.BytesIO(http(f"https://avatars.githubusercontent.com/{USER}?s=160"))).convert("RGB")
    except Exception as e:
        print("avatar download failed -> placeholder:", e)
        im = Image.new("RGB", (96, 96))
        for y in range(96):
            for x in range(96): im.putpixel((x, y), (255 - x, 138 + y // 3, 61 + x // 2))
    big = im.resize((96, 96))
    buf = io.BytesIO(); big.save(buf, "JPEG", quality=82)
    return base64.b64encode(buf.getvalue()).decode(), im.resize((24, 24), Image.LANCZOS)


# --------------------------------------------------------------------------- #
# (1) HEADER
# --------------------------------------------------------------------------- #
def heat_level(v, mx):
    if v <= 0 or mx <= 0: return 0
    return min(5, 1 + int(v / mx * 4.999))


def card_header(d):
    c = Card(1280, 440, label=f"{ME['name']} - {ME['roles'][0]}")
    b64, grid = AV
    cx, cy, R, L = 230, 220, 108, 14
    c.d(f'<clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath>',
        f'<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{TANG}"/>'
        f'<stop offset=".5" stop-color="{BUTTER}"/><stop offset="1" stop-color="{SAGE}"/></linearGradient>',
        '<linearGradient id="scan" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    c.header("GITHUB PROFILE")

    # weekly contribution halo: 52 radial bars
    wk = [sum(x for _, x in w) for w in d["weeks"]][-52:]
    mx = max(wk) or 1
    for i, v in enumerate(wk):
        ang = i / 52 * 360 - 90
        r0, ln = R + 30, 6 + 28 * (v / mx)
        col = HEAT[max(1, heat_level(v, mx))] if v else HEAT[0]
        dl = i * 0.05
        c.add(f'<g transform="rotate({r(ang)} {cx} {cy})"><path d="M{cx} {r(cy - r0)}L{cx} {r(cy - r0 - ln)}" pathLength="1" '
              f'stroke="{col}" stroke-width="4" stroke-linecap="round" stroke-dasharray="1" stroke-dashoffset="0" fill="none">'
              f'{A("stroke-dashoffset", [(0, 1), (dl, 1), (dl + 0.8, 0), (12, 0), (13, 1)], L)}</path></g>')

    # orbit with 8 logos
    orb = R + 30 + 34 + 26
    c.add(f'<circle cx="{cx}" cy="{cy}" r="{orb}" fill="none" stroke="{MUTED}" stroke-opacity=".35" stroke-dasharray="3 8"/>')
    c.add(f'<g>{SPIN(cx, cy, 40)}')
    for k, slug in enumerate(ME["orbit"]):
        a = k * 45
        c.add(f'<g transform="rotate({a} {cx} {cy})"><g transform="translate({cx + orb} {cy})"><g>{SPIN(0, 0, 40, True)}'
              f'<circle r="17" fill="#1B1D21" stroke="{BORDER}" stroke-width="2"/>{logo(slug, 18, brand_hex(slug))}</g></g></g>')
    c.add("</g>")

    # spinning ring + avatar
    c.add(f'<circle cx="{cx}" cy="{cy}" r="{R + 12}" fill="none" stroke="url(#ring)" stroke-width="3" '
          f'stroke-linecap="round" stroke-dasharray="110 26">{SPIN(cx, cy, 14)}</circle>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#1B1D21"/>')
    c.add(f'<image href="data:image/jpeg;base64,{b64}" x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}" '
          f'clip-path="url(#av)" preserveAspectRatio="xMidYMid slice" opacity="1">'
          f'{A("opacity", [(0, 0), (4.2, 0), (5, 1), (10, 1), (10.6, 0)], L)}</image>')
    if not STATIC:  # 24x24 mosaic of colour tiles that fly in, cross-fade, scatter and rebuild
        rnd = random.Random(11)
        tile = 2 * R / 24
        c.add(f'<g>{A("opacity", [(0, 0), (0.4, 1), (4.2, 1), (5, 0), (10, 0), (10.6, 1), (12.6, 1), (13.4, 0)], L)}')
        for j in range(24):
            for i in range(24):
                x, y = cx - R + (i + .5) * tile, cy - R + (j + .5) * tile
                if math.hypot(x - cx, y - cy) > R: continue
                px = grid.getpixel((i, j)); col = "#%02X%02X%02X" % px[:3]
                dx, dy, t0 = rnd.uniform(-300, 300), rnd.uniform(-220, 220), rnd.uniform(0, 2.4)
                pts = [(0, f"{r(dx)} {r(dy)}"), (t0, f"{r(dx)} {r(dy)}")]
                pts += [(t, f"{r(dx * (1 - e))} {r(dy * (1 - e))}") for t, e in
                        [(t0 + 1.6 * q / 4, 1 - (1 - q / 4) ** 3) for q in range(1, 5)]]
                pts += [(11, "0 0"), (12.8, f"{r(dx)} {r(dy)}")]
                c.add(f'<rect x="{r(x - tile / 2 - .3)}" y="{r(y - tile / 2 - .3)}" width="{r(tile + .6)}" height="{r(tile + .6)}" '
                      f'fill="{col}">{AT("translate", pts, L)}</rect>')
        c.add("</g>")
        c.add(f'<g clip-path="url(#av)"><rect x="{cx - R - 40}" y="{cy - R}" width="40" height="{2 * R}" fill="url(#scan)" opacity="0">'
              f'{AT("translate", [(5.0, "0 0"), (6.5, f"{2 * R + 40} 0")], L)}{A("opacity", [(4.9, 0), (5.0, 1), (6.5, 1), (6.6, 0)], L)}</rect></g>')

    # status pill (top right)
    sw = tw(ME["status"], 13, "m") + 44
    c.add(f'<g transform="translate({1280 - 32 - sw} 26)"><rect width="{r(sw)}" height="28" rx="14" fill="#1B1D21" stroke="{BORDER}"/>'
          f'<circle cx="16" cy="14" r="4.5" fill="{SAGE}">{A("opacity", [(0, 1), (1, .35), (2, 1)], 2)}</circle>')
    c.t(30, 19, ME["status"], 13, "m", TEXT)
    c.add("</g>")

    # typewriter whoami + name + cycling roles
    X = 480
    c.t(X, 118, "~/github", 22, "m", MUTED)
    c.t(X + tw("~/github ", 22, "m"), 118, "$", 22, "m", TANG)
    c.t(X + tw("~/github $ ", 22, "m"), 118, "whoami", 22, "m", TEXT)
    avail = 1280 - 40 - X
    size = min(70, 70 * avail / tw(ME["name"], 70, "b8"))
    c.t(X, 118 + 20 + size * .8, ME["name"], size, "b8", TEXT)
    ry = 118 + 20 + size * .8 + 62
    c.t(X, ry, ">", 28, "m", TANG)
    x0 = X + tw("> ", 28, "m")
    roles = ME["roles"][:1] if STATIC else ME["roles"]
    for i, role in enumerate(roles):
        w = tw(role, 28, "m")
        cid = c.uid("rc")
        if STATIC:
            c.t(x0, ry, role, 28, "m", TANG)
            c.add(f'<rect x="{r(x0 + w + 4)}" y="{r(ry - 24)}" width="12" height="30" fill="{TANG}"/>')
            continue
        t0 = i * 4
        c.d(f'<clipPath id="{cid}"><rect x="{r(x0)}" y="{r(ry - 34)}" width="0" height="46">'
            f'{A("width", [(t0, 0), (t0 + 1.8, w + 6), (t0 + 3.4, w + 6), (t0 + 3.9, 0)], 16)}</rect></clipPath>')
        c.add(f'<g opacity="0">{A("opacity", [(t0, 0), (t0 + .01, 1), (t0 + 3.9, 1), (t0 + 3.91, 0)], 16)}'
              f'<g clip-path="url(#{cid})">{c.T(x0, ry, role, 28, "m", TANG)}</g>'
              f'<rect x="{r(x0 + 2)}" y="{r(ry - 24)}" width="12" height="30" fill="{TANG}">'
              f'{A("x", [(t0, x0 + 2), (t0 + 1.8, x0 + w + 4), (t0 + 3.4, x0 + w + 4), (t0 + 3.9, x0 + 2)], 16)}</rect></g>')
    icons = {"pin": "M9 1a6 6 0 0 0-6 6c0 4.5 6 10 6 10s6-5.5 6-10a6 6 0 0 0-6-6zm0 8a2 2 0 1 1 0-4 2 2 0 0 1 0 4z",
             "cap": "M9 2 1 6l8 4 6-3v5h2V6L9 2zM4 10v3c0 1.5 2.2 3 5 3s5-1.5 5-3v-3l-5 2.5L4 10z",
             "bolt": "M10 1 3 10h5l-1 7 7-9H9l1-7z"}
    for k, (ic, txt, col) in enumerate([("pin", ME["location"], BLUSH), ("cap", f"{ME['college']}", BUTTER),
                                         ("bolt", ME["learning"], SAGE)]):
        y = ry + 62 + k * 40
        c.add(f'<path transform="translate({X} {y - 17})" d="{icons[ic]}" fill="{col}"/>')
        c.t(X + 32, y, txt, 20, "b5", TEXT)
    c.t(X + 32, ry + 62 + 3 * 40 - 12, ME["years"], 15, "m", MUTED)
    return [("header", c)]


# --------------------------------------------------------------------------- #
# (2) ABOUT - chat app
# --------------------------------------------------------------------------- #
CHAT = [
    ("hey, who are you?", "I'm Abhishekh, a final-year IT student in Mumbai who builds Java and Spring Boot backends."),
    ("what's your stack?", "Spring Boot, Spring Security with JWT, MySQL and PostgreSQL, Docker, and a RAG pipeline on pgvector."),
    ("anything shipped for real?", "Two remote internships, at GAO Tek Inc. and Vans & Co., plus a national hackathon final at ABV-IIITM Gwalior."),
    ("how's the problem solving?", f"{ME['cp_total']} problems solved across LeetCode, GeeksforGeeks and Codeforces, with a 9.66 CGPA."),
]


def card_about(d):
    c = Card(1280, 0, label="About me, as a chat conversation")
    b64, _ = AV
    LX, RX, MAXW, SZ, LH, L = 170, 1110, 560, 17, 24, 30
    c.header("ABOUT")
    c.add(f'<clipPath id="ma"><circle cx="{LX + 22}" cy="96" r="22"/></clipPath>'
          f'<image href="data:image/jpeg;base64,{b64}" x="{LX}" y="74" width="44" height="44" clip-path="url(#ma)"/>'
          f'<circle cx="{LX + 40}" cy="114" r="6" fill="{SAGE}" stroke="{BG}" stroke-width="3"/>')
    c.t(LX + 58, 92, ME["name"], 20, "b7", TEXT)
    c.t(LX + 58, 113, "online · usually replies in a commit", 13, "m", SAGE)
    y = 158
    for p, (q, a) in enumerate(CHAT):
        tq = 1 + 7 * p
        for who, txt, t_on in (("q", q, tq), ("a", a, tq + 2.6)):
            lines = wrap(txt, MAXW, SZ, "b5")
            w = max(tw(l, SZ, "b5") for l in lines) + 36
            h = len(lines) * LH + 22
            x = LX if who == "q" else RX - w
            fill, ink = ("#24262B", TEXT) if who == "q" else (TANG, INK)
            g = (f'<g opacity="1">{A("opacity", [(0, 0), (t_on, 0), (t_on + .35, 1), (L - 2.5, 1), (L - 1.5, 0)], L)}'
                 f'<g>{AT("translate", [(0, "0 10"), (t_on, "0 10"), (t_on + .35, "0 0"), (L - 1.5, "0 0")], L)}'
                 f'<rect x="{r(x)}" y="{r(y)}" width="{r(w)}" height="{h}" rx="20" fill="{fill}"/>')
            for i, ln in enumerate(lines):
                g += c.T(x + 18, y + 28 + i * LH, ln, SZ, "b5", ink)
            c.add(g + "</g></g>")
            if who == "a" and not STATIC:  # typing indicator where the answer will land
                ty = y
                dots = "".join(f'<circle cx="{18 + k * 14}" cy="17" r="4" fill="{TANG}"><animateTransform attributeName="transform" '
                               f'type="translate" values="0 0;0 -5;0 0" dur="0.9s" begin="{k * .15}s" repeatCount="indefinite"/></circle>'
                               for k in range(3))
                c.add(f'<g opacity="0">{A("opacity", [(tq + .8, 0), (tq + .9, 1), (t_on - .1, 1), (t_on, 0)], L)}'
                      f'<g transform="translate({RX - 66} {r(ty)})"><rect width="66" height="34" rx="17" fill="#24262B"/>{dots}</g></g>')
            y += h + 16
    c.h = int(y + 24)
    return [("about", c)]


# --------------------------------------------------------------------------- #
# (3) TECH STACK - labeled skills grouped by category
# --------------------------------------------------------------------------- #
def card_stack(d):
    total = sum(len(slugs) for _, _, slugs in ME["stack"])
    c = Card(1280, 470, label=f"Tech stack: {total} labeled technologies grouped by category")
    c.header("TECH STACK", f"{total} technologies")
    chip_w, chip_h, col_gap, row_gap = 176, 38, 12, 9
    animation_index = 0
    for ri, (title, col, slugs) in enumerate(ME["stack"]):
        cx = 215 + ri * 425
        x0 = cx - (2 * chip_w + col_gap) / 2
        c.t(cx, 126, title, 14, "m", col, "middle")
        for i, slug in enumerate(slugs):
            column = (i % 2) * (chip_w + col_gap)
            if len(slugs) % 2 and i == len(slugs) - 1:
                column = (chip_w + col_gap) / 2
            x = x0 + column
            y = 150 + (i // 2) * (chip_h + row_gap)
            name = STACK_LABELS.get(slug, slug.replace("dotjs", ".js").replace("cplusplus", "C++").title())
            badge = (f'<rect x="{r(x)}" y="{y}" width="{chip_w}" height="{chip_h}" rx="12" '
                     f'fill="{mix(BG, col, .16)}" stroke="{col}" stroke-opacity=".35"/>'
                     f'<circle cx="{r(x + 16)}" cy="{y + chip_h / 2}" r="4" fill="{col}"/>'
                     f'{c.T(x + 29, y + 24, name, 13, "b5", TEXT)}')
            if not STATIC:
                delay = animation_index * .035
                badge = (f'<g opacity="0"><animate attributeName="opacity" values="0;1" begin="{delay:.2f}s" '
                         f'dur=".35s" fill="freeze"/><animateTransform attributeName="transform" type="translate" '
                         f'values="0 8;0 0" begin="{delay:.2f}s" dur=".35s" fill="freeze"/>{badge}</g>')
            c.add(badge)
            animation_index += 1
    return [("stack", c)]


# --------------------------------------------------------------------------- #
# (4a) STATS - isometric bars + gold rank coin
# --------------------------------------------------------------------------- #
def rank_of(d):
    x = d["commits"] + 3 * d["prs"] + d["issues"] + 2 * d["stars"] + 1.5 * d["followers"] + 2 * d["contrib_to"]
    score = round(100 * (1 - math.exp(-x / 500)))
    for t, name in [(90, "S"), (75, "A+"), (60, "A"), (50, "A-"), (40, "B+"), (30, "B"), (20, "B-")]:
        if score >= t: return name, score
    return "C", score


def card_stats(d):
    c = Card(630, 440, label="GitHub stats")
    c.header("GITHUB STATS", "last 12 months")
    rank, score = rank_of(d)
    items = [("Commits", d["commits"], TANG), ("PRs", d["prs"], BUTTER), ("Issues", d["issues"], SAGE),
             ("Stars", d["stars"], BLUSH), ("Repos", d["repos"], "#9CC9FF")]
    L, floor = 9, 330
    mx = max(v for _, v, _ in items) or 1
    # floor slab
    c.add(f'<polygon points="28,{floor + 8} 392,{floor + 8} 424,{floor - 8} 60,{floor - 8}" fill="#15171A" stroke="{BORDER}"/>')
    for i in range(1, 6):
        x = 28 + i * 60.7
        c.add(f'<line x1="{r(x)}" y1="{floor + 8}" x2="{r(x + 32)}" y2="{floor - 8}" stroke="{BORDER}" stroke-opacity=".6"/>')
    for i, (name, v, col) in enumerate(items):
        H = 14 + 168 * math.log10(1 + v) / math.log10(1 + max(mx, 10))
        bx = 52 + i * 70
        t0 = 0.3 + i * 0.25
        sc = [(0, .001), (t0, .001)] + ease(t0, t0 + 1.1, .001, 1) + [(7.8, 1), (8.6, .001)]
        c.add(f'<g transform="translate({bx} {floor})"><g transform="scale(1 1)">{AT("scale", [(t, f"1 {r(s)}") for t, s in sc], L)}'
              f'<rect x="0" y="{r(-H)}" width="34" height="{r(H)}" fill="{shade(col, .85)}"/>'
              f'<polygon points="34,0 48,-8 48,{r(-8 - H)} 34,{r(-H)}" fill="{shade(col, .55)}"/></g>'
              f'<polygon points="0,0 34,0 48,-8 14,-8" fill="{mix(col, "#ffffff", .35)}" '
              f'transform="translate(0 {r(-H)})">{AT("translate", [(t, f"0 {r(-H * s)}") for t, s in sc], L)}</polygon>')
        c.add(f'<g opacity="1" transform="translate(0 {r(-H - 18)})">{A("opacity", [(0, 0), (t0 + 1, 0), (t0 + 1.3, 1), (7.8, 1), (8.4, 0)], L)}'
              f'{c.T(24, 0, f"{v:,}", 17, "b8", TEXT, "middle")}</g>')
        c.t(22, 26, name, 12, "m", MUTED, "middle")
        c.add("</g>")
    # rank coin
    ccx, ccy, cr = 520, 190, 62
    c.d('<radialGradient id="gold" cx=".35" cy=".3" r=".9"><stop offset="0" stop-color="#FFF1B0"/><stop offset=".5" stop-color="#FFD45C"/>'
        '<stop offset="1" stop-color="#C98A1B"/></radialGradient>')
    sx = [(0, 1), (5.5, 1), (6, .03), (6.5, 1), (11.5, 1), (11.75, .03), (12, 1)]
    fa = [(0, 1), (5.99, 1), (6, 0), (11.74, 0), (11.75, 1)]
    fb = [(0, 0), (5.99, 0), (6, 1), (11.74, 1), (11.75, 0)]
    c.add(f'<g transform="translate({ccx} {ccy})"><g>{AT("scale", [(t, f"{r(s)} 1") for t, s in sx], 12)}'
          f'<circle cy="10" r="{cr}" fill="#8A5A0F"/><rect x="{-cr}" y="0" width="{2 * cr}" height="10" fill="#A8741A"/>'
          f'<circle r="{cr}" fill="url(#gold)" stroke="#B8790E" stroke-width="3"/>'
          f'<circle r="{cr - 10}" fill="none" stroke="#B8790E" stroke-width="2" stroke-dasharray="3 5"/>'
          f'<g>{A("opacity", fa, 12)}{c.T(0, 20, rank, 56 if len(rank) < 2 else 46, "b8", "#5B3A06", "middle")}</g>'
          f'<g opacity="0">{A("opacity", fb, 12)}{c.T(0, -8, "SCORE", 13, "m", "#5B3A06", "middle")}{c.T(0, 28, str(score), 44, "b8", "#5B3A06", "middle")}</g>'
          f'</g></g>')
    c.t(ccx, ccy + 108, "RANK", 13, "m", MUTED, "middle")
    c.t(ccx, ccy + 130, f"{d['followers']} followers", 13, "m", MUTED, "middle")
    c.t(ccx, ccy + 150, f"{d['years']} yr on GitHub", 13, "m", MUTED, "middle")
    return [("stats", c)]


# --------------------------------------------------------------------------- #
# (4b) LANGUAGES - tilted 3D donut
# --------------------------------------------------------------------------- #
def card_langs(d):
    c = Card(630, 440, label="Most used languages")
    c.header("MOST USED LANGUAGES")
    cx, cy, Ro, Ri, K, Hh, L = 200, 215, 128, 70, .46, 26, 12
    P = lambda ang, rad, dy=0: (cx + rad * math.cos(ang), cy + rad * K * math.sin(ang) + dy)
    langs = d["langs"][:6]
    tot = sum(p for _, p, _ in langs) or 1
    a = -math.pi / 2
    slices = []
    for n, p, col in langs:
        da = p / tot * 2 * math.pi
        slices.append((n, p, col, a, a + da)); a += da
    top_i = max(range(len(slices)), key=lambda i: slices[i][1])
    def arc(a0, a1, rad, dy=0, steps=None):
        steps = steps or max(2, int(abs(a1 - a0) / math.radians(4)))
        return [P(a0 + (a1 - a0) * s / steps, rad, dy) for s in range(steps + 1)]
    poly = lambda pts: " ".join(f"{r(x)},{r(y)}" for x, y in pts)
    order = sorted(range(len(slices)), key=lambda i: math.sin((slices[i][3] + slices[i][4]) / 2))  # back first
    for rank_i, i in enumerate(order):
        n, p, col, a0, a1 = slices[i]
        t0 = rank_i * .35
        pts = ease(t0, t0 + .7, -90, 0)
        pts = [(t, f"0 {r(v)}") for t, v in pts]
        if i == top_i: pts += [(7, "0 0"), (7.8, "0 -16"), (10, "0 -16"), (10.8, "0 0")]
        else: pts += [(10.8, "0 0")]
        g = f'<g transform="translate(0 0)" opacity="1">{AT("translate", pts, L)}{A("opacity", [(0, 0), (t0, 0), (t0 + .4, 1), (11.2, 1), (11.8, 0)], L)}'
        # inner wall (back half only) / outer wall (front half)
        def visible(a0, a1, front):
            """clip [a0,a1] to the half where sin>0 (front) or sin<0 (back), shifted into [-pi/2, 3pi/2]"""
            out = []
            for k in (-2, -1, 0, 1, 2):
                lo_, hi_ = (0, math.pi) if front else (math.pi, 2 * math.pi)
                lo_, hi_ = lo_ + 2 * math.pi * k, hi_ + 2 * math.pi * k
                u, v = max(a0, lo_), min(a1, hi_)
                if v - u > 1e-3: out.append((u, v))
            return out
        for u, v in visible(a0, a1, False):
            top, bot = arc(u, v, Ri), arc(u, v, Ri, Hh)
            g += f'<polygon points="{poly(top + bot[::-1])}" fill="{shade(col, .45)}"/>'
        for u, v in visible(a0, a1, True):
            top, bot = arc(u, v, Ro), arc(u, v, Ro, Hh)
            g += f'<polygon points="{poly(top + bot[::-1])}" fill="{shade(col, .68)}"/>'
        for ang in (a0, a1):  # radial cut faces
            q = [P(ang, Ro), P(ang, Ri), P(ang, Ri, Hh), P(ang, Ro, Hh)]
            g += f'<polygon points="{poly(q)}" fill="{shade(col, .55)}"/>'
        g += f'<polygon points="{poly(arc(a0, a1, Ro) + arc(a0, a1, Ri)[::-1])}" fill="{col}" stroke="{BG}" stroke-width="1.5" stroke-linejoin="round"/>'
        c.add(g + "</g>")
    c.t(cx, cy + 6, f"{len(langs)}", 30, "b8", TEXT, "middle", 'opacity=".0"')
    # legend
    ly = 130
    for n, p, col in langs:
        c.add(f'<circle cx="402" cy="{ly - 5}" r="6" fill="{col}"/>')
        c.t(418, ly, n, 17, "b7", TEXT)
        c.t(600, ly, f"{p / tot * 100:.1f}%", 15, "m", MUTED, "end")
        ly += 38
    return [("langs", c)]


# --------------------------------------------------------------------------- #
# (5) STREAK
# --------------------------------------------------------------------------- #
def fmt(dd): return f"{dd.strftime('%b')} {dd.day}, {dd.year}" if dd else "-"
def fmt_s(dd): return f"{dd.strftime('%b')} {dd.day}" if dd else "-"


def card_streak(d):
    days = d.get("all_days") or [x for w in d["weeks"] for x in w]
    s = streaks(days)
    c = Card(1280, 300, label=f"Contribution streak: {s['cur'][0]} day current, {s['best'][0]} day longest")
    c.header("CONTRIBUTION STREAK")
    L = 8
    for x in (426, 853): c.add(f'<line x1="{x}" y1="86" x2="{x}" y2="262" stroke="{BORDER}" stroke-width="2"/>')
    # total
    c.t(213, 172, f"{s['total']:,}", 64, "b8", TANG, "middle")
    c.t(213, 206, "Total contributions (all time)" if d.get("all_days") else "Total contributions", 15, "m", TEXT, "middle")
    c.t(213, 232, f"{fmt(s['range'][0])} - {fmt(s['range'][1])}", 13, "m", MUTED, "middle")
    # current with ring + flame
    cur, cs, ce = s["cur"]; best = s["best"][0]
    pct = min(100, cur / max(best, 1) * 100)
    rx, ry, rr = 640, 158, 68
    c.add(f'<circle cx="{rx}" cy="{ry}" r="{rr}" fill="none" stroke="#24262B" stroke-width="10"/>'
          f'<circle cx="{rx}" cy="{ry}" r="{rr}" fill="none" stroke="{BUTTER}" stroke-width="10" stroke-linecap="round" '
          f'transform="rotate(-90 {rx} {ry})" pathLength="100" stroke-dasharray="{r(pct)} 100">'
          f'{A("stroke-dasharray", [(0, "0 100"), (1.8, f"{r(pct)} 100")], L)}</circle>')
    flame = "M0 -26C2 -12 -14 -10 -14 4a14 14 0 0 0 28 0C14 -4 8 -8 9 -16 5 -12 2 -18 0 -26z"
    c.add(f'<g transform="translate({rx} {ry - 34})"><g>{AT("scale", [(0, "1 1"), (.4, "1.06 .94"), (.8, ".96 1.08"), (1.2, "1 1")], 1.2)}'
          f'<path d="{flame}" fill="{TANG}"/><path d="M0 -8C1 -2 -6 -2 -6 6a6 6 0 0 0 12 0C6 2 3 0 0 -8z" fill="{BUTTER}"/></g></g>')
    c.t(rx, ry + 30, str(cur), 44, "b8", TEXT, "middle")
    c.t(rx, ry + rr + 30, "Current streak", 15, "m", TEXT, "middle")
    c.t(rx, ry + rr + 52, f"{fmt_s(cs)} - {fmt_s(ce)}" if cur else "no active streak", 13, "m", MUTED, "middle")
    # longest
    n, bs, be = s["best"]
    c.t(1066, 172, str(n), 64, "b8", SAGE, "middle")
    c.t(1066, 206, "Longest streak (days)", 15, "m", TEXT, "middle")
    c.t(1066, 232, f"{fmt(bs)} - {fmt(be)}", 13, "m", MUTED, "middle")
    return [("streak", c)]


# --------------------------------------------------------------------------- #
# (6) CONTRIBUTION TETRIS
# --------------------------------------------------------------------------- #
def card_tetris(d):
    weeks = d["weeks"][-53:]
    c = Card(1280, 366, label="Contribution graph as falling Tetris blocks")
    c.header("CONTRIBUTION TETRIS", "last 12 months - contributions by day")
    L, pitch, cell = 16, 21.6, 17
    gx, gy = (1280 - 53 * pitch) / 2 + 2, 166
    mx = max((x for w in weeks for _, x in w), default=1)
    c.add(f'<rect x="24" y="82" width="1232" height="6" rx="3" fill="#24262B"/>')
    xs = [gx + i * pitch + cell / 2 for i in range(len(weeks))]
    tp = [(0, xs[0])] + [(0.4 + i * .1, xs[i]) for i in range(0, len(weeks), 3)] + [(10, xs[-1]), (12.5, xs[0])]
    c.add(f'<g transform="translate({r(xs[-1])} 0)">{AT("translate", [(t, f"{r(x)} 0") for t, x in tp], L)}'
          f'<rect x="-22" y="76" width="44" height="18" rx="4" fill="{BUTTER}"/><rect x="-14" y="94" width="28" height="4" fill="{TANG}"/>'
          f'<line x1="0" y1="98" x2="0" y2="112" stroke="{MUTED}" stroke-width="2"/>'
          f'<path d="M-12 112h24M-12 112v8M12 112v8" stroke="{BUTTER}" stroke-width="3" fill="none" stroke-linecap="round"/>'
          f'<rect x="-8" y="116" width="16" height="16" rx="3" fill="{TANG}"/></g>')
    for i, week in enumerate(weeks):
        first_of_month = next((day for day, _ in week if day.day == 1), None)
        if first_of_month:
            c.t(gx + i * pitch, 151, first_of_month.strftime("%b"), 10, "m", MUTED)
    if weeks:
        for j, (day, _) in enumerate(weeks[0]):
            if day.weekday() in (0, 2, 4):
                c.t(gx - 8, gy + j * pitch + 12, day.strftime("%a")[:3], 9, "m", MUTED, "end")
    for i, week in enumerate(weeks):
        base_cells, falling_cells = "", ""
        for j, (day, count) in enumerate(week):
            level = 0 if count <= 0 or mx <= 0 else min(4, 1 + int(count / mx * 3.999))
            col = CONTRIBUTION_HEAT[level]
            x = r(gx + i * pitch)
            y = r(gy + j * pitch)
            base_cells += (f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" fill="{col}">'
                           f'<title>{day.isoformat()}: {count} contributions</title></rect>')
            t0 = .4 + i * .1 + j * .02
            tr = [(0, -230), (t0, -230)] + ease(t0, t0 + .35, -230, 0, 3) + [(t0 + .5, -9), (t0 + .62, 0), (10.0 + i * .04 + .8, 0), (10.0 + i * .04 + .81, -230)]
            falling_cells += (f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" fill="{col}" stroke="{col}" opacity=".7">'
                              f'{AT("translate", [(t, f"0 {r(value)}") for t, value in tr], L)}</rect>')
        c.add(base_cells)
        end = 10.0 + i * .04
        c.add(f'<g stroke-width="0" opacity="1">{A("stroke-width", [(0, 0), (end, 0), (end + .35, 7)], L)}'
              f'{A("opacity", [(0, 1), (end, 1), (end + .8, 0), (L - .01, 0), (L, 1)], L)}{falling_cells}</g>')
    c.t(32, 354, "Hover a tile to see its date and contribution count", 11, "m", MUTED)
    c.t(962, 354, "Less", 11, "m", MUTED, "end")
    for i, color in enumerate(CONTRIBUTION_HEAT):
        c.add(f'<rect x="{r(972 + i * 19)}" y="340" width="14" height="14" rx="3" fill="{color}"/>')
    c.t(1074, 354, "More", 11, "m", MUTED)
    return [("tetris", c)]


# --------------------------------------------------------------------------- #
# (7) CONTRIBUTION ACTIVITY - 3D ribbon, last 60 days
# --------------------------------------------------------------------------- #
def card_activity(d):
    days = [x for w in d["weeks"] for x in w][-60:]
    c = Card(1280, 470, label="Contribution activity, last 60 days")
    c.header("CONTRIBUTION ACTIVITY", "last 60 days")
    L, floor, px, dx, dy, MH = 10, 358, 16, 24, -13, 200
    x0 = (1280 - 59 * px - dx) / 2
    mx = max((v for _, v in days), default=1) or 1
    hs = [v / mx * MH for _, v in days]
    P = [(x0 + i * px, -h) for i, h in enumerate(hs)]
    c.d(f'<linearGradient id="fr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{TANG}" stop-opacity=".9"/>'
        f'<stop offset="1" stop-color="{TANG}" stop-opacity=".05"/></linearGradient>'
        f'<filter id="gl"><feGaussianBlur stdDeviation="3"/></filter>')
    fl = lambda pts: " ".join(f"{r(x)},{r(y)}" for x, y in pts)
    # floor
    c.add(f'<polygon points="{fl([(x0 - 8, floor), (x0 + 59 * px + 8, floor), (x0 + 59 * px + dx + 8, floor + dy), (x0 + dx - 8, floor + dy)])}" fill="#14161A" stroke="{BORDER}"/>')
    for i in range(0, 60, 4):
        c.add(f'<line x1="{r(x0 + i * px)}" y1="{floor}" x2="{r(x0 + i * px + dx)}" y2="{floor + dy}" stroke="{BORDER}" stroke-opacity=".7"/>')
    c.add(f'<line x1="{r(x0 + dx / 2)}" y1="{floor + dy / 2}" x2="{r(x0 + 59 * px + dx / 2)}" y2="{floor + dy / 2}" stroke="{BORDER}" stroke-opacity=".7"/>')
    # ribbon (drawn relative to the floor, scaled up from it)
    sc = ease(.2, 1.8, .001, 1, 5) + [(8.6, 1), (9.4, .001)]
    g = f'<g transform="translate(0 {floor})"><g>{AT("scale", [(t, f"1 {r(s)}") for t, s in [(0, .001)] + sc], L)}'
    g += f'<polygon points="{fl(P + [(P[-1][0], 0), (P[0][0], 0)])}" fill="url(#fr)"/>'
    for i in range(59):
        h = (hs[i] + hs[i + 1]) / 2 / MH
        col = mix(BUTTER, TANG, min(1, h * 1.2))
        g += (f'<polygon points="{fl([P[i], P[i + 1], (P[i + 1][0] + dx, P[i + 1][1] + dy), (P[i][0] + dx, P[i][1] + dy)])}" fill="{col}"/>')
    g += f'<polygon points="{fl([P[-1], (P[-1][0] + dx, P[-1][1] + dy), (P[-1][0] + dx, dy), (P[-1][0], 0)])}" fill="{shade(TANG, .6)}"/>'
    g += f'<polyline points="{fl(P)}" fill="none" stroke="{BUTTER}" stroke-width="2" stroke-linejoin="round"/>'
    c.add(g + "</g></g>")
    # dot riding the ridge + peak tag
    pk = max(range(60), key=lambda i: hs[i])
    if not STATIC:
        path = "M" + " L".join(f"{r(x)} {r(floor + y)}" for x, y in P)
        c.add(f'<g opacity="0">{A("opacity", [(1.8, 0), (1.9, 1), (8.4, 1), (8.6, 0)], L)}<circle r="9" fill="{BUTTER}" opacity=".5" filter="url(#gl)"/>'
              f'<circle r="5" fill="#fff" stroke="{BUTTER}" stroke-width="2"/>'
              f'<animateMotion path="{path}" dur="{L - 2.2}s" begin="1.9s" repeatCount="indefinite" calcMode="linear"/></g>')
    tag = f"{days[pk][1]} on {fmt_s(days[pk][0])}"
    tw_ = tw(tag, 13, "m") + 20
    tx, ty = P[pk][0], floor + P[pk][1] - 38
    c.add(f'<g opacity="1">{A("opacity", [(0, 0), (1.8, 0), (2.2, 1), (8.4, 1), (8.8, 0)], L)}'
          f'<rect x="{r(tx - tw_ / 2)}" y="{r(ty - 18)}" width="{r(tw_)}" height="26" rx="13" fill="{BUTTER}"/>'
          f'<path d="M{r(tx - 5)} {r(ty + 8)}l5 7 5-7z" fill="{BUTTER}"/>{c.T(tx, ty, tag, 13, "m", INK, "middle")}</g>')
    # weekday initials + month labels
    for i, (dd, _) in enumerate(days):
        c.t(x0 + i * px + 3, floor + 18, "MTWTFSS"[dd.weekday()], 9, "m", MUTED, "middle")
        if i == 0 or dd.day == 1:
            c.t(x0 + i * px, floor + 38, dd.strftime("%b").upper(), 11, "m", BUTTER)
    # legend
    lx = 1280 - 32 - 5 * 18 - 80
    c.t(lx, 438, "Less", 11, "m", MUTED, "end")
    for k in range(5): c.add(f'<rect x="{lx + 10 + k * 18}" y="428" width="14" height="14" rx="3" fill="{HEAT[k + 1] if k else HEAT[0]}"/>')
    c.t(lx + 10 + 5 * 18 + 4, 438, "More", 11, "m", MUTED)
    return [("activity", c)]


# --------------------------------------------------------------------------- #
# LATEST PUSHES - newest commit of your most recently pushed public repos
# --------------------------------------------------------------------------- #
def ago(iso):
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).replace(tzinfo=None)
    sec = max(0, int((dt.datetime.utcnow() - t).total_seconds()))
    for n, u in ((86400, "d"), (3600, "h"), (60, "m")):
        if sec >= n: return f"{sec // n}{u} ago"
    return "just now"


def trunc(s, maxw, size, k):
    if tw(s, size, k) <= maxw: return s
    while s and tw(s + "...", size, k) > maxw: s = s[:-1]
    return s.rstrip() + "..."


def card_recent(d):
    rows = d.get("recent") or []
    c = Card(1280, 110 + max(1, len(rows)) * 58, label="Latest pushes")
    c.header("LATEST PUSHES", "live from GitHub")
    if not rows:
        c.t(640, 110, "No public pushes found yet.", 18, "b5", MUTED, "middle"); return [("recent", c)]
    L = 10
    for i, (name, msg, when, lang, col) in enumerate(rows):
        y = 100 + i * 58
        c.add(f'<g opacity="1">{A("opacity", [(0, 0), (i * .25, 0), (i * .25 + .4, 1)], L)}'
              f'<rect x="32" y="{y}" width="1216" height="46" rx="12" fill="#15171A" stroke="{BORDER}"/>'
              f'<circle cx="58" cy="{y + 23}" r="6" fill="{col}"/>')
        c.t(76, y + 29, trunc(name, 300, 19, "b7"), 19, "b7", TEXT)
        c.t(400, y + 29, trunc(msg, 640, 16, "b5"), 16, "b5", MUTED)
        c.t(1226, y + 28, ago(when), 13, "m", TANG, "end")
        c.add("</g>")
    return [("recent", c)]


# --------------------------------------------------------------------------- #
# (8) TROPHY CABINET
# --------------------------------------------------------------------------- #
METAL = {"GOLD": ("#FFE9A0", "#FFD45C", "#B8860B"), "SILVER": ("#F4F6F8", "#C9CED6", "#7C828C"),
         "BRONZE": ("#F2B58A", "#D88A55", "#7A4320"), "ROOKIE": ("#8A8E97", "#6B6F78", "#42454C")}


def tier_of(v, th):
    b, s, g = th
    if v >= g: return "GOLD", None, g
    if v >= s: return "SILVER", g, g
    if v >= b: return "BRONZE", s, s
    return "ROOKIE", b, b


def card_trophies(d):
    c = Card(1280, 450, label="Trophy cabinet")
    c.header("TROPHY CABINET", "ranked by thresholds")
    items = [("Commits", d["commits"], (50, 200, 500)), ("Stars", d["stars"], (1, 10, 50)),
             ("Pull requests", d["prs"], (5, 25, 100)), ("Repos", d["repos"], (5, 15, 40)),
             ("Followers", d["followers"], (3, 25, 100)), ("Issues", d["issues"], (3, 15, 50)),
             ("Years", d["years"], (1, 3, 5))]
    c.d('<linearGradient id="spot" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".16"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="ped" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2E3138"/><stop offset="1" stop-color="#1A1C20"/></linearGradient>')
    for k, (name, v, th) in enumerate(items):
        tier, nxt, goal = tier_of(v, th)
        lo, mid, hi = METAL[tier]
        gid = f"m{k}"
        slide = "" if STATIC else ('<animateTransform attributeName="gradientTransform" type="translate" values="0 0;1 0" '
                                   'dur="3.2s" repeatCount="indefinite"/>')
        c.d(f'<linearGradient id="{gid}" x1="0" y1="0" x2=".5" y2="0" spreadMethod="reflect"><stop offset="0" stop-color="{hi}"/>'
            f'<stop offset=".5" stop-color="{lo}"/><stop offset="1" stop-color="{hi}"/>{slide}</linearGradient>')
        x = 45 + 85 + k * 170
        base = 262
        c.add(f'<polygon points="{x - 9},82 {x + 9},82 {x + 70},{base + 4} {x - 70},{base + 4}" fill="url(#spot)"/>')
        cup = (f'<path d="M-30 -104H30C30 -66 18 -50 0 -50-18 -50-30 -66-30 -104z" fill="url(#{gid})"/>'
               f'<path d="M-30 -96C-54 -96-54 -66-27 -62M30 -96C54 -96 54 -66 27 -62" fill="none" stroke="url(#{gid})" stroke-width="6" stroke-linecap="round"/>'
               f'<rect x="-5" y="-50" width="10" height="20" fill="url(#{gid})"/><rect x="-24" y="-32" width="48" height="12" rx="3" fill="url(#{gid})"/>'
               f'<ellipse cx="-12" cy="-86" rx="4" ry="14" fill="#fff" opacity=".28"/>')
        c.add(f'<g transform="translate({x} {base - 28})"><g>{AT("translate", [(0, "0 0"), (2 + k * .3, "0 -6"), (4 + k * .6, "0 0")], 4 + k * .6)}{cup}</g></g>')
        # pedestal
        c.add(f'<ellipse cx="{x}" cy="{base}" rx="52" ry="12" fill="#343841"/><rect x="{x - 52}" y="{base}" width="104" height="40" fill="url(#ped)"/>'
              f'<ellipse cx="{x}" cy="{base + 40}" rx="52" ry="12" fill="#1A1C20"/><ellipse cx="{x}" cy="{base}" rx="52" ry="12" fill="#3A3E47"/>')
        c.t(x, base + 30, tier, 13, "b8", mid, "middle", 'letter-spacing="2" stroke="#000" stroke-opacity=".4" stroke-width=".6"')
        c.t(x, base + 82, name, 17, "b7", TEXT, "middle")
        c.t(x, base + 106, f"{v:,}", 20, "b8", mid, "middle")
        frac = 1 if nxt is None else min(1, v / goal)
        c.add(f'<rect x="{x - 50}" y="{base + 120}" width="100" height="6" rx="3" fill="#24262B"/>'
              f'<rect x="{x - 50}" y="{base + 120}" width="{r(100 * frac)}" height="6" rx="3" fill="{mid}">'
              f'{A("width", [(0, 0), (1.5, 100 * frac)], 6)}</rect>')
        c.t(x, base + 146, "max tier" if nxt is None else f"next tier at {goal:,}", 11, "m", MUTED, "middle")
    return [("trophies", c)]


# --------------------------------------------------------------------------- #
# (9) ACHIEVEMENTS
# --------------------------------------------------------------------------- #
GLYPHS = [
    "M12 2l3 7 7 .6-5.3 4.7 1.6 7.2L12 17.8 5.7 21.5l1.6-7.2L2 9.6 9 9z",
    "M13 2 4 14h7l-1 8 9-12h-7z",
    "M6 7v10M18 10c0 5-6 4-12 7M6 3a2 2 0 1 0 .01 0zM6 17a2 2 0 1 0 .01 0zM18 6a2 2 0 1 0 .01 0z",
    "M12 21s-8-5.5-8-11a4.5 4.5 0 0 1 8-2.6A4.5 4.5 0 0 1 20 10c0 5.5-8 11-8 11z",
    "M12 2 4 5v6c0 5 3.5 9 8 11 4.5-2 8-6 8-11V5z",
    "M9 9h6v8a3 3 0 0 1-6 0zM9 5l1.5 2M15 5l-1.5 2M5 11l4 1M19 11l-4 1M5 18l4-1M19 18l-4 1",
    "M12 2c4 2 6 6 6 10l-3 3H9l-3-3c0-4 2-8 6-10zM9 15l-2 5 5-2M15 15l2 5-5-2",
    "M12 2 3 7v10l9 5 9-5V7zM3 7l9 5 9-5M12 12v10",
]


def card_achievements(d):
    ach = d["achievements"]
    c = Card(1280, 0, label="GitHub achievements")
    c.header("ACHIEVEMENTS", "scraped from your profile" if ach else "")
    if not ach:
        c.h = 150
        c.t(640, 100, "No achievements yet - merge a PR, get a star, keep shipping.", 18, "b5", MUTED, "middle")
        return [("achievements", c)]
    per, rr = 8, 50
    cols = [TANG, BUTTER, SAGE, BLUSH]
    for n, (name, tier) in enumerate(ach):
        row, col_i = divmod(n, per)
        cnt = min(per, len(ach) - row * per)
        x = 640 + (col_i - (cnt - 1) / 2) * 150
        y = 140 + row * 190
        acc = cols[n % 4]
        hx = " ".join(f"{r(rr * math.cos(math.radians(60 * k - 90)))},{r(rr * math.sin(math.radians(60 * k - 90)))}" for k in range(6))
        t0 = 1 + n * 1.3
        flip = [(0, "1 1"), (t0, "1 1"), (t0 + .4, ".03 1"), (t0 + .8, "1 1")]
        g = (f'<g transform="translate({r(x)} {y})"><g>{AT("scale", flip, 14 if len(ach) <= 8 else 14 + n)}'
             f'<polygon points="{hx}" fill="#1B1D21" stroke="{acc}" stroke-width="3" stroke-linejoin="round"/>'
             f'<polygon points="{" ".join(f"{r(float(a) * .82)},{r(float(b) * .82)}" for a, b in (p.split(",") for p in hx.split()))}" '
             f'fill="none" stroke="{acc}" stroke-opacity=".35"/>'
             f'<g transform="translate(-17 -17) scale(1.42)" fill="none" stroke="{acc}" stroke-width="1.7" stroke-linecap="round" '
             f'stroke-linejoin="round"><path d="{GLYPHS[sum(map(ord, name)) % len(GLYPHS)]}"/></g></g>')
        if tier > 1:  # tier chip, spins like a coin
            g += (f'<g transform="translate(34 36)"><g>{AT("scale", [(0, "1 1"), (1, ".05 1"), (2, "1 1")], 2)}'
                  f'<circle r="15" fill="{acc}" stroke="{BG}" stroke-width="3"/>{c.T(0, 5, f"x{tier}", 13, "b8", INK, "middle")}</g></g>')
        c.add(g + "</g>")
        for i, ln in enumerate(wrap(name, 130, 14, "b7")[:2]):
            c.t(x, y + rr + 26 + i * 18, ln, 14, "b7", TEXT, "middle")
    c.h = 140 + ((len(ach) - 1) // per) * 190 + 130
    return [("achievements", c)]


# --------------------------------------------------------------------------- #
# (10) COMPETITIVE PROGRAMMING
# --------------------------------------------------------------------------- #
def card_cp(d):
    c = Card(1280, 270, label="Competitive programming")
    c.header("COMPETITIVE PROGRAMMING", f"{ME['cp_total']} problems solved in total")
    cols = [TANG, BLUSH, SAGE, BUTTER]
    w, gap = 288, 20
    x0 = (1280 - 4 * w - 3 * gap) / 2
    c.d('<linearGradient id="shine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    for i, p in enumerate(ME["cp"]):
        x = x0 + i * (w + gap)
        cid = f"cc{i}"
        c.d(f'<clipPath id="{cid}"><rect x="{r(x)}" y="84" width="{w}" height="150" rx="16"/></clipPath>')
        c.add(f'<g>{AT("translate", [(0, "0 0"), (2 + i * .4, "0 -4"), (4 + i * .8, "0 0")], 4 + i * .8)}'
              f'<rect x="{r(x)}" y="84" width="{w}" height="150" rx="16" fill="{cols[i]}"/>'
              f'<g transform="translate({r(x + w - 70)} 160)" opacity=".2">{logo(p["slug"], 130, INK)}</g>')
        c.add(f'<g clip-path="url(#{cid})"><rect x="{r(x - 90)}" y="70" width="70" height="180" fill="url(#shine)" transform="skewX(-14)" opacity="0">'
              f'{AT("translate", [(1 + i * .5, "0 0"), (2.6 + i * .5, f"{w + 220} 0")], 8)}{A("opacity", [(1 + i * .5, 1), (2.6 + i * .5, 1), (2.61 + i * .5, 0)], 8)}</rect></g>')
        c.t(x + 22, 122, p["name"], 24, "b8", INK)
        c.t(x + 22, 190, str(p["count"]) if p["count"] is not None else "-", 54, "b8", INK)
        c.t(x + 22, 214, "problems solved" if p["count"] is not None else "add your count in render.py", 12, "m", INK, extra='opacity=".75"')
        if p["handle"]: c.t(x + w - 22, 122, "@" + p["handle"], 12, "m", INK, "end", 'opacity=".75"')
        c.add("</g>")
    return [("cp", c)]


# --------------------------------------------------------------------------- #
# (11) PROJECT CARDS
# --------------------------------------------------------------------------- #
def card_projects(d):
    out = []
    for i, p in enumerate(ME["projects"]):
        col = [TANG, BUTTER, SAGE, BLUSH][i % 4]
        c = Card(630, 210, frame=False, label=f"Project: {p['repo']}")
        c.add(f'<rect width="630" height="210" rx="18" fill="{col}"/>'
              f'<g opacity=".12" transform="translate(500 120)">{logo("github", 190, INK, 0, 0)}</g>')
        chip = tw("Public", 12, "m") + 22
        size = min(28, 28 * (630 - 64 - chip - 14) / tw(p["repo"], 28, "b8"))
        c.t(32, 56, p["repo"], size, "b8", INK)
        c.add(f'<rect x="{r(630 - 32 - chip)}" y="30" width="{r(chip)}" height="26" rx="13" fill="none" stroke="{INK}" stroke-opacity=".6"/>')
        c.t(630 - 32 - chip / 2, 48, "Public", 12, "m", INK, "middle")
        for k, ln in enumerate(wrap(p["desc"], 520, 16, "b5")[:2]):
            c.t(32, 96 + k * 24, ln, 16, "b5", INK)
        c.add(f'<circle cx="40" cy="168" r="6" fill="{INK}"/>')
        c.t(54, 173, p["lang"], 14, "b7", INK)
        x = 54 + tw(p["lang"], 14, "b7") + 22
        for t_ in p["tech"]:
            w = tw(t_, 12, "m") + 20
            c.add(f'<rect x="{r(x)}" y="152" width="{r(w)}" height="26" rx="13" fill="{INK}" fill-opacity=".14"/>')
            c.t(x + w / 2, 169, t_, 12, "m", INK, "middle")
            x += w + 8
        out.append((f"project{i + 1}", c))
    return out


# --------------------------------------------------------------------------- #
# (12) LINK BUTTONS + FOOTER
# --------------------------------------------------------------------------- #
LINKS = [("Email", "gmail", "email", TANG), ("LinkedIn", "linkedin", "linkedin", "#6FB1FF"), ("X", "x", "x", TEXT),
         ("LeetCode", "leetcode", "leetcode", BUTTER), ("GeeksforGeeks", "geeksforgeeks", "geeksforgeeks", SAGE),
         ("Codeforces", "codeforces", "codeforces", "#9CC9FF"), ("CodeChef", "codechef", "codechef", BLUSH)]


def card_links(d):
    out = []
    for name, slug, key, col in LINKS:
        c = Card(172, 64, label=name)
        c.d(f'<filter id="gw" x="-30%" y="-300%" width="160%" height="700%"><feGaussianBlur stdDeviation="3"/></filter>')
        sz = 13 if len(name) > 10 else 15
        W = 24 + 8 + tw(name, sz, "m")
        x = (172 - W) / 2
        c.add(logo(slug, 24, col, x + 12, 28))
        c.t(x + 32, 28 + sz * .35, name, sz, "m", TEXT)
        c.add(f'<line x1="26" y1="52" x2="146" y2="52" stroke="{col}" stroke-width="4" stroke-linecap="round" opacity=".55" filter="url(#gw)">'
              f'{A("opacity", [(0, .3), (1.5, .8), (3, .3)], 3)}</line>'
              f'<line x1="26" y1="52" x2="146" y2="52" stroke="{col}" stroke-width="2" stroke-linecap="round"/>')
        out.append((f"link_{key}", c))
    return out


def card_footer(d):
    c = Card(1280, 130, label="Thanks for stopping by")
    text = "Thanks for stopping by — let’s build something that scales."
    w = tw(text, 24, "m")
    x = 640 - w / 2
    cid = "ft"
    c.d(f'<clipPath id="{cid}"><rect x="{r(x - 2)}" y="40" width="{r(w + 8)}" height="50">'
        f'{A("width", [(0, 0), (4.2, w + 8), (9, w + 8), (9.4, 0)], 11)}</rect></clipPath>')
    if STATIC: c.d("")
    c.add(f'<g clip-path="url(#{cid})">{c.T(x, 74, text, 24, "m", TEXT)}</g>' if not STATIC else c.T(x, 74, text, 24, "m", TEXT))
    c.add(f'<rect x="{r(x + w + 4)}" y="52" width="12" height="28" fill="{TANG}">'
          f'{A("x", [(0, x), (4.2, x + w + 4), (9, x + w + 4), (9.4, x)], 11)}{A("opacity", [(0, 1), (.5, 1), (.51, 0), (1, 0), (1.01, 1)], 1)}</rect>')
    return [("footer", c)]


# --------------------------------------------------------------------------- #
BUILDERS = [card_header, card_about, card_stack, card_stats, card_langs, card_streak, card_tetris, card_activity, card_recent,
            card_trophies, card_achievements, card_cp, card_projects, card_links, card_footer]
AV = None


def main():
    global STATIC, AV
    d = fetch()
    if SAMPLE and os.environ.get("GITHUB_ACTIONS"):
        raise SystemExit("ERROR: GitHub data could not be fetched, refusing to publish sample numbers. "
                         "Check the log above (token / API error).")
    AV = avatar()
    modes = [True] if os.environ.get("STATIC") == "1" else [False, True]
    for stale in (OUT_ROOT / "static").glob("*.svg") if modes == [True] else OUT_ROOT.rglob("*.svg"):
        stale.unlink()
    for static in modes:
        STATIC = static
        out = OUT_ROOT / ("static" if static else "")
        out.mkdir(parents=True, exist_ok=True)
        for build in BUILDERS:
            for name, card in build(d):
                svg = card.svg()
                (out / f"{name}.svg").write_text(svg, encoding="utf8")
                print(f"{'static/' if static else ''}{name}.svg  {len(svg) / 1024:.0f} KB")
    if SAMPLE: print("NOTE: sample data was used (no GITHUB_TOKEN / API failure)")


if __name__ == "__main__":
    main()
