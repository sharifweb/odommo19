#!/usr/bin/env python3
"""Build the Odommo '19 static website into the repository root.

    python3 src/build.py            # from the repository root

Inputs: the portfolio catalogue (see data.py), photos, partner logos, src/templates, src/static.
Output: index.html, about.html, ..., events/*.html, years/*.html, programmes/*.html, work/*.html, partners/*.html, assets/.
Plain HTML with relative links: works on GitHub Pages, Vercel, Netlify or any static host, at a domain root or a sub-path.
"""
import hashlib, json, os, re, shutil, sys, datetime
from collections import Counter, OrderedDict
from jinja2 import Environment, FileSystemLoader, select_autoescape, pass_context
from markupsafe import Markup, escape
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import content as C
from data import load, SECTORS, KINDS, slugify
from partners import GROUP_NAMES

PHOTO_DIRS = [os.path.join(HERE, "photos"), "/mnt/project-files/odommo-portfolio/photos",
              "/home/user/sharifweb/sharifulislam.me/public/img"]
LOGO_DIRS = [os.path.join(HERE, "logos"), "/mnt/project-files/odommo-portfolio/logos"]
OUT_IMG = os.path.join(ROOT, "assets", "img")
V = datetime.date.today().strftime("%Y%m%d")

ICONS = {
    "ig": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7.5 2h9A5.5 5.5 0 0 1 22 7.5v9a5.5 5.5 0 0 1-5.5 5.5h-9A5.5 5.5 0 0 1 2 16.5v-9A5.5 5.5 0 0 1 7.5 2zm0 2A3.5 3.5 0 0 0 4 7.5v9A3.5 3.5 0 0 0 7.5 20h9a3.5 3.5 0 0 0 3.5-3.5v-9A3.5 3.5 0 0 0 16.5 4zM12 7a5 5 0 1 1 0 10 5 5 0 0 1 0-10zm0 2a3 3 0 1 0 0 6 3 3 0 0 0 0-6zm5.3-3.2a1.2 1.2 0 1 1 0 2.4 1.2 1.2 0 0 1 0-2.4z"/></svg>',
    "li": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9.5h4V21H3zM9.5 9.5h3.8v1.6h.1c.5-1 1.8-2 3.8-2 4 0 4.8 2.6 4.8 6V21h-4v-5c0-1.2 0-2.8-1.7-2.8s-2 1.3-2 2.700V21h-4z"/></svg>',
    "x": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round"/></svg>',
    "fb": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 12a10 10 0 1 0-11.6 9.9v-7H7.9V12h2.5V9.8c0-2.5 1.5-3.9 3.8-3.9 1.1 0 2.2.2 2.2.2v2.5h-1.3c-1.2 0-1.6.8-1.6 1.6V12h2.8l-.4 2.9h-2.4v7A10 10 0 0 0 22 12z"/></svg>',
    "mail": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zm9 7.2L4 7.1V17h16V7.1l-8 5.1zM5.1 7 12 11.4 18.9 7H5.1z"/></svg>',
}
NAV = [("about.html", "About"), ("programmes.html", "Programmes"), ("work.html", "Focus areas"), ("timeline.html", "Year by year"),
       ("partners.html", "Partners"), ("impact.html", "Impact"), ("press.html", "News"), ("gallery.html", "Gallery")]

YEAR_TEXT = {
    2018: ("The founding", "Membership forms, a first lesson for street children, blankets for the winter and free blood grouping for 400+ people on Victory Day."),
    2019: ("Finding our feet", "The Wall of Humanity, school quiz contests, iftar for madrasa students, the first anniversary and a junior team."),
    2020: ("Serving through COVID-19", "Food aid and Eid gifts in the lockdown, online health sessions and the launch of the sanitary pad project."),
    2021: ("Programmes in seasons", "The Pad Bank, Odommo Book House, a cataract operation, murals, and the second and third seasons of our relief programmes."),
    2022: ("Libraries and a climate wing", "Odommo '19 Pathagar, the Mobile Library, Mahiyoshir Surokshay Odommo, flood relief for Sylhet and the first climate strike."),
    2023: ("Books on the move", "School libraries, a library in the Bandarban hills, menstrual health in tea gardens and Book Exchange Festivals in three districts."),
    2024: ("A registered foundation", "A new name, government registration, book festivals in Rangpur and Rajshahi, and national climate partnerships."),
    2025: ("National scale-up", "ActionAid's GOLD programme, a Jamalpur committee, Plan International's Equality Award and a plastic-free market in Mymensingh."),
    2026: ("On the global stage", "Plastic-free shops, the Planet vs Plastic exhibition, a city memorandum, LCOY, the Iris Prize and our own side event at COP31."),
}
SECTOR_COVERS = {"CLI": "od-y2026-climate-strike.jpg", "EDU": "od-library-van.jpg", "HEA": "od-menstrual-health.jpg",
                 "HUM": "od-blanket-2018.jpg", "YLC": "od-training.jpg", "CIV": "od-y2019-boishakh.jpg",
                 "ORG": "od-y2018-street-school.jpg", "REC": "pw-24-exhibition.jpg"}
