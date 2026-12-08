"""Génération des pages HTML."""
import datetime as dt
import json
from html import escape
from zoneinfo import ZoneInfo

from . import stats
from .charts import bar_chart, levels
from .data import QUARTER, ZONES, local_midnight_utc
from .i18n import Lang, NBSP

BASE_URL = "https://energie.sillapps.com"
DOMAIN = "energie.sillapps.com"

# ------------------------------------------------------------------ réglages

# Publicité : tout est prêt mais éteint. À l'activation, voir le README.
ADS_ENABLED = True
ADS_CLIENT = "ca-pub-9295141541441834"
ADS_SLOT = "9361932696"  # bloc responsive créé dans AdSense
ADS_TXT = "google.com, pub-9295141541441834, DIRECT, f08c47fec0942fa0\n"
# Script AdSense, une seule fois dans le <head> de chaque page. Il charge aussi le message de consentement
# RGPD certifié de Google (configuré dans AdSense) : pas de bandeau maison.
ADS_HEAD_SNIPPET = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=%s" '
                    'crossorigin="anonymous"></script>' % ADS_CLIENT)
ADS_LABEL = {"nl": "Advertentie", "fr": "Publicité", "de": "Anzeige"}
CONSENT_LABEL = {"nl": "Cookies beheren", "fr": "Gérer les cookies", "de": "Cookies verwalten"}
CONSENT_JS = ("window.googlefc = window.googlefc || {}; googlefc.callbackQueue = googlefc.callbackQueue || []; "
              "googlefc.callbackQueue.push(googlefc.showRevocationMessage);")

# Lien d'affiliation fournisseur (pages DE et AT). Vide = rien n'est affiché.
AFFILIATE = {
    "de": {"url": "", "name": ""},
    "at": {"url": "", "name": ""},
}

# Energiebelasting NL (Belastingdienst, tableau des tarifs, lu le 30/11/2026).
# 0 t/m 10.000 kWh, en EUR/kWh hors TVA. Affiché seulement pour l'année indiquée.
ENERGY_TAX_NL = {
    2026: {"eur_kwh": 0.09161,
           "url": "https://www.belastingdienst.nl/wps/wcm/connect/bldcontentnl/belastingdienst/zakelijk/overige_belastingen/belastingen_op_milieugrondslag/energiebelasting/energiebelasting",
           "checked": "30-11-2026"},
}

LEGAL_UPDATED = dt.date(2026, 11, 30)

SITES = [
    {"key": "nl", "zone": "NL", "lang": "nl", "variant": None, "hreflang": "nl-NL", "base": "/nl/",
     "country": "Nederland", "country_in": "Nederland", "cc": "NL", "legal": "nl"},
    {"key": "be-nl", "zone": "BE", "lang": "nl", "variant": None, "hreflang": "nl-BE", "base": "/be/nl/",
     "country": "België", "country_in": "België", "cc": "BE", "legal": "nl"},
    {"key": "be-fr", "zone": "BE", "lang": "fr", "variant": None, "hreflang": "fr-BE", "base": "/be/fr/",
     "country": "Belgique", "country_in": "Belgique", "cc": "BE", "legal": "fr"},
    {"key": "de", "zone": "DE-LU", "lang": "de", "variant": None, "hreflang": "de-DE", "base": "/de/",
     "country": "Deutschland", "country_in": "Deutschland", "cc": "DE", "legal": "de"},
    {"key": "at", "zone": "AT", "lang": "de", "variant": "at", "hreflang": "de-AT", "base": "/at/",
     "country": "Österreich", "country_in": "Österreich", "cc": "AT", "legal": "de"},
]
SITE_BY_KEY = {s["key"]: s for s in SITES}

