#!/usr/bin/env python3
"""Build the Odommo '19 static website into the repository root.

    python3 src/build.py            # from the repository root

Inputs: the portfolio catalogue (see data.py), photos, partner logos, src/templates, src/static.
Output: index.html, about.html, ..., events/*.html, years/*.html, programmes/*.html, work/*.html, partners/*.html, assets/.
Plain HTML with relative links: works on GitHub Pages, Vercel, Netlify or any static host, at a domain root or a sub-path.
"""
import hashlib, json, os, re, shutil, sys, datetime
from collections import Counter, OrderedDict
from jinja2 import Environment, FileSystemLoader, select_autoescape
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
PALETTE = ["#001455", "#2176FA", "#3D7A1E", "#14A3A3", "#7A5CC8", "#D9487D", "#E8962E", "#0a6e8a"]


# ---------------------------------------------------------------- images
def find_photo(name):
    for d in PHOTO_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    raise SystemExit(f"Photo not found: {name}")


def process_photo(name):
    src = find_photo(name)
    ph, th = os.path.join(OUT_IMG, "ph", name), os.path.join(OUT_IMG, "th", name)
    if os.path.exists(ph) and os.path.exists(th) and os.path.getmtime(ph) >= os.path.getmtime(src):
        return
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    big = im.copy(); big.thumbnail((1800, 1800), Image.LANCZOS)
    big.save(ph, "JPEG", quality=84, optimize=True, progressive=True)
    sm = im.copy(); sm.thumbnail((760, 760), Image.LANCZOS)
    sm.save(th, "JPEG", quality=78, optimize=True, progressive=True)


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
    for sl, items in getattr(C, "EVENT_PHOTOS", {}).items():
        if sl in by_slug:
            e = by_slug[sl]
            e["photos"] = [{"file": f, "alt": c} for f, c in items] + [p for p in e["photos"] if p["file"] not in {f for f, _ in items}]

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
        seen, photos = set(), []
        for e in evs:
            for ph in e["photos"]:
                if ph["file"] not in seen:
                    seen.add(ph["file"]); photos.append(ph)
        if p["cover"] not in seen:
            photos.insert(0, {"file": p["cover"], "alt": p["title"]})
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
        cover = YEAR_COVERS.get(y) or (top[0]["photos"][0]["file"] if top else evs[0]["photos"][0]["file"] if evs[0]["photos"] else "od-y2018-street-school.jpg")
        years.append({"year": y, "count": len(evs), "events": evs, "top": top, "mix": mix, "mixmax": mix[0][1], "theme": theme, "lead": lead,
                      "cover": cover, "prev": y - 1 if y - 1 in allyears else None, "next": y + 1 if y + 1 in allyears else None})
    ymax = max(y["count"] for y in years)

    # photos to process
    needed = {f for f, *_ in C.PRESS} | set(C.HERO) | set(MOSAIC) | set(ABOUT_MOSAIC) | set(SECTOR_COVERS.values()) | {p["cover"] for p in progs} | {y["cover"] for y in years}
    needed |= {"pw-04-crowd.jpg", "od-mobile-library.jpg", "od-y2025-jamalpur-schools.jpg", "pw-03-gold-market.jpg", "pw-24-exhibition.jpg",
               "pw-10-street-drama.jpg", "pw-23-training-dec2025.jpg", "od-y2018-street-school.jpg"}
    for e in events:
        needed |= {p["file"] for p in e["photos"]}
    for d in ("ph", "th"):
        os.makedirs(os.path.join(OUT_IMG, d), exist_ok=True)
    for n in sorted(needed):
        process_photo(n)
    os.makedirs(os.path.join(OUT_IMG, "people"), exist_ok=True)
    people_src = "/home/user/sharifweb/sharifulislam.me/public/img/portrait-formal.jpg"
    if os.path.exists(people_src):
        im = ImageOps.exif_transpose(Image.open(people_src)).convert("RGB"); im.thumbnail((600, 600)); im.save(os.path.join(OUT_IMG, "people", "shariful-islam.jpg"), quality=86)
    # og image
    og = Image.open(os.path.join(OUT_IMG, "ph", C.HERO[0])).convert("RGB")
    og = ImageOps.fit(og, (1200, 630)); og.save(os.path.join(OUT_IMG, "og.jpg"), quality=82)

    # logos
    os.makedirs(os.path.join(ROOT, "assets", "logos"), exist_ok=True)
    for p in reg.values():
        if p["logo"]:
            p["logo"] = os.path.splitext(p["logo"])[0] + ".webp" if process_logo(p["logo"]) else None

    # static
    for sub, f in (("css", "site.css"), ("js", "site.js")):
        os.makedirs(os.path.join(ROOT, "assets", sub), exist_ok=True)
        shutil.copy(os.path.join(HERE, "static", f), os.path.join(ROOT, "assets", sub, f))

    # logo strips: with real logos first (most activities first), then key organisations shown as lettered badges
    with_logo = sorted([p for p in used.values() if p["logo"]], key=lambda p: (-len(p["events"]), p["name"]))
    no_logo = sorted([p for p in used.values() if not p["logo"] and p["group"] in ("intl", "national", "gov")], key=lambda p: (-len(p["events"]), p["name"]))
    half = (len(with_logo) + 1) // 2
    # only real logos in the scrolling strips (lettered badges looked unfinished)
    top_partners = [p for n in C.TOP_PARTNERS for p in used.values() if p['name'] == n and p['logo']]
    strip1 = with_logo[:half]
    strip2 = with_logo[half:]

    env = Environment(loader=FileSystemLoader(os.path.join(HERE, "templates")), autoescape=select_autoescape(["html"]),
                      trim_blocks=True, lstrip_blocks=True)
    site = dict(C.ORG); site["tagline"] = ("Odommo '19 Youth Foundation (অদম্য উনিশ) is a youth-led foundation from Gafargaon, Mymensingh: "
                                           "300+ volunteers in 7 districts working on climate action, reading, health and youth leadership since 2018.")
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

    def ph(n, alt=""):
        return {"file": n, "alt": alt or HERO_CAPS.get(n, ""), "cap": HERO_CAPS.get(n, "")}

    # home
    latest = sorted([e for e in events if e["year"] == 2026 and e["photos"]], key=score, reverse=True)[:6]
    latest = sorted(latest, key=lambda e: events.index(e), reverse=True)
    write("index.html", "index.html", title=site["name"], active="index.html", hero=[ph(h) for h in C.HERO], stats=C.STATS,
          mission=C.MISSION, vision=C.VISION, mosaic=[ph(m, "Odommo '19 in action") for m in MOSAIC],
          top=[prog_by_slug[s] for s in C.TOP_PROGRAMMES], strip1=strip1, strip2=strip2, ticker=with_logo, top_partners=top_partners, awards=C.AWARDS[:6], press=C.PRESS[:3], partner_count=len(used),
          years=years, latest=latest, total=len(events), desc=site["tagline"])
    # about
    reg_slug = by_i[121]["slug"]
    leaders = [dict(l, initials=initials(l["name"])) for l in C.LEADERS]
    growth = [dict(year=y, head=h, e=by_slug[sl], photo=(pho or (by_slug[sl]["photos"][0]["file"] if by_slug[sl]["photos"] else None)), text=t) for y, h, sl, pho, t in C.GROWTH]
    write("about.html", "about.html", title="About Odommo '19", active="about.html", mosaic=[ph(m, "Odommo '19, early years") for m in ABOUT_MOSAIC],
          mission=C.MISSION, vision=C.VISION, values=C.VALUES, approach=C.APPROACH, focus=C.FOCUS, story=C.STORY,
          milestones=C.MILESTONES, growth=growth, leaders=leaders, wings=C.WINGS, reg_slug=reg_slug,
          desc="The story, mission, vision, values and leadership of Odommo '19 Youth Foundation.")
    # programmes
    write("programmes.html", "programmes.html", title="Programmes", active="programmes.html", programmes=progs,
          desc="Odommo '19's flagship programmes: Zero Plastic Movement, Pathagar and Mobile Library, Book Exchange Festival, menstrual health and more.")
    for p in progs:
        write(f"programmes/{p['slug']}.html", "programme.html", title=p["title"], active="programmes.html", p=p, og=f"assets/img/ph/{p['cover']}",
              desc=p["short"])
    # focus areas
    write("work.html", "work.html", title="Focus areas", active="work.html", smax=smax,
          desc="Odommo '19's areas of work: climate, education and reading, health and SRHR, humanitarian relief, youth leadership, civic awareness.")
    for code, s in sectors.items():
        evs = [e for e in events if e["sector"] == code]
        blocks = [(y, [e for e in evs if e["year"] == y]) for y in sorted({e["year"] for e in evs}, reverse=True)]
        write(f"work/{s['slug']}.html", "list.html", title=s["name"], active="work.html", h_title=s["name"], h_lead=s["text"],
              crumbs=[("work.html", "Focus areas"), (None, s["name"])], h_img=s["cover"], h_bn=None, events=evs, blocks=blocks,
              group_by_year=True, show_filters=False, intro=None, outro=None, desc=s["text"])
    # timeline + years
    write("timeline.html", "timeline.html", title="Year by year", active="timeline.html", years=years, ymax=ymax,
          desc="Odommo '19 year by year, 2018 to 2026, with every event linked to its original post.")
    for y in years:
        write(f"years/{y['year']}.html", "year.html", title=f"{y['year']}: {y['theme']}", active="timeline.html", y=y, years=years,
              og=f"assets/img/ph/{y['cover']}", desc=y["lead"])
    # all events
    blocks = [(y["year"], y["events"]) for y in reversed(years)]
    write("events.html", "list.html", title="All events", active="timeline.html", h_title="All events", h_bn=None,
          h_lead=f"All {len(events)} documented events, projects, milestones and recognitions, newest first. Search or filter by area and year.",
          crumbs=[("timeline.html", "Year by year"), (None, "All events")], h_img="pw-12-human-chain.jpg", events=events, blocks=blocks,
          group_by_year=True, show_filters=True, year_chips=[y["year"] for y in reversed(years)], intro=None, outro=None,
          desc="Search every documented Odommo '19 event from 2018 to 2026.")
    # event pages
    for k, e in enumerate(events):
        prev = events[k - 1] if k > 0 else None
        nxt = events[k + 1] if k + 1 < len(events) else None
        related = sorted([x for x in events if x["year"] == e["year"] and x is not e and x["photos"]], key=score, reverse=True)[:3]
        write(f"events/{e['slug']}.html", "event.html", title=e["title"], active="timeline.html", e=e, prev=prev, next=nxt, related=related,
              og=(f"assets/img/ph/{e['photos'][0]['file']}" if e["photos"] else "assets/img/og.jpg"), desc=e["teaser"])
    # partners
    order = ["intl", "national", "gov", "edu", "local", "media", "person"]
    grouped = [(g, sorted([p for p in used.values() if p["group"] == g], key=lambda p: (-len(p["events"]), p["name"]))) for g in order]
    grouped = [(g, items) for g, items in grouped if items]
    key = with_logo
    write("partners.html", "partners.html", title="Partners", active="partners.html", grouped=grouped, key=key, partner_count=len(used),
          desc=f"{len(used)} organisations that have worked with Odommo '19, from UN agencies and international NGOs to local libraries.")
    for p in used.values():
        write(f"partners/{p['slug']}.html", "partner.html", title=p["name"], active="partners.html", p=p,
              desc=f"{p['name']} and Odommo '19: {len(p['events'])} activities together ({p['years']}).")
    # impact
    recs = [e for e in events if e["sector"] == "REC"][::-1]
    write("impact.html", "impact.html", title="Impact and awards", active="impact.html", impact=C.IMPACT, years=years, ymax=ymax, smax=smax,
          awards=C.AWARDS, recs=recs, desc="Verified impact numbers, awards and recognition of Odommo '19 Youth Foundation.")
    # gallery
    gal, seen = [], set()
    for e in reversed(events):
        for p in e["photos"]:
            if p["file"] in seen or not is_people_photo(p):
                continue
            seen.add(p["file"])
            gal.append({"file": p["file"], "alt": p["alt"], "title": e["title"], "date": e["date"], "slug": e["slug"], "y": e["year"], "s": e["sector"]})
    write("press.html", "press.html", title="In the news", active="press.html", press=C.PRESS,
          desc="Newspaper coverage of Odommo '19 Youth Foundation.")
    write("gallery.html", "gallery.html", title="Gallery", active="gallery.html", photos=gal, year_list=[y["year"] for y in reversed(years)],
          desc="Photos from Odommo '19 programmes, 2018 to 2026.")
    write("contact.html", "contact.html", title="Get involved", active="contact.html",
          desc="Volunteer with, partner with or contact Odommo '19 Youth Foundation.")
    write("404.html", "404.html", title="Page not found", active="")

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
        f.write("| Partner | Group | Activities | Suggested file name |\n|---|---|---|---|\n")
        for p in missing:
            f.write(f"| {p['name']} | {GROUP_NAMES[p['group']]} | {len(p['events'])} | {p['slug']}.png |\n")
    print(f"{len(written)} pages, {len(events)} events, {len(used)} partners ({len(with_logo)} with logos, {len(missing)} missing), "
          f"{len(needed)} photos, {len(progs)} programmes")


if __name__ == "__main__":
    main()
