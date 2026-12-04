"""Load the Odommo '19 event catalogue (portfolio v4 YAML), apply the public-website rules and return clean records.

Public-website rules (from shaRif):
- verified numbers only; the "100,000" figure is a goal, never a result
- no fundraising or prize money amounts (BDT) on the public site
- the name Bangabandhu / Mujib does not appear anywhere
- committee elections and recruitment drives are internal and are left out
- Md. Shariful Islam = Co-founder and Chairman; earlier committee lists are not repeated here
"""
import glob, json, os, re
import yaml
from partners import P, ROLE_MAP

SRC = "/mnt/project-files/odommo-portfolio/build"
FB_JSON = "/mnt/project-files/odommo/facebook/posts-dated-all.json"
PHOTO_CSV = os.path.join(SRC, "photos-for-events.csv")

SECTORS = {
    "CLI": ("Climate and Environment", "climate", "#2E8B57"),
    "EDU": ("Education and Reading", "education", "#2176FA"),
    "HEA": ("Health and SRHR", "health", "#D9487D"),
    "HUM": ("Humanitarian Relief", "relief", "#E8962E"),
    "YLC": ("Youth Leadership", "leadership", "#14A3A3"),
    "CIV": ("Civic Awareness and Culture", "civic", "#7A5CC8"),
    "ORG": ("Milestones", "milestones", "#001455"),
    "REC": ("Recognition", "recognition", "#B8860B"),
}
KINDS = {"event": "Event", "project": "Project", "milestone": "Milestone", "recognition": "Recognition"}

# index in the YAML catalogue -> reason (kept out of the public site)
EXCLUDE = {
    1: "committee election", 16: "committee election", 19: "personal essay prize, not an Odommo programme",
    36: "recruitment", 37: "committee", 38: "excluded by rule (name)", 59: "recruitment", 61: "committee",
    89: "individual honour of a former member", 112: "committee", 128: "recruitment",
}

# index -> dict of replacements
OVR = {
    31: {"desc": "A workshop for the school's girls on online safety and careers, opened by headmaster Rahima Khatun. Trainers Md. Ariful Islam "
                  "and Md. Mahin Mia (Nirbhoy Foundation) led the sessions with the Odommo team, including Director Md. Tayab Mridha and "
                  "Chairman Md. Shariful Islam."},
    40: {"desc": "Chief guest UNO Tajul Islam announced the launch of Odommo's sanitary pad project (later the Pad Bank; a 2021 post "
                  "dates the launch to 4 Oct 2020). Ten local organisations were honoured, 17 Odommo volunteers received awards, six "
                  "essay winners got prizes and Ataur Rahman Mintu was named 'Friend of Odommo'. The programme was hosted by co-founder "
                  "Md. Shariful Islam. Second anniversary review: 30+ events in two years."},
    76: {"desc": "An article on co-founder Md. Tayab Mridha under 'Youth Leadership for Challenging Social Stereotype'; only 25 young "
                  "people nationwide across 5 categories were featured."},
    99: {"desc": "Organised by Odommo '19 for Climate Movement and Udayan Torun Sangha Shankhchura, with support from Fridays for Future "
                  "Bangladesh and Brighters Dhaka, under the demand 'End Fossil Finance'. A print report counted 100+ young people who "
                  "marched and held a rally; speakers included director Tayab Mridha and Udayan Torun Sangha president Mofizul Haque Shakil."},
    113: {"desc": "An Odommo delegation visited both academies to present the mobile library and met Shishu Academy Director General "
                   "Anjir Liton, writer and Bangla Academy editor Moni Haider, and writer Pias Majid, arranged by Masum Munawar."},
    0: {"desc": "On 4 October 2018, three classmates preparing for the SSC examination of 2019, Muhtasim Fuad, MD Tayab Mridha and Md. Shariful Islam, sat in a circle on the field of "
                 "Gafargaon Islamia Govt. High School, chose the name Odommo '19 and formed a non-political, voluntary youth "
                 "organisation. Odommo (অদম্য) means indomitable; '19 is their SSC batch. They started with pocket money and the motto "
                 "\"Our Pleasure To Help You\". Membership forms were printed and handed out after school, and the first public post "
                 "invited students of any school to join (10 Oct 2018).",
        "nums": ["3 | co-founders", "15 to 16 | founders' age"]},
    44: {"desc": "About 400 used warm garments were handed to Utsorgo Foundation (Mymensingh district unit) for its 'Ushnotar Sporsho "
                  "Season 04' distribution across several districts, with co-founder Md. Shariful Islam and members of the committee present."},
    47: {"desc": "Odommo served as charity partner of the 'Fire Dekhi Ekattor' quiz on the Liberation War, organised by the Bangladesh "
                  "Skill Development Olympiad with BASHU Bangladesh and Admission Assistant."},
    72: {"desc": "An online quiz on the Liberation War for students from class 5 to graduate level (postponed from 2021): 52 questions "
                  "in 21 minutes, with participants from several districts. Featured by Youth Opportunities Bangla."},
    73: {"desc": "A rally for child rights on National Children's Day (17 March) at Jamtola Mor, Gafargaon, closed by the Upazila Nirbahi Officer."},
    100: {"t": "Book Fair 2023, Shankhchura"},
    111: {"t": "Members recognised: UNDP summit, VSO award top 20, national press",
          "desc": "Director Tayab Mridha attended the UNDP Movers Changemakers Summit 2023 in Barishal, was featured in Samakal "
                  "(Aug 2023) and was named among the top 20 of 1,500 applicants for the National Volunteer Award 2023 by VSO "
                  "Bangladesh. Members joined a Research Initiatives Bangladesh event on youth, environment and gender, and Md Arif "
                  "joined Global Platform Bangladesh's 16 Days of Activism.",
          "nums": ["Top 20 of 1,500 | VSO National Volunteer Award"]},
    114: {"desc": "Members of the education team joined a two-day Let's Read programme marking Victory Day, translating children's "
                   "books from English into Bangla for the free Let's Read digital library."},
    116: {"desc": "From 2 February 2024 the organisation runs all its work under the name Odommo '19 Youth Foundation, with an updated "
                   "logo. Its story also ran on the 'Alokdia' page of Protidiner Bangladesh."},
    121: {"partners": "Department of Youth Development"},
    138: {"desc": "Plan International Bangladesh's Country Director Kabita Bose handed the Equality Award 2024 to Executive Director "
                   "Tayab Mridha at the Youth Conclave 2025, recognising Odommo's work for girls' rights and menstrual health.",
          "nums": ["Winner | Equality Award 2024"]},
    144: {"nums": ["3rd | nationally", "Mobile Library | awarded initiative"]},
}