SLUGS = {
    "nl": {"tomorrow": "morgen/", "best": "beste-tijd/", "archive": "archief/"},
    "fr": {"tomorrow": "demain/", "best": "meilleurs-moments/", "archive": "historique/"},
    "de": {"tomorrow": "morgen/", "best": "beste-zeit/", "archive": "verlauf/"},
}
# Pages par langue (pas par pays) : légal, confidentialité, guide, à propos
LEGAL = {
    "nl": {"legal": "/nl/colofon/", "privacy": "/nl/privacy/", "guide": "/nl/uitleg/", "about": "/nl/over-deze-site/",
           "site": "nl"},
    "fr": {"legal": "/be/fr/mentions-legales/", "privacy": "/be/fr/confidentialite/", "guide": "/be/fr/guide/",
           "about": "/be/fr/a-propos/", "site": "be-fr"},
    "de": {"legal": "/de/impressum/", "privacy": "/de/datenschutz/", "guide": "/de/ratgeber/",
           "about": "/de/ueber-diese-seite/", "site": "de"},
}
COUNTRY_NAMES = {  # nom des autres pays dans la langue de la page
    "nl": {"NL": "Nederland", "BE": "België", "DE": "Duitsland", "AT": "Oostenrijk"},
    "fr": {"NL": "Pays-Bas", "BE": "Belgique", "DE": "Allemagne", "AT": "Autriche"},
    "de": {"NL": "Niederlande", "BE": "Belgien", "DE": "Deutschland", "AT": "Österreich"},
}
COUNTRY_IN = {"fr": {"Belgique": "Belgique"}}

SOURCE_LINKS = {
    "smard": '<a href="https://www.smard.de/">Bundesnetzagentur | SMARD.de</a>',
    "ec": '<a href="https://www.energy-charts.info/">Energy-Charts (Fraunhofer ISE)</a>',
}
CC_DEED = {"nl": "deed.nl", "fr": "deed.fr", "de": "deed.de"}


def lang_of(site):
    return Lang(site["lang"], site["variant"])


def url(path):
    return BASE_URL + path


def site_path(site, kind, month=None):
    L = lang_of(site)
    if kind == "today":
        return site["base"]
    if kind == "month":
        return site["base"] + L.month_slug(*month) + "/"
    return site["base"] + SLUGS[site["lang"]][kind]


# ------------------------------------------------------------------ helpers

def ctv(eur_mwh):
    return eur_mwh / 10.0


def fmt_axis(L):
    return lambda v, d: L.num(v, d)


def local(ts, tz):
    return dt.datetime.fromtimestamp(ts, ZoneInfo(tz))


def updated_text(L, state_zone, tz):
    iso = (state_zone or {}).get("updated")
    if not iso:
        return ""
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(ZoneInfo(tz))
    when = {"nl": "{d} om {t}", "fr": "{d} à {t}", "de": "{d} um {t} Uhr"}[L.lang].format(
        d=L.date_short(t.date()) + " " + str(t.year), t=L.time(t))
    return L["updated"].format(when=when)


def cmp_words(L, diff):
    return L.num(abs(diff)), (L["lower"] if diff < 0 else L["higher"])


def ad_slot(name, L=None):
    """Emplacement publicitaire (2 au plus par page), hauteur minimale réservée en CSS."""
    if not ADS_ENABLED:
        return '<div class="ad-slot" data-slot="%s"></div>' % name
    label = ADS_LABEL[L.lang] if L else "Advertentie"
    return ('<div class="ad-slot" data-slot="%s"><p class="ad-label">%s</p>'
            '<ins class="adsbygoogle" style="display:block" data-ad-client="%s" data-ad-slot="%s" '
            'data-ad-format="auto" data-full-width-responsive="true"></ins>'
            '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script></div>'
            % (name, escape(label), ADS_CLIENT, ADS_SLOT))


def consent_button(lang):
    if not ADS_ENABLED:
        return ""
    return ('<button type="button" class="consent" lang="%s" onclick="%s">%s</button>'
            % (lang, escape(CONSENT_JS), escape(CONSENT_LABEL[lang])))


