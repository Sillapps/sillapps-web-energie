import datetime as dt
import glob
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import build  # noqa: E402
from energie import data, stats  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "energy_charts_NL_2026-11-28.json")
UTC = dt.timezone.utc


def load_fixture():
    with open(FIXTURE) as f:
        return json.load(f)


class ParsingTest(unittest.TestCase):
    def test_fixture_parses_into_two_full_days(self):
        pts = data.parse_response(load_fixture())
        self.assertEqual(len(pts), 192)
        days = data.points_to_days(pts, "Europe/Amsterdam")
        self.assertEqual(sorted(days), [dt.date(2026, 11, 28), dt.date(2026, 11, 29)])
        self.assertTrue(all(len(v) == 96 for v in days.values()))

    def test_license_change_is_refused(self):
        payload = load_fixture()
        payload["license_info"] = "for private and internal use only"
        with self.assertRaises(data.LicenseError):
            data.parse_response(payload)
        del payload["license_info"]
        with self.assertRaises(data.LicenseError):
            data.parse_response(payload)

    def test_hourly_data_is_spread_over_quarters(self):
        payload = {"license_info": "CC BY 4.0 (creativecommons.org/licenses/by/4.0) from Bundesnetzagentur | SMARD.de",
                   "unix_seconds": [1735686000, 1735689600], "price": [100.0, 50.0]}
        pts = data.parse_response(payload)
        self.assertEqual(len(pts), 8)
        self.assertEqual(pts[3], (1735686000 + 2700, 100.0))

    def test_dst_days(self):
        self.assertEqual(data.quarters_in_day(dt.date(2026, 3, 29), "Europe/Berlin"), 92)
        self.assertEqual(data.quarters_in_day(dt.date(2026, 10, 25), "Europe/Berlin"), 100)
        self.assertEqual(data.quarters_in_day(dt.date(2026, 11, 30), "Europe/Berlin"), 96)

    def test_store_roundtrip_and_merge_keeps_known_values(self):
        tmp = tempfile.mkdtemp()
        try:
            st = data.Store(tmp, "NL")
            ch = st.merge(data.parse_response(load_fixture()))
            st.save(ch)
            st2 = data.Store(tmp, "NL")
            self.assertEqual(st2.days[dt.date(2026, 11, 28)], st.days[dt.date(2026, 11, 28)])
            # un vide ne remplace jamais une valeur connue
            t0 = data.local_midnight_utc(dt.date(2026, 11, 28), "Europe/Amsterdam")
            self.assertEqual(st2.merge([(t0, None)]), set())
            self.assertIsNotNone(st2.days[dt.date(2026, 11, 28)][0])
        finally:
            shutil.rmtree(tmp)


class StatsTest(unittest.TestCase):
    def test_best_window(self):
        q = [10, 10, 10, 10, 1, 1, 1, 1, 9, 9, 9, 9]
        res = stats.best_windows(q, 0, hours=(1,))
        self.assertEqual(res[1][0], 4)
        self.assertAlmostEqual(res[1][1], 1)

    def test_incomplete_day_is_not_used(self):
        tmp = tempfile.mkdtemp()
        try:
            st = data.Store(tmp, "NL")
            pts = data.parse_response(load_fixture())[:96 + 40]  # 28 complet, 29 à moitié
            st.merge(pts)
            self.assertIsNotNone(stats.make_day(st, dt.date(2026, 11, 28)))
            self.assertIsNone(stats.make_day(st, dt.date(2026, 11, 29)))
        finally:
            shutil.rmtree(tmp)


class PeriodTest(unittest.TestCase):
    def test_band_and_negative_days(self):
        tmp = tempfile.mkdtemp()
        try:
            st = data.Store(tmp, "NL")
            st.merge(data.parse_response(load_fixture()))
            days = [stats.make_day(st, dt.date(2026, 11, 28)), stats.make_day(st, dt.date(2026, 11, 29))]
            per = stats.Period(days)
            h, avg, hits = per.band(3)
            prof = dict(per.profile)
            self.assertAlmostEqual(avg, sum(prof[x] for x in range(h, h + 3)) / 3)
            for k in range(0, 22):
                self.assertGreaterEqual(sum(prof[x] for x in range(k, k + 3)) / 3, avg - 1e-9)
            self.assertLessEqual(hits, 2)
            self.assertEqual(per.neg_days, sum(1 for d in days if d.neg_quarters))
            self.assertGreaterEqual(per.band(3, cheapest=False)[1], avg)
        finally:
            shutil.rmtree(tmp)