# photos kept off the public site: posters showing personal phone numbers or fundraising amounts
EXCLUDE_PHOTOS = {"2022-01-07_post-tN9hFKBzTSwl_img-1.jpg", "2022-12-19_post-7AsASS65Vjdl_img-1.jpg", "2022-06-25_post-RRhRR4MWRDMl_img-1.jpg",
                  "2020-11-08_post-KS2EQqd7HFol_img-1.jpg", "2021-02-04_post-242267109781_img-1.jpg", "2021-02-20_post-151792785495_img-1.jpg",
                  "2021-07-05_post-088374191836_img-1.jpg",
                  "2022-02-22_post-813751952630_img-1.jpg", "2023-03-20_post-569967973554_img-2.jpg"}

# words never allowed on the public site
BANNED = re.compile(r"bangabandhu|mujib|100,000|one hundred thousand|lakh|BDT", re.I)


def slugify(s):
    s = s.lower().replace("'", "")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:60].rstrip("-")


def load_fb():
    return json.load(open(FB_JSON, encoding="utf-8")) if os.path.exists(FB_JSON) else []


def resolve_link(l, fb):
    if not l:
        return None
    l = str(l).strip()
    if l.startswith("http"):
        return l
    if l.startswith("pfbid"):
        return f"https://www.facebook.com/odommo.19/posts/{l}"
    if l.isdigit():
        for x in fb:
            if x.get("link", "").rstrip("/").endswith(l) or f"fbid={l}" in x.get("link", ""):
                return x["link"]
        return f"https://www.facebook.com/odommo.19/posts/{l}"
    return l


def strip_money(text):
    """Drop sentences that carry BDT amounts (fundraising and prize money stay off the public site)."""
    parts = re.split(r"(?<=[.!?])\s+", text)
    keep = [p for p in parts if "BDT" not in p]
    return " ".join(keep)


# ---------------------------------------------------------------- partners
ALIAS = {}
REG = {}
for name, grp, logo, url, aliases in P:
    slug = slugify(name)
    REG[slug] = {"name": name, "slug": slug, "group": grp, "logo": logo, "url": url, "events": []}
    for a in aliases + [name]:
        ALIAS[a.lower()] = slug