def affiliate_box(site):
    a = AFFILIATE.get(site["key"])
    if not a or not a.get("url"):
        return ""
    return ('<aside class="affiliate"><span class="tag">Anzeige</span> <a href="%s" rel="sponsored noopener">%s</a></aside>'
            % (escape(a["url"]), escape(a["name"] or a["url"])))


def jsonld(obj):
    return '<script type="application/ld+json">%s</script>' % json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def breadcrumb_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": url(p)}
                                for i, (n, p) in enumerate(items)]}


def dataset_ld(name, desc, path, temporal, country, csv_path=None):
    d = {"@context": "https://schema.org", "@type": "Dataset", "name": name, "description": desc,
         "url": url(path), "temporalCoverage": temporal,
         "spatialCoverage": {"@type": "Place", "name": country},
         "license": "https://creativecommons.org/licenses/by/4.0/",
         "isAccessibleForFree": True,
         "creator": {"@type": "Organization", "name": "Bundesnetzagentur | SMARD.de", "url": "https://www.smard.de/"},
         "isBasedOn": "https://www.energy-charts.info/",
         "variableMeasured": "Day-ahead price (ct/kWh)"}
    if csv_path:
        d["distribution"] = [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": url(csv_path)}]
    return d


# ------------------------------------------------------------------ layout

JS_HEAD = "<script>document.documentElement.className='js'</script>"

# Script commun, inline et facultatif : heure en cours, tuile « maintenant », recalcul des créneaux.
JS_BODY = r"""<script>
(function(){var m=document.querySelector('main[data-t0]');if(!m)return;
var d=m.dataset,t0=+d.t0,P=d.p.split(' ').map(Number),n=P.length,now=Date.now()/1e3,i=Math.floor((now-t0)/900),tz=d.tz;
function f(x){return(x<0?'−':'')+Math.abs(x).toFixed(2).replace('.',',')}
var tf=new Intl.DateTimeFormat('en-GB',{timeZone:tz,hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
var df=new Intl.DateTimeFormat('en-CA',{timeZone:tz,year:'numeric',month:'2-digit',day:'2-digit'});
function hm(t){return tf.format(new Date(t*1e3))}
function day(t){return df.format(new Date(t*1e3))}
var bars=document.querySelectorAll('.bars rect');
if(i>=0&&i<n){if(bars[i])bars[i].classList.add('now');
document.querySelectorAll('tr[data-t]').forEach(function(r){var t=+r.dataset.t;if(now>=t&&now<t+3600)r.classList.add('now')});
var nv=document.getElementById('nowv');if(nv){nv.textContent=f(P[i]);document.getElementById('nowt').textContent=hm(t0+i*900)+' '+'→'+' '+hm(t0+i*900+900)}}
else{var nt=document.querySelector('.now-tile');if(nt)nt.style.display='none'}
if(d.kind==='today'&&i>=n){var s=document.getElementById('stale');if(s)s.hidden=false}
if(d.kind!=='best')return;
var st=Math.max(0,i),today=day(t0);
function lab(t){return(day(t)===today?d.w0:d.w1)+' '+hm(t)}
function best(k,a,b,worst){var r=null;for(var j=st;j+k<=n;j++){if(a!=null){var h1=+hm(t0+j*900).slice(0,2),e=hm(t0+(j+k)*900-60),h2=+e.slice(0,2)+(+e.slice(3)+1)/60;if(h1<a||h2>b||day(t0+j*900)!==day(t0+(j+k)*900-1))continue}
var s=0;for(var q=j;q<j+k;q++)s+=P[q];s/=k;if(r===null||(worst?s>r[1]:s<r[1]))r=[j,s]}return r}
document.querySelectorAll('[data-k]').forEach(function(el){var k=+el.dataset.k,a=el.dataset.a,b=el.dataset.b;
var r=best(k,a?+a:null,b?+b:null,false);if(!r)return;
var ws=el.querySelector('.ws'),wa=el.querySelector('.wa'),w=el.querySelector('.ww'),eb=el.querySelector('.eb'),ex=el.querySelector('.ex'),x=best(k,null,null,true);
var wd=el.querySelector('.wd'),wt=el.querySelector('.wt'),ta=t0+r[0]*900;if(wd&&wt){wd.textContent=day(ta)===today?d.w0:d.w1;wt.textContent=hm(ta)+' \u2192 '+hm(ta+k*900)}else if(ws)ws.textContent=lab(ta)+' \u2192 '+hm(ta+k*900);if(wa)wa.textContent=f(r[1]);
if(w&&x)w.textContent=f(x[1]);if(eb)eb.textContent=f(r[1]*0.4);if(ex&&x)ex.textContent=f(x[1]*0.4)});
document.querySelectorAll('li[data-t]').forEach(function(li){if(+li.dataset.t+3600<=now)li.classList.add('past')});
var fr=document.getElementById('from');if(fr&&i>=0)fr.textContent=hm(t0+st*900);
})();
</script>"""


def page_html(site, L, *, path, title, desc, body, alternates, crumbs, ld=(), nav=None, main_attrs="",
              extra_head="", noindex=False):
    """Assemble une page complète. `alternates` : liste (hreflang, path)."""
    lang_attr = {"nl-NL": "nl-NL", "nl-BE": "nl-BE", "fr-BE": "fr-BE", "de-DE": "de-DE", "de-AT": "de-AT"}.get(
        site["hreflang"], L["html_lang"]) if site else "mul"
    alt = "".join('<link rel="alternate" hreflang="%s" href="%s">' % (h, url(p)) for h, p in alternates)
    lds = "".join(jsonld(x) for x in ld)
    crumbs_html = ""
    if crumbs:
        crumbs_html = '<div class="subbar"><nav class="crumbs" aria-label="breadcrumb"><ol>%s</ol></nav>%s</div>' % ("".join(
            ('<li><a href="%s">%s</a></li>' % (p, escape(n))) if i < len(crumbs) - 1 else
            '<li aria-current="page">%s</li>' % escape(n) for i, (n, p) in enumerate(crumbs)), lang_switch(site, alternates))
    og_locale = (site["hreflang"].replace("-", "_") if site else "nl_NL")
    head = (
        '<!doctype html><html lang="%s" class="nojs"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>%s</title><meta name="description" content="%s">'
        '<link rel="canonical" href="%s">%s'
        '<meta property="og:type" content="website"><meta property="og:title" content="%s">'
        '<meta property="og:description" content="%s"><meta property="og:url" content="%s">'
        '<meta property="og:locale" content="%s"><meta property="og:site_name" content="energie.sillapps.com">'
        '<meta name="theme-color" content="#f4f3ee" media="(prefers-color-scheme: light)">'
        '<meta name="theme-color" content="#121416" media="(prefers-color-scheme: dark)">'
        '%s'
        '<link rel="preload" href="/fonts/ibmplexmono-500.woff2" as="font" type="font/woff2" crossorigin>'
        '<link rel="stylesheet" href="/style.css"><link rel="icon" href="/favicon.svg" type="image/svg+xml">'
        '%s%s%s%s</head>'
        % (lang_attr, escape(title), escape(desc), url(path), alt, escape(title), escape(desc), url(path),
           og_locale, '<meta name="robots" content="noindex">' if noindex else "",
           JS_HEAD, lds, extra_head, ADS_HEAD_SNIPPET if ADS_ENABLED else ""))
    return (head + "<body>" + header_html(site, L, path, alternates, nav) + crumbs_html
            + '<main id="main"%s>%s</main>' % ((" " + main_attrs) if main_attrs else "", body)
            + footer_html(site, L) + (JS_BODY if 'data-t0' in main_attrs else "") + "</body></html>")


def lang_switch(site, alternates):
    if not site or site["cc"] != "BE":
        return ""
    alt = dict(alternates)
    other = "fr-BE" if site["lang"] == "nl" else "nl-BE"
    target = alt.get(other, SITE_BY_KEY["be-fr" if site["lang"] == "nl" else "be-nl"]["base"])
    return '<a class="langsw" href="%s" hreflang="%s" lang="%s">%s</a>' % (
        target, other, other[:2], "Français" if other == "fr-BE" else "Nederlands")


def header_html(site, L, path, alternates, nav):
    if not site:
        return ('<header class="top"><div class="wrap"><a class="brand" href="/">energie.sillapps.com</a></div></header>')
    countries = []
    for cc, target in (("NL", "nl"), ("BE", "be-fr" if site["lang"] == "fr" else "be-nl"), ("DE", "de"), ("AT", "at")):
        s = SITE_BY_KEY[target]
        cur = ' aria-current="true"' if s["cc"] == site["cc"] else ""
        countries.append('<a href="%s" hreflang="%s" title="%s"%s>%s</a>'
                         % (s["base"], s["hreflang"], escape(COUNTRY_NAMES[site["lang"]][cc]), cur, cc))
    tabs = ""
    if nav is not None:
        items = [("today", L["nav_today"]), ("tomorrow", L["nav_tomorrow"]), ("best", L["nav_best"]),
                 ("archive", L["nav_months"])]
        tabs = '<nav class="tabs" aria-label="%s"><div class="wrap">%s%s</div></nav>' % (
            escape(L["site_name"]),
            "".join('<a href="%s"%s>%s</a>' % (site_path(site, k), ' aria-current="page"' if k == nav else "",
                                               escape(lbl)) for k, lbl in items), "")
    return ('<header class="top"><div class="wrap"><a class="brand" href="%s">%s<span>%s</span></a>'
            '<nav class="cc" aria-label="%s">%s</nav></div></header>%s'
            % (site["base"], escape(L["site_name"]), escape(site["country"]), escape(L["other_countries"]),
               "".join(countries), tabs))


def footer_html(site, L):
    if not site:
        return footer_multi()
    lg = LEGAL[site["legal"]]
    cc = '<a href="https://creativecommons.org/licenses/by/4.0/%s">CC BY 4.0</a>' % CC_DEED[site["lang"]]
    return ('<footer class="foot"><div class="wrap">'
            '<p>%s</p><p class="src">%s</p>'
            '<p class="links">%s<a href="%s">%s</a><a href="%s">%s</a>%s<a href="mailto:contact@sillapps.com">contact@sillapps.com</a></p>'
            '<p class="made">%s</p></div></footer>'
            % (escape(L["footer_indep"]),
               L["footer_source"].format(smard=SOURCE_LINKS["smard"], ec=SOURCE_LINKS["ec"], cc=cc), info_links(L.lang),
               lg["legal"], escape(L["legal_link"]), lg["privacy"], escape(L["privacy_link"]), consent_button(L.lang),
               L["footer_made"].format(sillapps='<a href="https://sillapps.com/">Sillapps</a>')))


def info_links(lang):
    """Liens vers le guide et la page « à propos » de la langue, en tête des liens du pied de page."""
    L = Lang(lang)
    lg = LEGAL[lang]
    return '<a href="%s">%s</a><a href="%s">%s</a>' % (lg["guide"], escape(L["guide_link"]), lg["about"],
                                                       escape(L["about_link"]))


def footer_multi():
    rows = []
    for lang in ("nl", "fr", "de"):
        L = Lang(lang)
        lg = LEGAL[lang]
        cc = '<a href="https://creativecommons.org/licenses/by/4.0/%s">CC BY 4.0</a>' % CC_DEED[lang]
        rows.append('<div lang="%s"><p>%s</p><p class="src">%s</p><p class="links">%s<a href="%s">%s</a><a href="%s">%s</a>%s</p></div>'
                    % (lang, escape(L["footer_indep"]),
                       L["footer_source"].format(smard=SOURCE_LINKS["smard"], ec=SOURCE_LINKS["ec"], cc=cc),
                       info_links(lang),
                       lg["legal"], escape(L["legal_link"]), lg["privacy"], escape(L["privacy_link"]),
                       consent_button(lang)))
    return ('<footer class="foot"><div class="wrap multi">%s<p class="links"><a href="mailto:contact@sillapps.com">contact@sillapps.com</a></p>'
            '<p class="made"><a href="https://sillapps.com/">Sillapps</a></p></div></footer>' % "".join(rows))


# ------------------------------------------------------------------ blocs

def tile(label, value, sub="", cls=""):
    return ('<div class="tile%s"><span class="lbl">%s</span><span class="val">%s</span><span class="sub">%s</span></div>'
            % ((" " + cls) if cls else "", escape(label), value, sub))


def day_chart(L, day, aria_date, band=None):
    vals = [ctv(p) for p in day.q]
    titles = ["%s  %s" % (L.time(day.local(i)), L.num(v)) for i, v in enumerate(vals)]
    ticks = []
    for h in day.hours:
        if h["hour"] % 3 == 0 and (not ticks or ticks[-1][1] != "%02d" % h["hour"]):
            ticks.append((h["start"], "%02d" % h["hour"]))
    aria = L["chart_aria"].format(date=aria_date, min=L.num(min(vals)), max=L.num(max(vals)))
    return bar_chart(vals, ticks, aria, fmt_axis(L), titles=titles, band=band)


def legend(L, neg=False):
    items = [("lo", L["legend_low"]), ("mid", L["legend_mid"]), ("hi", L["legend_high"])]
    if neg:
        items.append(("neg", L["legend_neg"]))
    return '<p class="legend">%s</p>' % "".join('<span><i class="%s"></i>%s</span>' % (c, escape(t)) for c, t in items)


def windows_table(L, day, link_html):
    rows = []
    for h, (i, avg, t) in sorted(day.windows().items()):
        a = day.local(i)
        b = local(t + h * 3600, day.tz)
        rows.append("<tr><td>%s</td><td>%s</td><td class=\"n\">%s</td></tr>" % (
            escape(L.hours_label(h)), escape(L.span(a, b)), L.num(ctv(avg))))
    return ('<section><h2>%s</h2><table class="t"><thead><tr><th>%s</th><th>%s</th><th class="n">%s</th></tr></thead>'
            '<tbody>%s</tbody></table><p class="note">%s</p></section>'
            % (escape(L["windows_title"]), escape(L["col_duration"]), escape(L["col_when"]), escape(L["col_avg"]),
               "".join(rows), L["windows_note"].format(link=link_html)))


def hourly_table(L, day, ref, ref_label):
    mx = max(abs(ctv(h["avg"])) for h in day.hours) or 1
    ref_by_key = {}
    if ref:
        for h in ref.hours:
            ref_by_key.setdefault(h["hour"], h["avg"])
    rows = []
    for h in day.hours:
        v = ctv(h["avg"])
        loc = local(h["t"], day.tz)
        end = local(h["t"] + 3600, day.tz)
        r = ref_by_key.get(h["hour"])
        cls = ' class="neg"' if v < 0 else ""
        rows.append('<tr data-t="%d"%s><td>%s</td><td class="n p"><i style="width:%d%%"></i>%s</td><td class="n r">%s</td></tr>'
                    % (h["t"], cls, escape(L.span(loc, end)), round(100 * abs(v) / mx), L.num(v),
                       L.num(ctv(r)) if r is not None else ""))
    return ('<section><h2>%s</h2><p class="note">%s</p><table class="t hours"><thead><tr><th>%s</th><th class="n">%s</th>'
            '<th class="n r">%s</th></tr></thead><tbody>%s</tbody></table></section>'
            % (escape(L["hourly_title"]), escape(L["hourly_note"]), escape(L["col_hour"]), escape(L["col_price"]),
               escape(ref_label), "".join(rows)))


def quarters_table(L, day):
    rows = []
    for h in day.hours:
        loc = local(h["t"], day.tz)
        cells = "".join('<td class="n%s">%s</td>' % (" neg" if p < 0 else "", L.num(ctv(p))) for p in h["q"])
        cells += "<td></td>" * (4 - len(h["q"]))
        rows.append("<tr><th>%s</th>%s</tr>" % (L.time(loc), cells))
    return ('<details class="quarters"><summary>%s</summary><table class="t q"><thead><tr><th></th>'
            '<th class="n">:00</th><th class="n">:15</th><th class="n">:30</th><th class="n">:45</th></tr></thead>'
            '<tbody>%s</tbody></table></details>' % (escape(L["quarters_summary"].replace("96", str(day.n))), "".join(rows)))


def price_explain(site, L, year):
    k = site["key"]
    if k == "nl":
        tax = ENERGY_TAX_NL.get(year)
        if tax:
            eb = L.num(tax["eur_kwh"] * 100, 3)
            s = ("Dit is de kale prijs van de day-aheadmarkt. Daar komen energiebelasting bij (%s ct/kWh in %d, "
                 'volgens de <a href="%s">Belastingdienst</a>), de opslag van je leverancier en btw over het geheel.'
                 % (eb, year, escape(tax["url"])))
        else:
            s = ("Dit is de kale prijs van de day-aheadmarkt. Daar komen energiebelasting, de opslag van je "
                 "leverancier en btw bij.")
        return s + (" Met een dynamisch contract, bijvoorbeeld bij Tibber, Frank Energie, Zonneplan of ANWB Energie, "
                    "betaal je per uur of per kwartier deze prijs plus die kosten.")
    if k == "be-nl":
        return ("Dit is de groothandelsprijs van de day-aheadmarkt voor België. Op je factuur komen er nettarieven, "
                "heffingen, de marge van je leverancier en btw bij. Een dynamisch contract volgt deze prijs per uur of "
                "per kwartier. Daarvoor heb je een digitale meter nodig.")
    if k == "be-fr":
        return ("C'est le prix de gros du marché day-ahead pour la Belgique. La facture y ajoute les tarifs de réseau, "
                "les taxes, la marge du fournisseur et la TVA. Un contrat dynamique suit ce prix heure par heure ou par "
                "quart d'heure, avec un compteur digital.")
    if k == "de":
        return ("Das ist der Börsenstrompreis am Day-Ahead-Markt für Deutschland und Luxemburg. Auf der Rechnung kommen "
                "Netzentgelte, Stromsteuer, Umlagen, der Aufschlag deines Anbieters und die Mehrwertsteuer dazu. "
                "Dynamische Tarife, etwa von Tibber oder Ostrom, rechnen stündlich oder viertelstündlich mit diesem "
                "Preis ab. Dafür brauchst du ein intelligentes Messsystem.")
    return ("Das ist der Börsenstrompreis am Day-Ahead-Markt für Österreich. Auf der Rechnung kommen Netzkosten, "
            "Abgaben, der Aufschlag deines Anbieters und die Umsatzsteuer dazu. Stündliche oder dynamische Tarife "
            "rechnen mit diesem Preis ab. Dafür brauchst du einen Smart Meter.")


def links_block(L, items):
    return ('<nav class="more" aria-label="%s"><h2>%s</h2><ul>%s</ul></nav>'
            % (escape(L["see_also"]), escape(L["see_also"]),
               "".join('<li><a href="%s"%s>%s</a></li>' % (p, (' hreflang="%s"' % hl) if hl else "", escape(t))
                       for t, p, hl in items)))


def other_country_links(site, kind):
    out = []
    names = COUNTRY_NAMES[site["lang"]]
    for s in SITES:
        if s["cc"] == site["cc"]:
            continue
        if s["key"] == "be-nl" and site["lang"] == "fr":
            continue
        if s["key"] == "be-fr" and site["lang"] != "fr":
            continue
        L2 = lang_of(s)
        lbl = {"today": L2["today_h1"], "tomorrow": L2["tomorrow_h1"]}.get(kind, L2["today_h1"])
        out.append((Lang(site["lang"]).colon(names[s["cc"]], lbl), site_path(s, kind if kind in ("today", "tomorrow") else "today"),
                    s["hreflang"]))
    return out