class FixtureSiteTest(unittest.TestCase):
    """Petit site construit sur l'échantillon : 2 jours, pas assez pour une page de mois."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.data_dir = os.path.join(self.tmp, "data")
        st = data.Store(self.data_dir, "NL")
        st.save(st.merge(data.parse_response(load_fixture())))
        self.stores = build.load_stores(self.data_dir)
        self.out = os.path.join(self.tmp, "_site")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_only_zones_with_data_and_no_thin_pages(self):
        now = dt.datetime(2026, 11, 29, 9, 0, tzinfo=UTC)
        build.write_site(self.out, self.stores, {"zones": {}, "blocked": {}}, now, data_dir=self.data_dir)
        self.assertTrue(os.path.exists(os.path.join(self.out, "nl", "index.html")))
        self.assertFalse(os.path.exists(os.path.join(self.out, "de", "index.html")))
        # 2 jours < MIN_MONTH_DAYS : ni page de mois ni historique
        self.assertFalse(os.path.exists(os.path.join(self.out, "nl", "november-2026")))
        self.assertFalse(os.path.exists(os.path.join(self.out, "nl", "archief")))
        tomorrow = open(os.path.join(self.out, "nl", "morgen", "index.html"), encoding="utf-8").read()
        self.assertIn("13:00", tomorrow)  # heure d'arrivée, pas de prix inventé
        self.assertNotIn('class="board"', tomorrow)

    def test_license_problem_blocks_zone_and_check_fails(self):
        def fake_fetch(zone, a, b):
            raise data.LicenseError("private use only")
        state = {"zones": {}, "blocked": {}}
        now = dt.datetime(2026, 11, 29, 13, 0, tzinfo=UTC)
        errors = build.update_data(self.stores, state, now, log=lambda *a: None,
                                   state_path=os.path.join(self.tmp, "state.json"), fetch=fake_fetch)
        self.assertTrue(errors)
        self.assertIn("NL", state["blocked"])
        build.write_site(self.out, self.stores, state, now, data_dir=self.data_dir)
        self.assertFalse(os.path.exists(os.path.join(self.out, "nl", "index.html")))
        self.assertFalse(os.path.exists(os.path.join(self.out, "nl", "morgen")))
        self.assertTrue(build.check(self.stores, state, now))

    def test_fetch_error_keeps_data(self):
        def failing(zone, a, b):
            raise data.FetchError("HTTP 500")
        state = {"zones": {}, "blocked": {}}
        now = dt.datetime(2026, 11, 29, 13, 0, tzinfo=UTC)
        build.update_data(self.stores, state, now, log=lambda *a: None,
                          state_path=os.path.join(self.tmp, "state.json"), fetch=failing)
        self.assertNotIn("NL", state["blocked"])
        self.assertEqual(len(self.stores["NL"].days), 2)

    def test_staleness(self):
        st = self.stores["NL"]
        fresh = dt.datetime(2026, 11, 29, 20, 0, tzinfo=UTC)
        old = dt.datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
        self.assertLess(build.data_age_hours(st, fresh), 48)
        self.assertGreater(build.data_age_hours(st, old), 48)


class FullSiteTest(unittest.TestCase):
    """Site complet construit sur les données du dépôt, sans réseau."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "_site")
        stores = build.load_stores()
        state = data.load_state(build.STATE_PATH)
        # last day known in every zone: DE and AT publish tomorrow's prices before NL and BE,
        # so the latest day of one zone can be missing in another (07/12/2026, 13:05 UTC)
        last = min(max(s.days) for s in stores.values())
        # midi le dernier jour complet connu : aujourd'hui et un historique existent
        cls.now = dt.datetime(last.year, last.month, last.day, 11, 0, tzinfo=UTC)
        cls.ctx = build.write_site(cls.out, stores, state, cls.now)
        cls.files = sorted(glob.glob(os.path.join(cls.out, "**", "*.html"), recursive=True))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def read(self, f):
        with open(f, encoding="utf-8") as fh:
            return fh.read()

    def test_no_em_or_en_dash(self):
        for f in self.files:
            html = self.read(f)
            self.assertNotIn("—", html, f)
            self.assertNotIn("–", html, f)
            self.assertNotIn("&mdash;", html, f)
            self.assertNotIn("&ndash;", html, f)

    def test_attribution_on_every_page(self):
        for f in self.files:
            html = self.read(f)
            self.assertIn("Bundesnetzagentur | SMARD.de", html, f)
            self.assertIn("Energy-Charts (Fraunhofer ISE)", html, f)
            self.assertIn("CC BY 4.0", html, f)
            self.assertIn("creativecommons.org/licenses/by/4.0", html, f)

    def test_pages_are_complete_and_light(self):
        for f in self.files:
            html = self.read(f)
            self.assertLess(len(html.encode("utf-8")), 80 * 1024, f)
            self.assertRegex(html, r"<title>[^<]{10,}</title>", f)
            self.assertIn("<h1>", html, f)
            # une seule ressource tierce autorisée : le script AdSense (qui charge aussi le message de consentement)
            for tag, attr in re.findall(r"<(script|link|img|iframe)\b([^>]*)>", html):
                m = re.search(r'\b(?:src|href)="(https?:)?//([^/"]+)', attr)
                if not m or tag == "link" and 'rel="alternate"' in attr or tag == "link" and 'rel="canonical"' in attr:
                    continue
                self.assertEqual(m.group(2), "pagead2.googlesyndication.com", "%s : %s externe" % (f, tag))
            self.assertEqual(html.count("pagead2.googlesyndication.com/pagead/js/adsbygoogle.js"), 1, f)
            head = html.split("</head>")[0]
            self.assertIn("adsbygoogle.js?client=ca-pub-9295141541441834", head, f)
            if not f.endswith("404.html"):
                self.assertIn('rel="canonical"', html, f)
                self.assertIn('name="description" content="', html, f)
        css = os.path.getsize(os.path.join(self.out, "style.css"))
        self.assertLess(css, 20 * 1024)

    def test_ad_slots(self):
        css = self.read(os.path.join(self.out, "style.css"))
        self.assertIn(".ad-slot{display:block}", css)
        self.assertRegex(css, r"\.ad-slot\{[^}]*min-height:")
        labels = {"nl": "Advertentie", "fr": "Publicité", "de": "Anzeige"}
        for f in self.files:
            html = self.read(f)
            n = html.count('class="adsbygoogle"')
            self.assertLessEqual(n, 2, f)
            self.assertEqual(n, html.count('class="ad-slot"'), f)
            self.assertEqual(n, html.count("(adsbygoogle = window.adsbygoogle || []).push({});"), f)
            if n:
                self.assertIn('data-ad-slot="9361932696"', html, f)
                lang = re.search(r'<html lang="(..)', html).group(1)
                self.assertIn('<p class="ad-label">%s</p>' % labels[lang], html, f)
        # pages de données : 2 blocs ; pages légales et racine : aucun
        self.assertEqual(self.read(os.path.join(self.out, "nl", "index.html")).count('class="adsbygoogle"'), 2)
        self.assertEqual(self.read(os.path.join(self.out, "de", "datenschutz", "index.html")).count('class="adsbygoogle"'), 0)

    def test_ads_txt(self):
        self.assertEqual(self.read(os.path.join(self.out, "ads.txt")),
                         "google.com, pub-9295141541441834, DIRECT, f08c47fec0942fa0\n")

    def test_consent_link_in_every_language(self):
        labels = {"nl": "Cookies beheren", "fr": "Gérer les cookies", "de": "Cookies verwalten"}
        call = "googlefc.callbackQueue.push(googlefc.showRevocationMessage)"
        for f in self.files:
            html = self.read(f)
            self.assertIn(call, html, f)
            self.assertIn('<button type="button" class="consent"', html, f)
            lang = re.search(r'<html lang="([a-z]+)', html).group(1)
            wanted = labels.values() if lang == "mul" else [labels[lang]]
            for w in wanted:
                self.assertIn(">%s</button>" % w, html, f)
        for path, lang in (("nl/privacy", "nl"), ("be/fr/confidentialite", "fr"), ("de/datenschutz", "de")):
            html = self.read(os.path.join(self.out, path, "index.html"))
            self.assertIn("https://policies.google.com/technologies/partner-sites", html)
            self.assertIn(labels[lang], html)
            self.assertNotRegex(html.lower(), r"geen cookies|aucun cookie|keine cookies")

    def test_sitemap(self):
        tree = ET.parse(os.path.join(self.out, "sitemap.xml"))
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = tree.getroot().findall("s:url", ns)
        self.assertGreater(len(locs), 50)
        for u in locs:
            loc = u.find("s:loc", ns).text
            lastmod = u.find("s:lastmod", ns).text
            self.assertTrue(loc.startswith("https://energie.sillapps.com/"))
            dt.date.fromisoformat(lastmod)
            path = loc[len("https://energie.sillapps.com"):]
            f = os.path.join(self.out, path.lstrip("/"), "index.html") if path.endswith("/") else os.path.join(self.out, path.lstrip("/"))
            self.assertTrue(os.path.exists(f), path)
        robots = self.read(os.path.join(self.out, "robots.txt"))
        self.assertIn("Sitemap: https://energie.sillapps.com/sitemap.xml", robots)
        self.assertEqual(self.read(os.path.join(self.out, "CNAME")).strip(), "energie.sillapps.com")

    def test_hreflang_reciprocal(self):
        alt = {}
        for f in self.files:
            html = self.read(f)
            canon = re.search(r'rel="canonical" href="([^"]+)"', html)
            if not canon:
                continue
            alt[canon.group(1)] = set(re.findall(r'hreflang="[^"]+" href="([^"]+)"', html))
        for page, targets in alt.items():
            for t in targets:
                self.assertIn(t, alt, "%s -> %s" % (page, t))
                self.assertIn(page, alt[t] | {t}, "%s pas réciproque avec %s" % (page, t))

    def test_guide_and_about_pages(self):
        pages = {"nl": ("/nl/uitleg/", "/nl/over-deze-site/"), "fr": ("/be/fr/guide/", "/be/fr/a-propos/"),
                 "de": ("/de/ratgeber/", "/de/ueber-diese-seite/")}
        sitemap = self.read(os.path.join(self.out, "sitemap.xml"))
        for lang, (guide, about) in pages.items():
            for p in (guide, about):
                self.assertIn("<loc>https://energie.sillapps.com%s</loc>" % p, sitemap)
            html = self.read(os.path.join(self.out, about.strip("/"), "index.html"))
            self.assertIn("contact@sillapps.com", html)
            self.assertIn("Maxime Silla Pellicer", html)
            self.assertNotIn("Les Ulis", html)  # pas d'adresse postale sur la page « à propos »
            self.assertIn("https://sillapps.com/%s.html" % ("impressum" if lang == "de" else "legal"), html)
        # guide et « à propos » dans le pied de chaque page, dans sa langue
        for f in self.files:
            html = self.read(f)
            lang = re.search(r'<html lang="([a-z]+)', html).group(1)
            foot = html.split('<footer')[1]
            for l2 in (pages if lang == "mul" else [lang]):
                for p in pages[l2]:
                    self.assertIn('href="%s"' % p, foot, f)
        home = self.read(os.path.join(self.out, "index.html"))
        for guide, _ in pages.values():
            self.assertIn('href="%s"' % guide, home.split("<footer")[0])

    def test_data_driven_text(self):
        nl = self.read(os.path.join(self.out, "nl", "index.html"))
        self.assertIn("De laatste 30 dagen", nl)
        months = [p["path"] for p in self.ctx.pages if re.match(r"^/de/[a-z]+-\d{4}/$", p["path"])]
        self.assertTrue(months)
        for m in months:
            html = self.read(os.path.join(self.out, m.strip("/"), "index.html"))
            self.assertIn("am günstigsten", html, m)
            self.assertIn("von Montag bis Freitag", html, m)

    def test_expected_page_types(self):
        paths = {p["path"] for p in self.ctx.pages}
        for p in ("/", "/nl/", "/nl/morgen/", "/nl/beste-tijd/", "/nl/archief/", "/be/nl/", "/be/fr/demain/",
                  "/be/fr/meilleurs-moments/", "/de/morgen/", "/de/beste-zeit/", "/at/verlauf/",
                  "/nl/colofon/", "/be/fr/confidentialite/", "/de/impressum/", "/404.html"):
            self.assertIn(p, paths)
        self.assertTrue(any(re.match(r"^/at/[a-z]+-\d{4}/$", p) for p in paths))


if __name__ == "__main__":
    unittest.main()