def parse_partners(s):
    out = []
    if not s:
        return out
    for raw in re.split(r";\s*", s):
        raw = raw.strip()
        if not raw:
            continue
        if raw.startswith("Babui, Oitijjhya"):
            for n in ["Babui", "Oitijjhya", "Chhinnopotro", "Prokriti Prokashoni"]:
                out.append((ALIAS[n.lower()], "publisher"))
            continue
        role = None
        key = raw.lower()
        if key not in ALIAS:
            m = re.match(r"^(.*?)\s*\(([^)]*)\)\s*$", raw)
            if m:
                base, inner = m.group(1), m.group(2)
                if base.lower() in ALIAS:
                    key, role = base.lower(), ROLE_MAP.get(inner, inner)
                elif inner.lower() in ALIAS:  # e.g. "Gift For Good (Volunteer Opportunities)"
                    key, role = inner.lower(), base
        if key not in ALIAS:
            raise SystemExit(f"Unknown partner: {raw!r}")
        out.append((ALIAS[key], role))
    # de-duplicate, keep first role
    seen, res = set(), []
    for slug, role in out:
        if slug in seen:
            continue
        seen.add(slug)
        res.append((slug, role))
    return res


# ---------------------------------------------------------------- photos
def load_photo_notes():
    import csv
    notes = {}
    if os.path.exists(PHOTO_CSV):
        for r in csv.DictReader(open(PHOTO_CSV, encoding="utf-8")):
            notes.setdefault(r["photo_file"], {"alt": r["visual_description"], "fb": r["photo_link"]})
    man = os.path.join(SRC, "photo-manifest.csv")
    if os.path.exists(man):
        for r in csv.DictReader(open(man, encoding="utf-8")):
            notes.setdefault(r["file"], {"alt": r["caption"], "fb": r["source_link"]})
    return notes


def clean_alt(t):
    t = re.sub(r"\s*\([^)]*(Bangabandhu|Mujib|BDT)[^)]*\)", "", t)
    t = re.sub(r"[^.;:]*\bBDT\b[^.;]*[.;]?", "", t)
    t = re.sub(r"Bangabandhu\s+|Mujib\s+", "", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def load():
    fb = load_fb()
    raw = []
    for f in sorted(glob.glob(os.path.join(SRC, "events-*.yaml"))):
        raw += yaml.safe_load(open(f, encoding="utf-8"))
    notes = load_photo_notes()
    events, used = [], set()
    for i, e in enumerate(raw):
        if i in EXCLUDE:
            continue
        e = dict(e)
        e.update(OVR.get(i, {}))
        desc = strip_money(e.get("desc", "").strip())
        nums = [n for n in (e.get("nums") or []) if "BDT" not in n]
        nums = [[x.strip() for x in n.split("|", 1)] if "|" in n else [n, ""] for n in nums]
        photos = []
        for p in e.get("photos") or []:
            if p in photos or "mujib" in p or p in EXCLUDE_PHOTOS:
                continue
            photos.append(p)
        title = e["t"].strip()
        slug = f"{e['year']}-{slugify(title)}"
        while slug in used:
            slug += "-2"
        used.add(slug)
        rec = {
            "i": i, "slug": slug, "year": int(e["year"]), "date": str(e["d"]), "title": title, "bn": e.get("bn"),
            "sector": e["s"], "kind": e.get("kind", "event"), "place": e.get("place", ""), "desc": desc,
            "nums": nums, "partners": parse_partners(e.get("partners")), "link": resolve_link(e.get("link"), fb),
            "photos": [{"file": p, "alt": clean_alt(notes.get(p, {}).get("alt", title))} for p in photos],
        }
        blob = " ".join([rec["title"], rec["desc"], rec["place"], " ".join(a + " " + b for a, b in nums), " ".join(p["alt"] for p in rec["photos"])])
        if BANNED.search(blob) or (rec["bn"] and BANNED.search(rec["bn"])):
            raise SystemExit(f"Banned word left in event {i}: {rec['title']}")
        for slug_p, role in rec["partners"]:
            REG[slug_p]["events"].append(rec["slug"])
        events.append(rec)
    return events, REG


if __name__ == "__main__":
    ev, reg = load()
    print(len(ev), "events;", sum(1 for e in ev if e["photos"]), "with photos;", sum(1 for e in ev if e["link"]), "with links")
    used = [r for r in reg.values() if r["events"]]
    print(len(used), "partners used;", sum(1 for r in used if r["logo"]), "with logos")
