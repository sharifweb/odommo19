# Odommo '19 Youth Foundation website

The official website of **Odommo '19 Youth Foundation (অদম্য উনিশ)**, a youth-led, non-political, voluntary foundation founded on 4 October 2018 in Gafargaon, Mymensingh, Bangladesh.

It is a plain static site (HTML, CSS, a little JavaScript). It needs no server and no build step to host: GitHub Pages, Vercel, Netlify or any web host can serve the repository root as it is.

## What is on the site

| Page | What it shows |
|---|---|
| `index.html` | Cover slideshow, headline numbers, flagship programmes, focus areas, scrolling partner logos, the year strip, recent highlights |
| `about.html` | Story, mission, vision, values, eight phases, milestones, registration, leadership, the two wings |
| `programmes.html`, `programmes/*.html` | 10 flagship programmes, each with its story, numbers, partners and every related event |
| `work.html`, `work/*.html` | 8 focus areas, each listing all of its events by year |
| `timeline.html`, `years/*.html` | One page per year (2018 to 2026) with top events and the full record |
| `events.html`, `events/*.html` | One page for every documented event (163), with organisers, partner logos, impact numbers, photos and the original Facebook post |
| `partners.html`, `partners/*.html` | Every partner organisation, grouped, each with the activities done together |
| `impact.html` | Verified impact numbers with sources, charts, awards |
| `gallery.html` | Every event photo, filterable by year, linked to its event |
| `contact.html` | Volunteer, partner and support options, contact details |

## Updating the content

Pages are generated from the event catalogue by `src/build.py`:

```
pip install jinja2 pyyaml pillow
python3 src/build.py
```

- Event catalogue: the portfolio YAML files (path in `src/data.py`). Public-site rules (verified numbers only, no money amounts, no committee lists) are applied in `src/data.py`.
- Hand-written text (mission, programmes, awards, leadership): `src/content.py`.
- Partners, their groups, logos and links: `src/partners.py`. Logos go in `src/logos/`. `LOGOS-NEEDED.md` lists the partners still shown with a lettered badge.
- Design: `src/static/site.css`, `src/static/site.js`, templates in `src/templates/`.
- `data/events.json` is a clean export of all events.

## Domain

When the domain is bought, add a file named `CNAME` containing the domain (for GitHub Pages), or add the domain in the Vercel project settings.
