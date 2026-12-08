#!/usr/bin/env python3
"""Génère energie.sillapps.com dans _site/.

  python3 build.py                 récupère ce qui manque (API Energy-Charts) puis écrit _site/
  python3 build.py --no-fetch      n'appelle pas l'API (aperçu local, tests)
  python3 build.py --check         sort en erreur si une zone est bloquée (licence) ou si les données ont plus de 48 h
  python3 build.py --backfill 2025-11-01 2026-11-30   remplit l'historique (1 requête par zone et par an)
  python3 build.py --now 2026-11-30T14:00:00Z         simule une heure (tests, aperçu)
"""
import argparse
import datetime as dt
import os
import shutil
import sys
from xml.sax.saxutils import escape as xml_escape
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from energie import data, stats  # noqa: E402
from energie import pages, render  # noqa: E402

DATA_DIR = os.path.join(ROOT, "data")
STATE_PATH = os.path.join(DATA_DIR, "state.json")
STATIC_DIR = os.path.join(ROOT, "static")
FONTS_DIR = os.path.join(ROOT, "fonts")
STALE_HOURS = 48
PUBLISH_HOUR = 12  # avant 12 h (heure locale), inutile de chercher les prix du lendemain


def iso_z(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_stores(data_dir=DATA_DIR):
    return {z: data.Store(data_dir, z) for z in data.ZONES}


# ------------------------------------------------------------------ données

def needs_fetch(store, now):
    tz = ZoneInfo(store.tz)
    loc = now.astimezone(tz)
    today = loc.date()
    ok = stats.MIN_DAY_COVERAGE
    if store.coverage(today) < ok:
        return True
    if store.coverage(today - dt.timedelta(days=1)) < ok:
        return True
    if loc.hour >= PUBLISH_HOUR and store.coverage(today + dt.timedelta(days=1)) < ok:
        return True
    return False


def update_data(stores, state, now, force=False, log=print, state_path=STATE_PATH, fetch=None):
    """Récupère les jours manquants. Renvoie la liste des erreurs (jamais d'exception)."""
    errors = []
    state.setdefault("zones", {})
    state.setdefault("blocked", {})
    for zone, st in stores.items():
        if not (force or zone in state["blocked"] or needs_fetch(st, now)):
            log("%s: rien à récupérer" % zone)
            continue
        today = now.astimezone(ZoneInfo(st.tz)).date()
        try:
            pts = (fetch or data.fetch)(zone, today - dt.timedelta(days=2), today + dt.timedelta(days=1))
        except data.LicenseError as e:
            state["blocked"][zone] = {"since": iso_z(now), "license_info": str(e)[:300]}
            errors.append("%s: licence inattendue (%s), zone non publiée" % (zone, e))
            log(errors[-1])
            continue
        except data.FetchError as e:
            errors.append("%s: échec de l'API (%s), dernières données gardées" % (zone, e))
            log(errors[-1])
            continue
        state["blocked"].pop(zone, None)
        changed = st.merge(pts)
        if changed:
            st.save(changed)
            state["zones"].setdefault(zone, {})["updated"] = iso_z(now)
        log("%s: %d points, mois modifiés %s" % (zone, len(pts), sorted(changed)))
    data.save_state(state_path, state)
    return errors


def backfill(stores, state, start, end, now):
    for zone, st in stores.items():
        a = start
        while a <= end:
            b = min(end, a + dt.timedelta(days=365))
            pts = data.fetch(zone, a, b)  # une erreur de licence arrête tout : voulu
            changed = st.merge(pts)
            st.save(changed)
            print("%s %s..%s: %d points, %d mois" % (zone, a, b, len(pts), len(changed)))
            a = b + dt.timedelta(days=1)
        state.setdefault("zones", {}).setdefault(zone, {})["updated"] = iso_z(now)
    data.save_state(STATE_PATH, state)


def data_age_hours(store, now):
    """Âge de la donnée : temps écoulé depuis la publication du dernier jour complet (veille, 13 h)."""
    days = [d for d in store.days if store.coverage(d) >= stats.MIN_DAY_COVERAGE]
    if not days:
        return float("inf")
    last = max(days)
    published = dt.datetime.fromtimestamp(data.local_midnight_utc(last, store.tz), dt.timezone.utc) - dt.timedelta(hours=11)
    return (now - published).total_seconds() / 3600.0


def check(stores, state, now):
    problems = []
    for zone, info in (state.get("blocked") or {}).items():
        problems.append("%s bloquée : licence %r" % (zone, info.get("license_info")))
    for zone, st in stores.items():
        age = data_age_hours(st, now)
        if age > STALE_HOURS:
            problems.append("%s : données de plus de %d h (%.0f h)" % (zone, STALE_HOURS, age))
    return problems


# ------------------------------------------------------------------ site

def write_site(out, stores, state, now, data_dir=DATA_DIR):
    zones_ok = [z for z in data.ZONES if z not in (state.get("blocked") or {}) and stores[z].days]
    ctx = pages.Ctx(now, stores, state, zones_ok)
    csv_files = set()
    for site in ctx.sites:
        pages.page_day(ctx, site, "today")
        pages.page_day(ctx, site, "tomorrow")
        pages.page_best(ctx, site)
        mos = ctx.months(site["zone"])
        by_key = {mo.key: mo for mo in mos}
        for i, mo in enumerate(mos):
            prev = mos[i - 1] if i else None
            nxt = mos[i + 1] if i + 1 < len(mos) else None
            ya = by_key.get((mo.year - 1, mo.month))
            csv_files.add(pages.page_month(ctx, site, mo, prev, nxt, ya))
        pages.page_archive(ctx, site)
    pages.page_home(ctx)
    for lang in ("nl", "fr", "de"):
        pages.page_legal(ctx, lang, "legal")
        pages.page_legal(ctx, lang, "privacy")
        pages.page_info(ctx, lang, "guide")
        pages.page_info(ctx, lang, "about")
    pages.page_404(ctx)

    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    for p in ctx.pages:
        rel = p["path"].lstrip("/")
        dest = os.path.join(out, rel, "index.html") if p["path"].endswith("/") else os.path.join(out, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(p["html"])
    # données téléchargeables (CC BY 4.0)
    for c in csv_files:
        src = os.path.join(data_dir, c[len("/data/"):])
        dest = os.path.join(out, c.lstrip("/"))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(src, dest)
    # fichiers statiques
    with open(os.path.join(STATIC_DIR, "style.css"), encoding="utf-8") as f:
        css = f.read()
    if render.ADS_ENABLED:
        css += "\n.ad-slot{display:block}\n"
    with open(os.path.join(out, "style.css"), "w", encoding="utf-8") as f:
        f.write(css)
    shutil.copyfile(os.path.join(STATIC_DIR, "favicon.svg"), os.path.join(out, "favicon.svg"))
    shutil.copytree(FONTS_DIR, os.path.join(out, "fonts"))
    with open(os.path.join(out, "CNAME"), "w") as f:
        f.write(render.DOMAIN + "\n")
    open(os.path.join(out, ".nojekyll"), "w").close()
    with open(os.path.join(out, "robots.txt"), "w") as f:
        f.write("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % render.BASE_URL)
    with open(os.path.join(out, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap(ctx.pages))
    if render.ADS_ENABLED:
        with open(os.path.join(out, "ads.txt"), "w") as f:
            f.write(render.ADS_TXT)
    return ctx


def sitemap(page_list):
    rows = []
    for p in sorted(page_list, key=lambda x: x["path"]):
        if p["lastmod"] is None:
            continue
        rows.append("<url><loc>%s</loc><lastmod>%s</lastmod></url>"
                    % (xml_escape(render.url(p["path"])), p["lastmod"].isoformat()))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--force-fetch", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--backfill", nargs=2, metavar=("START", "END"))
    ap.add_argument("--now")
    ap.add_argument("--out", default=os.path.join(ROOT, "_site"))
    a = ap.parse_args(argv)
    now = (dt.datetime.fromisoformat(a.now.replace("Z", "+00:00")) if a.now
           else dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    stores = load_stores()
    state = data.load_state(STATE_PATH)
    if a.check:
        problems = check(stores, state, now)
        for p in problems:
            print("ERREUR " + p)
        return 1 if problems else 0
    if a.backfill:
        backfill(stores, state, dt.date.fromisoformat(a.backfill[0]), dt.date.fromisoformat(a.backfill[1]), now)
    errors = []
    if not a.no_fetch and not a.backfill:
        errors = update_data(stores, state, now, force=a.force_fetch)
    ctx = write_site(a.out, stores, state, now)
    print("%d pages écrites dans %s" % (len(ctx.pages), a.out))
    for e in errors:
        print("ATTENTION " + e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