HERO_CAPS = {
    "pw-29-lcoy-2026.jpg": "LCOY Bangladesh 2026, which Odommo co-led",
    "od-menstrual-health.jpg": "Mahiyoshir Surokshay Odommo, menstrual-health session",
    "od-mobile-library.jpg": "The Mobile Library, 'books at the reader's doorstep'",
    "pw-12-human-chain.jpg": "Human chain against single-use plastic, Sankipara Bazar, Mymensingh",
    "od-winter-clothes.jpg": "Ushnotar Chhoya, winter clothes for people in need",
}
MOSAIC = ["od-y2018-street-school.jpg", "pw-10-street-drama.jpg", "od-y2023-book-exchange.jpg"]
YEAR_COVERS = {2018: "2018-12-09_post-646121669401_img-1.jpg", 2019: "2019-04-14_post-561208111225_img-2.jpg",
               2020: "2020-10-08_post-338872266788_img-1.jpg", 2021: "2021-01-ushnotar-chhoya-s3.jpg",
               2022: "2022-climate-movement.jpg", 2023: "2023-11-25_post-016069395609_img-1.jpg",
               2024: "2024-01-27_post-824095514806_img-1.jpg", 2025: "pw-06-climate-strike-2025.jpg",
               2026: "pw-35-innovation-winners.jpg"}
ABOUT_MOSAIC = ["pw-29-lcoy-2026.jpg", "2019-09-29_post-830277784317_img-2.jpg", "pw-23-training-dec2025.jpg"]
REEL_A = ["2022-mobile-library.jpg", "od-y2023-book-exchange.jpg", "2023-11-25_post-016069395609_img-1.jpg", "od-y2018-street-school.jpg",
          "2024-03-09_post-039806326568_img-3.jpg", "2019-12-28_post-674146966596_img-2.jpg", "od-library-van.jpg"]
REEL_B = ["pw-06-climate-strike-2025.jpg", "pw-29-lcoy-2026.jpg", "2025-03-01_post-669411563605_img-2.jpg", "pw-15-jamalpur.jpg",
          "2026-05-08_post-925928871283_img-2.jpg", "od-y2025-run4climate.jpg", "2022-climate-movement.jpg"]
REEL_C = ["pw-23-training-dec2025.jpg", "od-menstrual-health.jpg", "2021-01-ushnotar-chhoya-s3.jpg", "2019-11-26-blood-grouping-s3.jpg",
          "2023-04-19_post-599302937287_img-1.jpg", "pw-35-innovation-winners.jpg", "od-winter-clothes.jpg"]
BANNERS = {"og": "2022-climate-movement.jpg", "about": "2021-01-ushnotar-chhoya-s3.jpg", "programmes": "2022-mobile-library.jpg",
           "work": "2022-climate-movement.jpg", "timeline": "2019-11-26-blood-grouping-s3.jpg", "events": "od-menstrual-health.jpg",
           "partners": "2022-mahiyoshi-bandarban-1.jpg", "impact": "pw-06-climate-strike-2025.jpg", "press": "pw-35-innovation-winners.jpg",
           "gallery": "od-winter-clothes.jpg", "contact": "2021-01-ushnotar-chhoya-s3.jpg",
           "cta": "pw-29-lcoy-2026.jpg", "climate": "2022-climate-movement.jpg", "library": "2022-mobile-library.jpg"}
PALETTE = ["#001455", "#2176FA", "#3D7A1E", "#14A3A3", "#7A5CC8", "#D9487D", "#E8962E", "#0a6e8a"]


# ---------------------------------------------------------------- images
def find_photo(name):
    for d in PHOTO_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    raise SystemExit(f"Photo not found: {name}")


WIDTHS = (480, 960, 1600)
META = {}
RATINGS = json.load(open(os.path.join(HERE, "photo_ratings.json")))


def stem(name):
    return os.path.splitext(name)[0]


def process_photo(name):
    """Write 480/960/1600 px WebP versions (never upscaled) and remember the size list and a tiny hash for de-duplication."""
    src = find_photo(name)
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    W, H = im.size
    sizes = sorted({w for w in WIDTHS if w < W * 0.92} | {min(W, 1600)})
    META[name] = {"w": W, "h": H, "sizes": sizes, "hash": dhash(im)}
    for w in sizes:
        out = os.path.join(OUT_IMG, str(w), stem(name) + ".webp")
        if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(src):
            continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        c = im.copy()
        if w < W:
            c = c.resize((w, round(H * w / W)), Image.LANCZOS)
        c.save(out, "WEBP", quality=80 if w >= 960 else 76, method=5)


def dhash(im, n=8):
    g = im.convert("L").resize((n + 1, n), Image.LANCZOS)
    px = list(g.getdata())
    bits = 0
    for r in range(n):
        for c in range(n):
            bits = (bits << 1) | (px[r * (n + 1) + c] > px[r * (n + 1) + c + 1])
    return bits


def same_photo(a, b):
    return bin(META[a]["hash"] ^ META[b]["hash"]).count("1") <= 5


def rating(name):
    return RATINGS.get(name, {}).get("score", 5)


def is_bad(name):
    r = RATINGS.get(name)
    if not r:
        return False
    f = (r.get("flag") or "").lower()
    return "political" in f or "portrait" in f or r["score"] <= 2


def pic(R, name, alt="", sizes="100vw", cls="", eager=False, focus=None, extra=""):
    """Responsive <img> with width/height (no layout shift), srcset and a focal point."""
    m = META[name]
    ws = m["sizes"]
    st = stem(name)
    srcset = ", ".join(f"{R}assets/img/{w}/{st}.webp {w}w" for w in ws)
    mid = min(ws, key=lambda w: abs(w - 960))
    fp = focus or RATINGS.get(name, {}).get("focus") or "50% 50%"
    big = ws[-1]
    return Markup(f'<img src="{R}assets/img/{mid}/{st}.webp" srcset="{srcset}" sizes="{escape(sizes)}" width="{ws[-1]}" height="{round(m["h"] * ws[-1] / m["w"])}" '
                  f'alt="{escape(alt)}" decoding="async" {"fetchpriority=high" if eager else "loading=lazy"}'
                  f'{(" class=" + chr(34) + cls + chr(34)) if cls else ""} style="object-position:{fp}"'
                  f'{(" data-full=" + chr(34) + R + "assets/img/" + str(big) + "/" + st + ".webp" + chr(34)) if "data-cap" in extra else ""} {extra}>')


NOT_PHOTO = re.compile(r"\b(poster|card|banner of|event banner|banner \"|slide|screenshot|graphic|certificate and crest|registration certificate|"
                       r"nominee list|contents page|application form|projector screen|close-up of a pack|teaser|backdrop showing|"
                       r"board, listing|\"our youth partners\" board|new logo|medals|ludo)", re.I)
GALLERY_SKIP = {"2024-12-21_post-493460014534_img-1.jpg", "2023-03-10_post-637381900146_img-2.jpg", "2023-03-31_post-884094008808_img-1.jpg", "pw-14-dustbin.jpg", "pw-16-graffiti.jpg", "2022-02-09_post-593683274637_img-2.jpg", "2022-mahiyoshi-bandarban-banner.jpg", "2021-12-13_post-990313601641_img-1.jpg", "2023-12-05_post-989608798255_img-1.jpg"}


def is_people_photo(p):
    """Gallery shows only real event photos with people: no posters, cards, banners, slides or documents."""
    return p["file"] not in GALLERY_SKIP and not NOT_PHOTO.search(p.get("alt") or "")


def process_logo(name):
    for d in LOGO_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            im = Image.open(p).convert("RGBA")
            im.thumbnail((160, 160), Image.LANCZOS)
            im.save(os.path.join(ROOT, "assets", "logos", os.path.splitext(name)[0] + ".webp"), "WEBP", quality=86, method=6)
            return True
    return False


# ---------------------------------------------------------------- helpers
def first_sentence(t, n=170):
    s = re.split(r"(?<=[.!?])\s+", t.strip())[0]
    if len(s) > n:
        s = s[:n].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return s


def initials(name):
    words = [w for w in re.findall(r"[A-Za-z0-9']+", re.sub(r"\(.*?\)", "", name)) if w.lower() not in {"of", "the", "and", "for", "in", "o"}]
    if len(words) == 1:
        return words[0][:3].upper() if words[0].isupper() else words[0][:2].upper()
    return "".join(w[0] for w in words[:3]).upper()


def color_for(name):
    return PALETTE[int(hashlib.md5(name.encode()).hexdigest(), 16) % len(PALETTE)]


def year_span(years):
    if not years:
        return ""
    a, b = min(years), max(years)
    return str(a) if a == b else f"{a} to {b}"


def score(e):
    return (len(e["photos"]) > 0) * 10 + len(e["nums"]) * 2 + len(e["partners"]) + (e["kind"] == "project") * 3 - (e["sector"] == "ORG") * 6


# ---------------------------------------------------------------- build
def main():
    events, reg = load()
    by_i = {e["i"]: e for e in events}
    by_slug = {e["slug"]: e for e in events}
    overrides = getattr(C, "EVENT_PHOTOS", {})
    for sl, items in overrides.items():
        if sl in by_slug:
            e = by_slug[sl]
            e["photos"] = [{"file": f, "alt": c} for f, c in items] + [p for p in e["photos"] if p["file"] not in {f for f, _ in items}]

    for e in events:
        e["title"] = e["title"].replace("STEM Prize", "Stem Prize")
        e["desc"] = e["desc"].replace("STEM Prize", "Stem Prize")
        e["nums"] = [tuple(str(x).replace("STEM Prize", "Stem Prize") for x in n) for n in e["nums"]]

    # every photo that could be shown: measure it once (also used to drop duplicates and weak photos)
    for e in events:
        for p in e["photos"]:
            if p["file"] not in META:
                process_photo(p["file"])
    for e in events:
        first = {p["file"] for p in e["photos"][:len(overrides.get(e["slug"], []))]}
        keep, kept = [], []
        for p in e["photos"]:
            f = p["file"]
            if (is_bad(f) and f not in first) or any(same_photo(f, k) for k in kept):
                continue
            keep.append(p); kept.append(f)
        lead = [p for p in keep if p["file"] in first]
        rest = sorted([p for p in keep if p["file"] not in first], key=lambda p: (-rating(p["file"]), -META[p["file"]]["w"]))
        e["photos"] = lead + rest

    # partners
    for p in reg.values():
        p["initials"] = initials(p["name"])
        p["color"] = color_for(p["name"])
        p["years"] = year_span([by_slug[s]["year"] for s in p["events"]])
        p["evobjs"] = [by_slug[s] for s in p["events"]]
    used = {k: p for k, p in reg.items() if p["events"] and p["group"] not in ("wing",)}

    # events: derived fields
    for e in events:
        e["teaser"] = first_sentence(e["desc"])
        e["place_short"] = re.split(r"[;,(]", e["place"])[0].strip() if e["place"] else ""
        e["kind_name"] = KINDS.get(e["kind"], e["kind"].title())
        e["short_title"] = e["title"] if len(e["title"]) < 48 else e["title"][:45].rsplit(" ", 1)[0] + "..."
        e["wings"] = [reg[s] for s, _ in e["partners"] if reg[s]["group"] == "wing"]
        for w, key in (("odommo-19-for-climate-movement", "Climate Movement"), ("odommo-19-pathagar", "Pathagar")):
            if key in e["desc"] and reg[w] not in e["wings"]:
                e["wings"].append(reg[w])
        e["ext"] = [(reg[s], r) for s, r in e["partners"] if reg[s]["group"] != "wing"]
        e["programmes"] = []
        e["search"] = " ".join([e["title"], e["bn"] or "", e["place"], e["desc"], " ".join(reg[s]["name"] for s, _ in e["partners"]), str(e["year"])]).lower().replace('"', "")
        e["cover"] = e["photos"][0] if e["photos"] else None

    # programmes
    progs = []
    for p in C.PROGRAMMES:
        p = dict(p)
        evs = [by_i[i] for i in p["ids"] if i in by_i]
        for e in evs:
            e["programmes"].append(p)
        p["events"] = evs
        p["years"] = year_span([e["year"] for e in evs])
        p["short"] = first_sentence(p["summary"], 150)
        seen, photos = [], []
        for e in evs:
            for ph in e["photos"]:
                if ph["file"] not in {x["file"] for x in photos} and not any(same_photo(ph["file"], k) for k in seen):
                    seen.append(ph["file"]); photos.append(ph)
        if p["cover"] not in META:
            process_photo(p["cover"])
        if p["cover"] not in {x["file"] for x in photos}:
            photos.insert(0, {"file": p["cover"], "alt": p["title"]})
        else:
            photos.sort(key=lambda x: x["file"] != p["cover"])
        p["photos"] = photos
        cnt = Counter(s for e in evs for s, _ in e["partners"] if reg[s]["group"] not in ("wing", "person"))
        p["partner_objs"] = sorted((reg[s] for s in cnt), key=lambda x: (-(x["logo"] is not None), -cnt[x["slug"]], x["name"]))
        progs.append(p)
    prog_by_slug = {p["slug"]: p for p in progs}

    # sectors
    sectors = OrderedDict()
    cnt = Counter(e["sector"] for e in events)
    for code, (name, slug, color) in SECTORS.items():
        sectors[code] = {"code": code, "name": name, "slug": slug, "color": color, "count": cnt[code],
                         "short": C.SECTOR_TEXT[code] if len(C.SECTOR_TEXT[code]) < 140 else first_sentence(C.SECTOR_TEXT[code], 130),
                         "text": C.SECTOR_TEXT[code], "cover": SECTOR_COVERS[code]}
    smax = max(s["count"] for s in sectors.values())

    # years
    years = []
    allyears = sorted(set(e["year"] for e in events))
    for y in allyears:
        evs = [e for e in events if e["year"] == y]
        top = sorted([e for e in evs if e["photos"] and e["sector"] not in ("ORG",)], key=score, reverse=True)[:6]
        top = sorted(top, key=lambda e: evs.index(e))
        mix = Counter(e["sector"] for e in evs).most_common()
        theme, lead = YEAR_TEXT[y]
        cover = YEAR_COVERS.get(y) or (top[0]["photos"][0]["file"] if top else "od-y2018-street-school.jpg")
        years.append({"year": y, "count": len(evs), "events": evs, "top": top, "mix": mix, "mixmax": mix[0][1], "theme": theme, "lead": lead,
                      "cover": cover, "prev": y - 1 if y - 1 in allyears else None, "next": y + 1 if y + 1 in allyears else None})
    ymax = max(y["count"] for y in years)

    # gallery: only real photos of people, best first, no duplicates
    gal, gkept = [], []
    for e in reversed(events):
        for p in e["photos"]:
            f = p["file"]
            if not is_people_photo(p) or rating(f) < 5 or any(same_photo(f, k) for k in gkept):
                continue
            gkept.append(f)
            gal.append({"file": f, "alt": p["alt"], "title": e["title"], "date": e["date"], "slug": e["slug"], "y": e["year"], "s": e["sector"], "score": rating(f)})
    gal.sort(key=lambda g: (-g["score"], -g["y"]))
    ribbon = [g for g in gal if g["score"] >= 6]
    ribbon1, ribbon2 = ribbon[0::2][:14], ribbon[1::2][:14]

    # photos to process (everything referenced by name)
    needed = {f for f, *_ in C.PRESS} | set(C.HERO) | set(ABOUT_MOSAIC) | set(SECTOR_COVERS.values()) | {p["cover"] for p in progs} | {y["cover"] for y in years}
    needed |= set(REEL_A + REEL_B + REEL_C) | set(BANNERS.values())
    for e in events:
        needed |= {p["file"] for p in e["photos"]}
    for n in sorted(needed):
        if n not in META:
            process_photo(n)
    os.makedirs(os.path.join(OUT_IMG, "people"), exist_ok=True)
    people_src = "/home/user/sharifweb/sharifulislam.me/public/img/portrait-formal.jpg"
    if os.path.exists(people_src) and not os.path.exists(os.path.join(OUT_IMG, "people", "shariful-islam.jpg")):
        im = ImageOps.exif_transpose(Image.open(people_src)).convert("RGB"); im.thumbnail((600, 600)); im.save(os.path.join(OUT_IMG, "people", "shariful-islam.jpg"), quality=86)
    # social preview image
    og = Image.open(find_photo(BANNERS["og"])).convert("RGB")
    og = ImageOps.fit(og, (1200, 630), centering=(0.5, 0.4)); og.save(os.path.join(OUT_IMG, "og.jpg"), quality=84)

    # logos
    os.makedirs(os.path.join(ROOT, "assets", "logos"), exist_ok=True)
    for p in reg.values():
        if p["logo"]:
            p["logo"] = os.path.splitext(p["logo"])[0] + ".webp" if process_logo(p["logo"]) else None

    # static
    for sub, f in (("css", "site.css"), ("js", "site.js")):
        os.makedirs(os.path.join(ROOT, "assets", sub), exist_ok=True)
        shutil.copy(os.path.join(HERE, "static", f), os.path.join(ROOT, "assets", sub, f))

    with_logo = sorted([p for p in used.values() if p["logo"]], key=lambda p: (-len(p["events"]), p["name"]))
    top_partners = [p for n in C.TOP_PARTNERS for p in used.values() if p["name"] == n and p["logo"]]
    half = (len(with_logo) + 1) // 2
    strip1, strip2 = with_logo[:half], with_logo[half:]

    env = Environment(loader=FileSystemLoader(os.path.join(HERE, "templates")), autoescape=select_autoescape(["html"]),
                      trim_blocks=True, lstrip_blocks=True)
    env.globals["pic"] = pic
    site = dict(C.ORG); site["tagline"] = ("Odommo '19 Youth Foundation (অদম্য উনিশ) is a youth-led foundation from Mymensingh, Bangladesh: "
                                           "300+ young volunteers in 7 districts working on climate action, reading, health and youth leadership since 2018.")
    base = {"site": site, "nav": NAV, "icons": ICONS, "v": V, "year": datetime.date.today().year, "sectors": sectors,
            "groups": GROUP_NAMES, "partners": reg}
    written = []

    def write(path, tpl, **kw):
        depth = path.count("/")
        ctx = dict(base); ctx.update(kw); ctx["R"] = "../" * depth
        html = env.get_template(tpl).render(**ctx)
        html = re.sub(r"\n\s*\n+", "\n", html)
        full = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, "w", encoding="utf-8").write(html)
        written.append(path)

    def cap(n, alt=None):
        return {"file": n, "alt": alt or HERO_CAPS.get(n, "Odommo '19 volunteers in action"), "cap": HERO_CAPS.get(n, "")}

    # home
    highlights = []
    for y in reversed(years):
        c = [e for e in y["events"] if e["cover"] and e["sector"] not in ("ORG",)]
        c.sort(key=lambda e: (-rating(e["cover"]["file"]), -score(e)))
        highlights += c[:2]
    highlights = highlights[:12]
    latest = sorted([e for e in events if e["year"] == 2026 and e["cover"]], key=score, reverse=True)[:6]
    latest = sorted(latest, key=lambda e: events.index(e), reverse=True)
    write("index.html", "index.html", title=site["name"], active="index.html", reels=[[cap(f) for f in r] for r in (REEL_A, REEL_B, REEL_C)],
          banners=BANNERS, stats=C.STATS, mission=C.MISSION, vision=C.VISION, about_photos=[cap(m) for m in MOSAIC],
          top=[prog_by_slug[s] for s in C.TOP_PROGRAMMES], strip1=strip1, strip2=strip2, top_partners=top_partners,
          awards=C.AWARDS[:6], press=C.PRESS[:6], partner_count=len(used), years=years, latest=latest, highlights=highlights,
          ribbon1=ribbon1, ribbon2=ribbon2, total=len(events), desc=site["tagline"], og=None)
    # about
    reg_slug = by_i[121]["slug"]
    leaders = [dict(l, initials=initials(l["name"])) for l in C.LEADERS]
    growth = []
    for y, h, sl, pho, t in C.GROWTH:
        e = by_slug[sl]
        f = pho or (e["cover"]["file"] if e["cover"] else None)
        if f and f not in META:
            process_photo(f)
        growth.append(dict(year=y, head=h, e=e, photo=f, text=t))
    write("about.html", "about.html", title="About Odommo '19", active="about.html", mosaic=[cap(m) for m in ABOUT_MOSAIC],
          mission=C.MISSION, vision=C.VISION, values=C.VALUES, approach=C.APPROACH, focus=C.FOCUS, story=C.STORY,
          milestones=C.MILESTONES, growth=growth, leaders=leaders, wings=C.WINGS, reg_slug=reg_slug, banner=BANNERS["about"],
          desc="The story, mission, vision, values and leadership of Odommo '19 Youth Foundation.")
    # programmes
    write("programmes.html", "programmes.html", title="Programmes", active="programmes.html", programmes=progs, banner=BANNERS["programmes"],
          desc="Odommo '19's flagship programmes: Zero Plastic Movement, Pathagar and Mobile Library, Book Exchange Festival, menstrual health and more.")
    for p in progs:
        write(f"programmes/{p['slug']}.html", "programme.html", title=p["title"], active="programmes.html", p=p, og=f"assets/img/960/{stem(p['cover'])}.webp",
              desc=p["short"])
    # focus areas
    write("work.html", "work.html", title="Focus areas", active="work.html", smax=smax, banner=BANNERS["work"],
          desc="Odommo '19's areas of work: climate, education and reading, health and SRHR, humanitarian relief, youth leadership, civic awareness.")
    for code, s in sectors.items():
        evs = [e for e in events if e["sector"] == code]
        blocks = [(y, [e for e in evs if e["year"] == y]) for y in sorted({e["year"] for e in evs}, reverse=True)]
        write(f"work/{s['slug']}.html", "list.html", title=s["name"], active="work.html", h_title=s["name"], h_lead=s["text"],
              crumbs=[("work.html", "Focus areas"), (None, s["name"])], h_img=s["cover"], h_bn=None, events=evs, blocks=blocks,
              group_by_year=True, show_filters=False, intro=None, outro=None, desc=s["text"])
    # timeline + years
    write("timeline.html", "timeline.html", title="Our journey", active="timeline.html", years=years, ymax=ymax, banner=BANNERS["timeline"],
          desc="Odommo '19 year by year, 2018 to 2026, with every event linked to its original post.")
    for y in years:
        write(f"years/{y['year']}.html", "year.html", title=f"{y['year']}: {y['theme']}", active="timeline.html", y=y, years=years,
              og=f"assets/img/960/{stem(y['cover'])}.webp", desc=y["lead"])
    # all events
    blocks = [(y["year"], y["events"]) for y in reversed(years)]
    write("events.html", "list.html", title="All events", active="timeline.html", h_title="All events", h_bn=None,
          h_lead="Every documented event, project, milestone and recognition, newest first. Search, or filter by area and year.",
          crumbs=[("timeline.html", "Our journey"), (None, "All events")], h_img=BANNERS["events"], events=events, blocks=blocks,
          group_by_year=True, show_filters=True, year_chips=[y["year"] for y in reversed(years)], intro=None, outro=None,
          desc="Search every documented Odommo '19 event from 2018 to 2026.")
    # event pages
    for k, e in enumerate(events):
        prev = events[k - 1] if k > 0 else None
        nxt = events[k + 1] if k + 1 < len(events) else None
        related = sorted([x for x in events if x["year"] == e["year"] and x is not e and x["photos"]], key=score, reverse=True)[:3]
        write(f"events/{e['slug']}.html", "event.html", title=e["title"], active="timeline.html", e=e, prev=prev, next=nxt, related=related,
              og=(f"assets/img/960/{stem(e['photos'][0]['file'])}.webp" if e["photos"] else "assets/img/og.jpg"), desc=e["teaser"])
    # partners
    order = ["intl", "national", "gov", "edu", "local", "media", "person"]
    grouped = [(g, sorted([p for p in used.values() if p["group"] == g], key=lambda p: (-len(p["events"]), p["name"]))) for g in order]
    grouped = [(g, items) for g, items in grouped if items]
    write("partners.html", "partners.html", title="Partners", active="partners.html", grouped=grouped, key=with_logo, partner_count=len(used),
          strip1=strip1, strip2=strip2, banner=BANNERS["partners"],
          desc=f"{len(used)} organisations that have worked with Odommo '19, from UN agencies and international NGOs to local libraries.")
    for p in used.values():
        write(f"partners/{p['slug']}.html", "partner.html", title=p["name"], active="partners.html", p=p,
              desc=f"{p['name']} and Odommo '19: working together since {str(p['years'])[:4]}.")
    # impact
    recs = [e for e in events if e["sector"] == "REC"][::-1]
    write("impact.html", "impact.html", title="Impact and awards", active="impact.html", impact=C.IMPACT, years=years, ymax=ymax, smax=smax,
          awards=C.AWARDS, recs=recs, banner=BANNERS["impact"], desc="Verified impact numbers, awards and recognition of Odommo '19 Youth Foundation.")
    write("press.html", "press.html", title="In the news", active="press.html", press=C.PRESS, banner=BANNERS["press"],
          desc="Newspaper coverage of Odommo '19 Youth Foundation.")
    write("gallery.html", "gallery.html", title="Gallery", active="gallery.html", photos=gal, year_list=[y["year"] for y in reversed(years)],
          banner=BANNERS["gallery"], desc="Photos from Odommo '19 programmes, 2018 to 2026.")
    write("contact.html", "contact.html", title="Get involved", active="contact.html", banner=BANNERS["contact"],
          desc="Volunteer with, partner with or contact Odommo '19 Youth Foundation.")
    write("404.html", "404.html", title="Page not found", active="")

    # search index (loaded only when the search box opens)
    idx = []
    for e in events:
        idx.append({"t": e["title"], "u": f"events/{e['slug']}.html", "k": "Event", "m": f"{e['date']}" + (f", {e['place_short']}" if e["place_short"] else ""),
                    "x": (e["search"][:600])})
    for p in progs:
        idx.append({"t": p["title"], "u": f"programmes/{p['slug']}.html", "k": "Programme", "m": p["years"], "x": (p["summary"] + " " + (p.get("bn") or "")).lower()[:400]})
    for p in used.values():
        idx.append({"t": p["name"], "u": f"partners/{p['slug']}.html", "k": "Partner", "m": GROUP_NAMES[p["group"]], "x": ""})
    for y in years:
        idx.append({"t": f"{y['year']}: {y['theme']}", "u": f"years/{y['year']}.html", "k": "Year", "m": "", "x": y["lead"].lower()})
    for s in sectors.values():
        idx.append({"t": s["name"], "u": f"work/{s['slug']}.html", "k": "Focus area", "m": "", "x": s["text"].lower()[:300]})
    for u, t in (("about.html", "About us"), ("impact.html", "Impact and awards"), ("press.html", "In the news"), ("gallery.html", "Gallery"),
                 ("partners.html", "Partners"), ("contact.html", "Get involved: volunteer, partner, support"), ("events.html", "All events"),
                 ("timeline.html", "Our journey, year by year")):
        idx.append({"t": t, "u": u, "k": "Page", "m": "", "x": ""})
    os.makedirs(os.path.join(ROOT, "assets", "data"), exist_ok=True)
    json.dump(idx, open(os.path.join(ROOT, "assets", "data", "search.json"), "w"), ensure_ascii=False, separators=(",", ":"))

    # sitemap + data export + logo report
    open(os.path.join(ROOT, "sitemap.txt"), "w").write("\n".join(written) + "\n")
    export = [{k: e[k] for k in ("slug", "year", "date", "title", "bn", "sector", "kind", "place", "desc", "nums", "link")} |
              {"partners": [reg[s]["name"] for s, _ in e["partners"]], "photos": [p["file"] for p in e["photos"]]} for e in events]
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    json.dump(export, open(os.path.join(ROOT, "data", "events.json"), "w"), ensure_ascii=False, indent=1)
    missing = sorted([p for p in used.values() if not p["logo"] and p["group"] != "person"], key=lambda p: (-len(p["events"]), p["name"]))
    with open(os.path.join(ROOT, "LOGOS-NEEDED.md"), "w") as f:
        f.write("# Partner logos still needed\n\nDrop a square PNG named as shown into `src/logos/`, add the file name to the partner's line in "
                "`src/partners.py`, and run `python3 src/build.py`. Until then the site shows a lettered badge.\n\n")
        f.write("| Partner | Group | Suggested file name |\n|---|---|---|\n")
        for p in missing:
            f.write(f"| {p['name']} | {GROUP_NAMES[p['group']]} | {p['slug']}.png |\n")
    print(f"{len(written)} pages, {len(events)} events, {len(used)} partners ({len(with_logo)} with logos, {len(missing)} missing), "
          f"{len(META)} photos, {len(gal)} in gallery, {len(progs)} programmes")


if __name__ == "__main__":
    main()
