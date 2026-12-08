"""Construction de chaque type de page."""
import datetime as dt
from html import escape
from zoneinfo import ZoneInfo

from . import stats
from .charts import bar_chart
from .data import QUARTER, ZONES
from .i18n import Lang
from .prose import ABOUT, ABOUT_UPDATED, GUIDE, GUIDE_UPDATED, HOME_EXPLAIN
from .render import (SITES, SITE_BY_KEY, LEGAL, LEGAL_UPDATED, COUNTRY_NAMES, ENERGY_TAX_NL, ad_slot, affiliate_box, breadcrumb_ld,
                     ctv, dataset_ld, day_chart, fmt_axis, hourly_table, lang_of, legend, links_block, local,
                     other_country_links, page_html, price_explain, quarters_table, site_path, tile, updated_text,
                     windows_table, cmp_words)


class Ctx:
    def __init__(self, now_utc, stores, state, zones_ok):
        self.now = now_utc
        self.stores = stores
        self.state = state
        self.zones_ok = zones_ok
        self.sites = [s for s in SITES if s["zone"] in zones_ok]
        self.pages = []  # dicts : path, html, lastmod (date ou None = hors sitemap)
        self._months = {}
        self._days = {}
        self._recent = {}

    def day(self, zone, date):
        """Jour complet (stats.Day) ou None, calculé une seule fois par build."""
        k = (zone, date)
        if k not in self._days:
            self._days[k] = stats.make_day(self.stores[zone], date)
        return self._days[k]

    def recent(self, zone):
        """Les 30 jours avant aujourd'hui (stats.Period), ou None si trop de trous."""
        if zone not in self._recent:
            self._recent[zone] = stats.recent(self.stores[zone], self.today(zone), lambda d: self.day(zone, d))
        return self._recent[zone]

    def today(self, zone):
        return self.now.astimezone(ZoneInfo(ZONES[zone])).date()

    def add(self, path, html, lastmod):
        self.pages.append({"path": path, "html": html, "lastmod": lastmod})

    def months(self, zone):
        """Mois publiables de la zone, du plus ancien au plus récent."""
        if zone not in self._months:
            st = self.stores[zone]
            today = self.today(zone)
            res = []
            for (y, m) in st.months():
                mo = stats.make_month(st, y, m, until=today, day=lambda d, z=zone: self.day(z, d))
                if mo.publishable:
                    res.append(mo)
            self._months[zone] = res
        return self._months[zone]


def alternates(ctx, kind, month=None):
    out = []
    for s in ctx.sites:
        if kind == "month":
            if not any(mo.key == month for mo in ctx.months(s["zone"])):
                continue
        out.append((s["hreflang"], site_path(s, kind, month)))
    paths = dict(out)
    if "nl-NL" in paths:
        out.append(("nl", paths["nl-NL"]))
    if "de-DE" in paths:
        out.append(("de", paths["de-DE"]))
    if kind == "today":
        out.append(("x-default", "/"))
    return out


def crumbs_for(site, L, *rest):
    return [(L["breadcrumb_home"], "/"), (site["country"], site["base"])] + list(rest)


def eur_span(L, x, cls):
    n = '<b class="%s">%s</b>' % (cls, L.num(x))
    return ("\u20ac\u00a0" + n) if L.lang == "nl" else (n + "\u00a0\u20ac")


def data_attrs(day_or_t0, prices_ct, tz, kind, extra=""):
    return ('data-t0="%d" data-tz="%s" data-kind="%s" data-p="%s"%s'
            % (day_or_t0, tz, kind, " ".join("%.2f" % v for v in prices_ct), extra))


def nb(text):
    """Espace insécable avant « ct » : le chiffre et l'unité restent sur la même ligne."""
    return text.replace(" ct", "\u00a0ct")


def hh(h):
    return "%02d:00" % h


def band_sentences(L, period):
    """Bloc de 3 heures le moins cher et le plus cher du profil moyen d'une période (mois, 30 jours)."""
    out = []
    lo = period.band()
    hi = period.band(cheapest=False)
    if lo:
        out.append(L["band_low"].format(a=hh(lo[0]), b=hh(lo[0] + stats.BAND_HOURS), avg=L.num(ctv(lo[1])),
                                        hits=lo[2], n=len(period.days)))
    if hi:
        out.append(L["band_high"].format(a=hh(hi[0]), b=hh(hi[0] + stats.BAND_HOURS), avg=L.num(ctv(hi[1]))))
    return out


def neg_sentence(L, period, key):
    if not period.neg_quarters:
        return L[key + "_none"]
    return L[key].format(n=L.duration_quarters(period.neg_quarters), days=L.n_days(period.neg_days))


def recent_short(L, kind, avg_ct, recent, prefix="recent_short_"):
    """Une phrase : le jour comparé à la moyenne des 30 derniers jours.

    prefix « recent_vs_ » : même phrase sans redonner la moyenne (elle vient d'être citée)."""
    ref = ctv(recent.avg)
    diff = avg_ct - ref
    if L.num(abs(diff)) == L.num(0):
        return L[prefix.replace("short", "same").replace("vs", "vs_same") + kind].format(avg=L.num(ref))
    return L[prefix + kind].format(diff=L.num(abs(diff)), dir=L["cheaper"] if diff < 0 else L["dearer"],
                                   avg=L.num(ref))


def recent_section(L, avg_ct, recent):
    """Section « les 30 derniers jours » de la page du jour : uniquement des chiffres tirés des données."""
    n = len(recent.days)
    s = [L["recent_avg"].format(start=L.date_short(recent.first), end=L.date_short(recent.last),
                                avg=L.num(ctv(recent.avg)),
                                gap=L["recent_gap"].format(n=n) if n < stats.RECENT_DAYS else ""),
         recent_short(L, "today", avg_ct, recent, "recent_vs_"),
         L["recent_days"].format(low=L.date_mid(recent.min_day.date), lowp=L.num(ctv(recent.min_day.avg)),
                                 high=L.date_mid(recent.max_day.date), highp=L.num(ctv(recent.max_day.avg)))]
    s += band_sentences(L, recent)
    s.append(neg_sentence(L, recent, "recent_neg"))
    return '<section class="recent"><h2>%s</h2><p>%s</p></section>' % (escape(L["recent_title"]), escape(nb(" ".join(s))))


# ------------------------------------------------------------------ jour (aujourd'hui, demain)

def page_day(ctx, site, kind):
    L = lang_of(site)
    zone = site["zone"]
    st = ctx.stores[zone]
    today = ctx.today(zone)
    target = today if kind == "today" else today + dt.timedelta(days=1)
    day = stats.make_day(st, target)
    ref = stats.make_day(st, target - dt.timedelta(days=1))
    week = stats.make_day(st, target - dt.timedelta(days=7))
    path = site_path(site, kind)
    h1 = L[kind + "_h1"]
    upd = updated_text(L, ctx.state.get("zones", {}).get(zone), st.tz)
    alts = alternates(ctx, kind)
    nav_crumb = crumbs_for(site, L) if kind == "today" else crumbs_for(site, L, (L["nav_tomorrow"], path))
    month_path = None
    mos = ctx.months(zone)
    if mos:
        month_path = (site_path(site, "month", mos[-1].key), L.month_year(*mos[-1].key))

    if day is None:
        return page_day_missing(ctx, site, L, kind, target, path, alts, nav_crumb, upd, month_path)

    when = L["when_today"] if kind == "today" else L["when_tomorrow"]
    lo, hi = day.min_h, day.max_h
    lo_t, hi_t = L.time(local(lo["t"], st.tz)), L.time(local(hi["t"], st.tz))
    avg = ctv(day.avg)
    date_s = L.date_short(target) + " " + str(target.year)
    title = L[kind + "_title"].format(date=date_s, country=site["country"])
    desc = L[kind + "_desc"].format(date=L.date_short(target), country=site["country_in"], avg=L.num(avg),
                                    low=lo_t, lowp=L.num(ctv(lo["avg"])), high=hi_t, highp=L.num(ctv(hi["avg"])))
    # phrases d'intro
    s = [L["intro_day"].format(when=when, avg=L.num(avg), low=lo_t, lowp=L.num(ctv(lo["avg"])), high=hi_t,
                               highp=L.num(ctv(hi["avg"])))]
    if ref:
        d1, w1 = cmp_words(L, avg - ctv(ref.avg))
        c = L["cmp_yesterday" if kind == "today" else "cmp_today"].format(diff=d1, dir=w1, ref=L.num(ctv(ref.avg)))
        if week:
            d2, w2 = cmp_words(L, avg - ctv(week.avg))
            c += " " + L["cmp_week"].format(diff=d2, dir=w2, ref=L.num(ctv(week.avg)), weekday=L.weekday(week.date))
        else:
            c += "."
        s.append(c)
    if day.neg_quarters:
        first = next(i for i, p in enumerate(day.q) if p < 0)
        s.append(L["neg_sentence"].format(n=L.duration_quarters(day.neg_quarters), first=L.time(day.local(first))))
    s.append(L["spread"].format(spread=L.num(ctv(hi["avg"] - lo["avg"]))))
    recent = ctx.recent(zone)
    recent_html = ""
    if recent and kind == "tomorrow":
        s.append(recent_short(L, "tomorrow", avg, recent))
    elif recent:
        recent_html = recent_section(L, avg, recent)

    tiles = []
    if kind == "today":
        tiles.append('<div class="tile now-tile"><span class="lbl">%s</span><span class="val" id="nowv"></span>'
                     '<span class="sub" id="nowt"></span></div>' % escape(L["tile_now"]))
    tiles.append(tile(L["tile_avg"], L.num(avg), escape(L["unit"])))
    tiles.append(tile(L["tile_low"], L.num(ctv(lo["avg"])), escape(L.span(local(lo["t"], st.tz), local(lo["t"] + 3600, st.tz))), "lo"))
    tiles.append(tile(L["tile_high"], L.num(ctv(hi["avg"])), escape(L.span(local(hi["t"], st.tz), local(hi["t"] + 3600, st.tz))), "hi"))

    best_link = '<a href="%s">%s</a>' % (site_path(site, "best"), escape(L["link_best"]))
    ref_label = L["col_yesterday"] if kind == "today" else L["col_today"]
    links = []
    if kind == "today":
        links.append((L["link_tomorrow"], site_path(site, "tomorrow"), None))
    else:
        links.append((L["link_today"], site_path(site, "today"), None))
    links.append((L["link_best"], site_path(site, "best"), None))
    if month_path:
        links.append((L["link_month"].format(month=month_path[1]), month_path[0], None))
    links.append((L["link_archive"], site_path(site, "archive"), None))
    links.append((L["link_guide"], LEGAL[site["legal"]]["guide"], None))
    links += other_country_links(site, kind)

    stale = ""
    if kind == "today":
        stale = '<p class="notice" id="stale" hidden>%s</p>' % escape(L["stale"].format(date=L.date_long(target)))
    body = (
        '<div class="wrap"><h1>%s</h1><p class="sub">%s · %s · %s</p>%s'
        '<div class="board">%s</div><p class="lead">%s</p><p class="upd">%s</p>%s%s'
        '<section><h2>%s</h2>%s%s</section>%s%s%s%s'
        '<section class="about"><h2>%s</h2><p>%s</p><p>%s</p><p>%s</p></section>%s%s</div>'
        % (escape(h1), escape(L.date_long(target)), escape(site["country"]), escape(L["price_kind"]), stale,
           "".join(tiles), escape(" ".join(s)), escape(upd), affiliate_box(site), ad_slot("top", L),
           escape(L["chart_title"]), day_chart(L, day, L.date_long(target)), legend(L, day.neg_quarters > 0),
           windows_table(L, day, best_link), hourly_table(L, day, ref, ref_label), quarters_table(L, day), recent_html,
           escape(L["about_title"]), price_explain(site, L, target.year), escape(L["publish_explain"]),
           escape(L["neg_explain"]), links_block(L, links), ad_slot("bottom", L)))
    ld = [breadcrumb_ld(nav_crumb),
          dataset_ld(title, desc, path, target.isoformat(), site["country"])]
    attrs = data_attrs(day.t0, [ctv(p) for p in day.q], st.tz, kind)
    html = page_html(site, L, path=path, title=title, desc=desc, body=body, alternates=alts, crumbs=nav_crumb,
                     ld=ld, nav=kind, main_attrs=attrs)
    ctx.add(path, html, today)


def page_day_missing(ctx, site, L, kind, target, path, alts, crumbs, upd, month_path):
    zone = site["zone"]
    st = ctx.stores[zone]
    today = ctx.today(zone)
    tday = stats.make_day(st, today)
    title = L[kind + "_title"].format(date=L.date_short(target) + " " + str(target.year), country=site["country"])
    if kind == "tomorrow" and tday:
        desc = L["tomorrow_desc_pending"].format(date=L.date_short(target), country=site["country_in"],
                                                 avg=L.num(ctv(tday.avg)))
        lo_t = L.time(local(tday.min_h["t"], st.tz))
        inner = ('<div class="pending"><h2>%s</h2><p>%s</p></div><p class="lead">%s</p><p class="upd">%s</p>%s'
                 '<section><h2>%s</h2>%s%s</section>'
                 % (escape(L["pending_h"]), escape(L["pending"].format(date=L.date_long(target))),
                    escape(L["pending_today"].format(avg=L.num(ctv(tday.avg)), low=lo_t)), escape(upd),
                    ad_slot("top", L), escape(L.colon(L["nav_today"], L.date_long(today))),
                    day_chart(L, tday, L.date_long(today)), legend(L, tday.neg_quarters > 0)))
        attrs = data_attrs(tday.t0, [ctv(p) for p in tday.q], st.tz, "today-ref")
    else:
        last = max((d for d in st.days if st.coverage(d) >= stats.MIN_DAY_COVERAGE), default=None)
        desc = L["missing_today"].format(date=L.date_long(last) if last else "")
        inner = '<div class="pending"><p>%s</p></div><p class="upd">%s</p>' % (escape(desc), escape(upd))
        attrs = ""
    links = [(L["link_today"] if kind == "tomorrow" else L["link_tomorrow"],
              site_path(site, "today" if kind == "tomorrow" else "tomorrow"), None),
             (L["link_best"], site_path(site, "best"), None)]
    if month_path:
        links.append((L["link_month"].format(month=month_path[1]), month_path[0], None))
    links += other_country_links(site, kind)
    body = ('<div class="wrap"><h1>%s</h1><p class="sub">%s · %s · %s</p>%s'
            '<section class="about"><h2>%s</h2><p>%s</p><p>%s</p></section>%s%s</div>'
            % (escape(L[kind + "_h1"]), escape(L.date_long(target)), escape(site["country"]), escape(L["price_kind"]),
               inner, escape(L["about_title"]), price_explain(site, L, target.year), escape(L["publish_explain"]),
               links_block(L, links), ad_slot("bottom", L)))
    html = page_html(site, L, path=path, title=title, desc=desc, body=body, alternates=alts, crumbs=crumbs,
                     ld=[breadcrumb_ld(crumbs)], nav=kind, main_attrs=attrs)
    ctx.add(path, html, today)


# ------------------------------------------------------------------ meilleurs moments

DEVICES = [("dev_wash", 2), ("dev_dish", 3), ("dev_ev", 4)]


def page_best(ctx, site):
    L = lang_of(site)
    zone = site["zone"]
    st = ctx.stores[zone]
    tz = st.tz
    today = ctx.today(zone)
    d0 = stats.make_day(st, today)
    if d0 is None:
        return
    d1 = stats.make_day(st, today + dt.timedelta(days=1))
    q = list(d0.q) + (list(d1.q) if d1 else [])
    t0 = d0.t0
    now_ts = int(ctx.now.timestamp())
    cur = max(0, (now_ts - t0) // QUARTER)
    if cur >= len(q) - 16:
        cur = max(0, len(q) - 16)
    w_today, w_tomorrow = L["nav_today"].lower(), L["nav_tomorrow"].lower()

    def lab(i, k):
        a = local(t0 + i * QUARTER, tz)
        b = local(t0 + (i + k) * QUARTER, tz)
        word = w_today if a.date() == today else w_tomorrow
        return "%s %s → %s" % (word, L.time(a), L.time(b))

    path = site_path(site, "best")
    from_s = L.time(local(t0 + cur * QUARTER, tz))
    sub = (L["best_sub"] if d1 else L["best_sub_today"]).format(country=site["country"], **{"from": '<span id="from">%s</span>' % from_s})
    rows = []
    ev = None
    for key, h in DEVICES:
        k = h * 4
        bw = stats.best_windows(q, t0, hours=(h,), start=cur).get(h)
        ww = stats.worst_window(q, k, start=cur)
        if not bw:
            continue
        if key == "dev_ev":
            ev = (bw, ww)
        a_ = local(t0 + bw[0] * QUARTER, tz)
        b_ = local(t0 + (bw[0] + k) * QUARTER, tz)
        rows.append('<tr data-k="%d"><td>%s<small>%s</small></td><td class="ws"><small class="wd">%s</small>'
                    '<span class="wt">%s → %s</span></td><td class="n"><span class="wa">%s</span><small>%s <span class="ww">%s</span></small></td></tr>'
                    % (k, escape(L[key]), escape(L.hours_label(h)),
                       escape(w_today if a_.date() == today else w_tomorrow), L.time(a_), L.time(b_),
                       L.num(ctv(bw[1])), escape(L["col_saving"]), L.num(ctv(ww[1])) if ww else ""))
    table = ('<table class="t best"><thead><tr><th>%s</th><th>%s</th><th class="n">%s</th></tr></thead>'
             '<tbody>%s</tbody></table>' % (escape(L["col_device"]), escape(L["col_start"]), escape(L["col_avg"]),
                                             "".join(rows)))
    # en journée
    dw = stats.best_window_between(q, t0, tz, 8, 7, 22, start=cur)
    if dw:
        day_html = ('<p data-k="8" data-a="7" data-b="22">%s</p>'
                    % L["day_note"].format(start='<b class="ws">%s</b>' % escape(lab(dw[0], 8)),
                                           avg='<b class="wa">%s</b>' % L.num(ctv(dw[1]))))
    else:
        day_html = "<p>%s</p>" % escape(L["day_none"])
    # voiture
    ev_html = ""
    if ev:
        (bi, bavg, _), ww = ev
        ev_html = ('<section><h2>%s</h2><p data-k="16">%s</p></section>'
                   % (escape(L["ev_title"]), L["ev_note"].format(best=eur_span(L, ctv(bavg) * 0.4, "eb"),
                                                                 worst=eur_span(L, ctv(ww[1]) * 0.4, "ex"))))
    # pompe à chaleur : 6 heures les moins chères
    hours = []
    for d in (d0, d1):
        if not d:
            continue
        for h in d.hours:
            if h["t"] + 3600 > now_ts:
                hours.append(h)
    cheap = sorted(sorted(hours, key=lambda h: h["avg"])[:6], key=lambda h: h["t"])
    hp_items = "".join('<li data-t="%d"><span>%s %s</span><b>%s</b></li>'
                       % (h["t"], escape(w_today if local(h["t"], tz).date() == today else w_tomorrow),
                          escape(L.span(local(h["t"], tz), local(h["t"] + 3600, tz))), L.num(ctv(h["avg"])))
                       for h in cheap)
    # graphique aujourd'hui + demain, bande sur le meilleur créneau voiture
    vals = [ctv(p) for p in q]
    ticks = []
    for i in range(len(q)):
        a = local(t0 + i * QUARTER, tz)
        if a.minute == 0 and a.hour % 6 == 0:
            lbl = w_tomorrow if (a.hour == 0 and i > 0) else "%02d" % a.hour
            ticks.append((i, lbl))
    titles = ["%s %s  %s" % (w_today if local(t0 + i * QUARTER, tz).date() == today else w_tomorrow,
                             L.time(local(t0 + i * QUARTER, tz)), L.num(v)) for i, v in enumerate(vals)]
    band = (ev[0][0], ev[0][0] + 16) if ev else None
    chart = bar_chart(vals, ticks, L["best_chart_aria"], fmt_axis(L), titles=titles, band=band)

    title = L["best_title"].format(country=site["country"])
    desc = L["best_desc"].format(country=site["country_in"])
    crumbs = crumbs_for(site, L, (L["best_crumb"], path))
    links = [(L["link_today"], site_path(site, "today"), None), (L["link_tomorrow"], site_path(site, "tomorrow"), None),
             (L["link_archive"], site_path(site, "archive"), None)]
    body = ('<div class="wrap"><h1>%s</h1><p class="sub">%s</p>%s<p class="lead">%s</p>'
            '<section><h2>%s</h2>%s<h3>%s</h3>%s</section>%s%s'
            '<section><h2>%s</h2><p>%s</p><h3>%s</h3><ol class="hours-list">%s</ol></section>'
            '<section><h2>%s</h2>%s%s</section>'
            '<section class="about"><h2>%s</h2><p>%s</p></section>%s%s</div>'
            % (escape(L["best_h1"]), sub, affiliate_box(site), escape(L["best_intro"]),
               escape(L["windows_title"]), table, escape(L["day_title"]), day_html, ad_slot("top", L), ev_html,
               escape(L["hp_title"]), escape(L["hp_note"]), escape(L["hp_list"]), hp_items,
               escape(L["best_chart_title"] if d1 else L["chart_title"]), chart, legend(L, min(vals) < 0),
               escape(L["about_title"]), price_explain(site, L, today.year), links_block(L, links), ad_slot("bottom", L)))
    attrs = data_attrs(t0, vals, tz, "best", ' data-w0="%s" data-w1="%s"' % (escape(w_today), escape(w_tomorrow)))
    html = page_html(site, L, path=path, title=title, desc=desc, body=body, alternates=alternates(ctx, "best"),
                     crumbs=crumbs, ld=[breadcrumb_ld(crumbs)], nav="best", main_attrs=attrs)
    ctx.add(path, html, today)


# ------------------------------------------------------------------ mois

def page_month(ctx, site, mo, prev, nxt, year_ago):
    L = lang_of(site)
    zone = site["zone"]
    st = ctx.stores[zone]
    tz = st.tz
    today = ctx.today(zone)
    y, m = mo.key
    mname = L.month_year(y, m)
    path = site_path(site, "month", mo.key)
    current = (y, m) == (today.year, today.month)
    last_day = mo.days[-1].date
    avg = ctv(mo.avg)
    lo_d, hi_d = mo.min_day, mo.max_day
    title = L["month_title"].format(month=mname, country=site["country"])
    desc = L["month_desc"].format(month=mname, country=site["country_in"], avg=L.num(avg), n=len(mo.days),
                                  low=L.date_short(lo_d.date), lowp=L.num(ctv(lo_d.avg)),
                                  high=L.date_short(hi_d.date), highp=L.num(ctv(hi_d.avg)))
    s = [L["month_intro_current" if current else "month_intro_past"].format(
        month=mname, avg=L.num(avg), until=L.date_mid(last_day), low=L.date_mid(lo_d.date), lowp=L.num(ctv(lo_d.avg)),
        high=L.date_mid(hi_d.date), highp=L.num(ctv(hi_d.avg)))]
    if prev:
        dd, w = cmp_words(L, avg - ctv(prev.avg))
        s.append(L["month_cmp"].format(diff=dd, dir=w, other=L.month_year(*prev.key), ref=L.num(ctv(prev.avg))))
    if year_ago:
        dy, wy = cmp_words(L, avg - ctv(year_ago.avg))
        s.append(L["month_cmp_year"].format(other=L.month_year(*year_ago.key), ref=L.num(ctv(year_ago.avg)),
                                            diff=dy, dir=wy))
    facts = [neg_sentence(L, mo, "month_neg")]
    (dlo, (ilo, plo)), (dhi, (ihi, phi)) = mo.min_q, mo.max_q
    facts.append(L["month_extreme"].format(low=L.num(ctv(plo)) + " ct", lowd=L.date_short(dlo.date), lowt=L.time(dlo.local(ilo)),
                                        high=L.num(ctv(phi)) + " ct", highd=L.date_short(dhi.date), hight=L.time(dhi.local(ihi))))
    if mo.weekend_avg is not None and mo.weekday_avg is not None:
        facts.append(L["month_weekend"].format(we=L.num(ctv(mo.weekend_avg)), wd=L.num(ctv(mo.weekday_avg))))
    tiles = [tile(L["tile_avg_month"], L.num(avg), escape(L["unit"])),
             tile(L["tile_low_day"], L.num(ctv(lo_d.avg)), escape(L.date_short(lo_d.date)), "lo"),
             tile(L["tile_high_day"], L.num(ctv(hi_d.avg)), escape(L.date_short(hi_d.date)), "hi"),
             tile(L["tile_neg"], escape(L.duration_quarters(mo.neg_quarters)), "", "neg")]
    # graphique par jour
    first = dt.date(y, m, 1)
    ndays = ((first.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - first).days
    by_date = {d.date: d for d in mo.days}
    vals = [ctv(by_date[first + dt.timedelta(days=i)].avg) if (first + dt.timedelta(days=i)) in by_date else None
            for i in range(ndays)]
    ticks = [(i, str(i + 1)) for i in range(ndays) if (i + 1) in (1, 5, 10, 15, 20, 25, 30)]
    titles = ["%s  %s" % (L.date_short(first + dt.timedelta(days=i)), L.num(v) if v is not None else "")
              for i, v in enumerate(vals)]
    chart_days = bar_chart(vals, ticks, L["month_chart_aria"].format(month=mname), fmt_axis(L), titles=titles)
    # profil horaire
    pvals = [ctv(v) for _, v in mo.profile]
    pticks = [(i, "%02d" % h) for i, (h, _) in enumerate(mo.profile) if h % 3 == 0]
    ptitles = ["%02d:00  %s" % (h, L.num(ctv(v))) for h, v in mo.profile]
    chart_prof = bar_chart(pvals, pticks, L["profile_aria"].format(month=mname), fmt_axis(L), titles=ptitles,
                           height_class="short")
    plo = min(mo.profile, key=lambda x: x[1])
    phi_ = max(mo.profile, key=lambda x: x[1])
    pnote = " ".join([L["profile_note"].format(month=mname, low="%02d:00" % plo[0], lowp=L.num(ctv(plo[1])),
                                               high="%02d:00" % phi_[0], highp=L.num(ctv(phi_[1])))]
                     + band_sentences(L, mo))
    # tableau des jours
    rows = []
    for d in reversed(mo.days):
        rows.append('<tr><td>%s</td><td class="n">%s</td><td class="n two"><small>%s</small>%s</td>'
                    '<td class="n two"><small>%s</small>%s</td><td class="n">%s</td></tr>'
                    % (escape(L.date_day(d.date)), L.num(ctv(d.avg)), L.time(local(d.min_h["t"], tz)),
                       L.num(ctv(d.min_h["avg"])), L.time(local(d.max_h["t"], tz)), L.num(ctv(d.max_h["avg"])),
                       L.hours_dec(d.neg_quarters) if d.neg_quarters else ""))
        if not mo.neg_quarters:
            rows[-1] = rows[-1].replace('<td class="n"></td></tr>', '</tr>')
    missing = []
    dd_ = first
    while dd_.month == m and dd_ <= min(today, last_day if not current else today):
        if dd_ not in by_date:
            missing.append(L.date_short(dd_))
        dd_ += dt.timedelta(days=1)
    missing_html = ('<p class="note">%s</p>' % escape(L["month_missing"].format(days=", ".join(missing)))) if missing else ""
    csv_path = "/data/%s/%04d-%02d.csv" % (zone, y, m)
    nav_m = []
    if prev:
        nav_m.append('<a rel="prev" href="%s">%s</a>' % (site_path(site, "month", prev.key),
                                                        escape(L.colon(L["prev_month"], L.month_year(*prev.key)))))
    if nxt:
        nav_m.append('<a rel="next" href="%s">%s</a>' % (site_path(site, "month", nxt.key),
                                                        escape(L.colon(L["next_month"], L.month_year(*nxt.key)))))
    links = [(L["link_archive"], site_path(site, "archive"), None), (L["link_today"], site_path(site, "today"), None)]
    for s2 in ctx.sites:
        if s2["cc"] != site["cc"] and any(x.key == mo.key for x in ctx.months(s2["zone"])) and \
                not (s2["cc"] == "BE" and s2["lang"] != site["lang"] and site["lang"] in ("nl", "fr")) and \
                not (s2["key"] == "be-fr" and site["lang"] != "fr"):
            L2 = lang_of(s2)
            links.append((L.colon(COUNTRY_NAMES[site["lang"]][s2["cc"]], L2["month_h1"].format(month=L2.month_year(y, m))),
                          site_path(s2, "month", mo.key), s2["hreflang"]))
    crumbs = crumbs_for(site, L, (L["nav_months"], site_path(site, "archive")), (mname, path))
    body = ('<div class="wrap"><h1>%s</h1><p class="sub">%s</p><div class="board">%s</div><p class="lead">%s</p><p class="lead">%s</p>%s'
            '<section><h2>%s</h2>%s%s</section>'
            '<section><h2>%s</h2>%s<p class="lead">%s</p></section>'
            '<section><h2>%s</h2><table class="t days"><thead><tr><th>%s</th><th class="n">%s</th><th class="n">%s</th>'
            '<th class="n">%s</th>%s</tr></thead><tbody>%s</tbody></table>%s'
            '<p class="csv"><a href="%s" download>%s</a></p></section>'
            '<nav class="pager">%s</nav>'
            '<section class="about"><h2>%s</h2><p>%s</p></section>%s%s</div>'
            % (escape(L["month_h1"].format(month=mname)), escape(L["month_sub"].format(country=site["country"])),
               "".join(tiles), escape(" ".join(s)), escape(nb(" ".join(facts))), ad_slot("top", L),
               escape(L["month_chart_title"]), chart_days, legend(L, any(v is not None and v < 0 for v in vals)),
               escape(L["profile_title"]), chart_prof, escape(nb(pnote)),
               escape(L["days_title"]), escape(L["col_date"]), escape(L["col_avg"]), escape(L["col_low_hour"]),
               escape(L["col_high_hour"]), ('<th class="n">%s</th>' % escape(L["col_neg_h"])) if mo.neg_quarters else "",
               "".join(rows), missing_html,
               csv_path, escape(L["csv_link"].format(month=mname)), "".join(nav_m),
               escape(L["about_title"]), price_explain(site, L, y), links_block(L, links), ad_slot("bottom", L)))
    ld = [breadcrumb_ld(crumbs),
          dataset_ld(title, desc, path, "%s/%s" % (mo.days[0].date.isoformat(), last_day.isoformat()),
                     site["country"], csv_path)]
    html = page_html(site, L, path=path, title=title, desc=desc, body=body, alternates=alternates(ctx, "month", mo.key),
                     crumbs=crumbs, ld=ld, nav="archive")
    ctx.add(path, html, last_day)
    return csv_path


# ------------------------------------------------------------------ historique

def page_archive(ctx, site):
    L = lang_of(site)
    zone = site["zone"]
    mos = ctx.months(zone)
    if not mos:
        return
    path = site_path(site, "archive")
    first, last = mos[0], mos[-1]
    title = L["archive_title"].format(country=site["country"])
    desc = L["archive_desc"].format(country=site["country_in"], first=L.month_year(*first.key),
                                    last=L.month_year(*last.key).capitalize(), avg=L.num(ctv(last.avg)))
    rows = []
    for mo in reversed(mos):
        rows.append('<tr><td><a href="%s">%s</a></td><td class="n">%s</td><td class="n two"><small>%s</small>%s</td>'
                    '<td class="n two"><small>%s</small>%s</td><td class="n">%s</td></tr>'
                    % (site_path(site, "month", mo.key), escape(L.month_year(*mo.key)), L.num(ctv(mo.avg)),
                       escape(L.date_abbr(mo.min_day.date)), L.num(ctv(mo.min_day.avg)),
                       escape(L.date_abbr(mo.max_day.date)), L.num(ctv(mo.max_day.avg)),
                       L.hours_dec(mo.neg_quarters) if mo.neg_quarters else ""))
    vals = [ctv(mo.avg) for mo in mos]
    ticks = [(i, L.month_abbr(mo.month) + ((" %02d" % (mo.year % 100)) if (mo.month == 1 or i == 0) else ""))
             for i, mo in enumerate(mos) if (len(mos) - 1 - i) % 3 == 0]
    titles = ["%s  %s" % (L.month_year(*mo.key), L.num(ctv(mo.avg))) for mo in mos]
    chart = bar_chart(vals, ticks, L["archive_chart_aria"], fmt_axis(L), titles=titles)
    # mois terminés seulement : le mois en cours n'est pas comparé
    today = ctx.today(zone)
    done = [mo for mo in mos if mo.key != (today.year, today.month)]
    facts = ""
    if len(done) >= 2:
        lo_m = min(done, key=lambda mo: mo.avg)
        hi_m = max(done, key=lambda mo: mo.avg)
        facts = L["archive_facts"].format(
            first=L.month_year(*done[0].key), last=L.month_year(*done[-1].key),
            low=L.month_year(*lo_m.key), lowp=L.num(ctv(lo_m.avg)), high=L.month_year(*hi_m.key),
            highp=L.num(ctv(hi_m.avg)), neg=L.duration_quarters(sum(mo.neg_quarters for mo in done)))
    # comparaison des pays
    zones = []
    for cc, zn in (("NL", "NL"), ("BE", "BE"), ("DE", "DE-LU"), ("AT", "AT")):
        if zn in ctx.zones_ok:
            zones.append((cc, {mo.key: mo for mo in ctx.months(zn)}))
    head = "".join('<th class="n%s" title="%s">%s</th>' % (" me" if cc == site["cc"] else "",
                                                           escape(COUNTRY_NAMES[site["lang"]][cc]), cc) for cc, _ in zones)
    crow = []
    for mo in reversed(mos):
        crow.append("<tr><td>%s</td>%s</tr>" % (escape(L.month_year(*mo.key)), "".join(
            '<td class="n%s">%s</td>' % (" me" if cc == site["cc"] else "",
                                         L.num(ctv(mm[mo.key].avg)) if mo.key in mm else "") for cc, mm in zones)))
    crumbs = crumbs_for(site, L, (L["nav_months"], path))
    body = ('<div class="wrap"><h1>%s</h1><p class="sub">%s · %s</p><p class="lead">%s</p>'
            '<section>%s%s</section>%s'
            '<section><table class="t months"><thead><tr><th>%s</th><th class="n">%s</th><th class="n">%s</th>'
            '<th class="n">%s</th><th class="n">%s</th></tr></thead><tbody>%s</tbody></table></section>'
            '<section><h2>%s</h2><p class="note">%s</p><table class="t cmp"><thead><tr><th>%s</th>%s</tr></thead>'
            '<tbody>%s</tbody></table></section>'
            '<section class="about"><h2>%s</h2><p>%s</p></section>%s</div>'
            % (escape(L["archive_h1"]), escape(site["country"]), escape(L["price_kind"]),
               escape(" ".join(x for x in (L["archive_intro"].format(
                   country=site["country_in"], first=L.month_year(*first.key), last=L.month_year(*last.key)), facts) if x)),
               chart, legend(L, min(vals) < 0), ad_slot("top", L),
               escape(L["col_month"]), escape(L["col_avg"]), escape(L["tile_low_day"]), escape(L["tile_high_day"]),
               escape(L["col_neg_h"]), "".join(rows),
               escape(L["countries_title"]), escape(L["countries_note"]), escape(L["col_month"]), head, "".join(crow),
               escape(L["about_title"]), price_explain(site, L, last.year), ad_slot("bottom", L)))
    html = page_html(site, L, path=path, title=title, desc=desc, body=body, alternates=alternates(ctx, "archive"),
                     crumbs=crumbs, ld=[breadcrumb_ld(crumbs)], nav="archive")
    ctx.add(path, html, max(mo.days[-1].date for mo in mos))


# ------------------------------------------------------------------ racine

def page_home(ctx):
    rows = []
    lastmod = None
    for s in ctx.sites:
        L = lang_of(s)
        st = ctx.stores[s["zone"]]
        today = ctx.today(s["zone"])
        lastmod = today
        d0 = ctx.day(s["zone"], today)
        d1 = ctx.day(s["zone"], today + dt.timedelta(days=1))
        lang_name = {"nl": "Nederlands", "fr": "Français", "de": "Deutsch"}[s["lang"]]
        facts = []
        for kind, d in (("today", d0), ("tomorrow", d1)):
            if d is None:
                continue  # demain pas encore publié : la colonne « Morgen » dit déjà vers quelle heure
            facts.append(L["home_%s_hours" % kind].format(
                low=L.span(local(d.min_h["t"], st.tz), local(d.min_h["t"] + 3600, st.tz)), lowp=L.num(ctv(d.min_h["avg"])),
                high=L.span(local(d.max_h["t"], st.tz), local(d.max_h["t"] + 3600, st.tz)), highp=L.num(ctv(d.max_h["avg"]))))
        recent = ctx.recent(s["zone"])
        if d0 and recent:
            facts.append(recent_short(L, "today", ctv(d0.avg), recent))
        more = [(L["nav_tomorrow"], site_path(s, "tomorrow")), (L["nav_best"], site_path(s, "best"))]
        if ctx.months(s["zone"]):
            more.append((L["nav_months"], site_path(s, "archive")))
        rows.append(
            '<li lang="%s"><a class="row" href="%s" hreflang="%s"><span class="cn">%s<small>%s</small></span>'
            '<span class="pv"><small>%s</small>%s</span><span class="pv"><small>%s</small>%s</span></a>'
            '<p class="cx">%s</p><p class="lk">%s</p></li>'
            % (s["hreflang"], s["base"], s["hreflang"], escape(s["country"]), escape(lang_name),
               escape(L["nav_today"]), L.num(ctv(d0.avg)) if d0 else "", escape(L["nav_tomorrow"]),
               L.num(ctv(d1.avg)) if d1 else '<span class="na">%s</span>' % escape(L["home_pending"]),
               escape(nb(" ".join(facts))),
               "".join('<a href="%s">%s</a>' % (p, escape(t)) for t, p in more)))
    explain = []
    for lang in ("nl", "fr", "de"):
        E = HOME_EXPLAIN[lang]
        L = Lang(lang)
        lg = LEGAL[lang]
        explain.append('<section lang="%s"><h2>%s</h2>%s<p class="lk"><a href="%s">%s</a><a href="%s">%s</a></p></section>'
                       % (lang, E["title"], E["body"], lg["guide"], escape(E["more"]), lg["about"],
                          escape(L["about_link"])))
    title = "Stroomprijs, prix de l'électricité, Strompreis per uur: NL, BE, DE, AT"
    desc = ("Day-ahead stroomprijs per uur en per kwartier voor Nederland en België. Prix de l'électricité heure par "
            "heure en Belgique. Strompreis pro Stunde in Deutschland und Österreich.")
    alts = alternates(ctx, "today")
    body = ('<div class="wrap home"><h1><span lang="nl">Stroomprijs</span> · <span lang="fr">Prix de l\'électricité</span>'
            ' · <span lang="de">Strompreis</span></h1>'
            '<p class="sub">Day-ahead, ct/kWh · <span lang="nl">gemiddelde van de dag</span> · '
            '<span lang="fr">moyenne du jour</span> · <span lang="de">Tagesmittel</span></p>'
            '<ul class="countries">%s</ul><div class="explain">%s</div></div>' % ("".join(rows), "".join(explain)))
    html = page_html(None, None, path="/", title=title, desc=desc, body=body, alternates=alts, crumbs=None)
    ctx.add("/", html, lastmod)


# ------------------------------------------------------------------ guide et « à propos » (une page par langue)

def year_facts(ctx, lang):
    """Phrases sur les 12 derniers mois terminés, pour chaque zone publiée. Renvoie (première, dernière date, html)."""
    L = Lang(lang)
    ref = ctx.today("BE")
    end = ref.replace(day=1) - dt.timedelta(days=1)          # dernier jour du mois écoulé
    start = dt.date(end.year, 1, 1) if end.month == 12 else dt.date(end.year - 1, end.month + 1, 1)
    paras = []
    for cc, zone, key in (("NL", "NL", "nl"), ("BE", "BE", "be-fr" if lang == "fr" else "be-nl"),
                          ("DE", "DE-LU", "de"), ("AT", "AT", "at")):
        if zone not in ctx.zones_ok:
            continue
        per = stats.make_period(ctx.stores[zone], start, end, lambda d, z=zone: ctx.day(z, d))
        if len(per.days) < 300:
            continue
        country = '<a href="%s">%s</a>' % (SITE_BY_KEY[key]["base"], escape(COUNTRY_NAMES[lang][cc]))
        parts = [escape(L["year_line"].format(country="@@country@@", avg=L.num(ctv(per.avg)))).replace("@@country@@", country),
                 escape(neg_sentence(L, per, "year_neg"))]
        for season, months in (("winter", (12, 1, 2)), ("summer", (6, 7, 8))):
            sub = stats.Period([d for d in per.days if d.date.month in months])
            if len(sub.days) < 60:
                continue
            lo, hi = sub.band(), sub.band(cheapest=False)
            parts.append(escape(L["year_" + season].format(
                la=hh(lo[0]), lb=hh(lo[0] + stats.BAND_HOURS), lp=L.num(ctv(lo[1])),
                ha=hh(hi[0]), hb=hh(hi[0] + stats.BAND_HOURS), hp=L.num(ctv(hi[1])))))
        paras.append("<p>%s</p>" % nb(" ".join(parts)))
    return start, end, "".join(paras)


def page_info(ctx, lang, which):
    """Guide ou page « à propos » d'une langue, reliés entre langues par hreflang comme les pages légales."""
    lg = LEGAL[lang]
    site = SITE_BY_KEY[lg["site"]]
    L = lang_of(site)
    T = (GUIDE if which == "guide" else ABOUT)[lang]
    path = lg[which]
    alts = [(x, LEGAL[x][which]) for x in ("nl", "fr", "de")]
    crumbs = crumbs_for(site, L, (T["crumb"], path))
    lastmod = ABOUT_UPDATED
    if which == "guide":
        tax = ""
        year = ctx.today("NL").year
        if T["tax"] and ENERGY_TAX_NL.get(year):
            t = ENERGY_TAX_NL[year]
            tax = T["tax"].format(eb=L.num(t["eur_kwh"] * 100, 3), year=year, url=escape(t["url"]))
        start, end, facts = year_facts(ctx, lang)
        data = ""
        if facts:
            data = ('<h2>%s</h2><p class="note">%s</p>%s'
                    % (escape(T["year_title"]), escape(T["year_note"].format(first=L.month_year(start.year, start.month),
                                                                             last=L.month_year(end.year, end.month))),
                       facts))
            lastmod = max(GUIDE_UPDATED, end)
        else:
            lastmod = GUIDE_UPDATED
        body = ('<div class="wrap prose"><h1>%s</h1><p class="lead">%s</p>%s%s<p class="see">%s</p></div>'
                % (escape(T["h1"]), escape(T["lead"]), T["body"].replace("{tax}", tax), data, T["see"]))
    else:
        body = '<div class="wrap prose"><h1>%s</h1>%s</div>' % (escape(T["h1"]), T["body"])
    html = page_html(site, L, path=path, title=T["title"], desc=T["desc"], body=body, alternates=alts, crumbs=crumbs,
                     ld=[breadcrumb_ld(crumbs)])
    ctx.add(path, html, lastmod)


# ------------------------------------------------------------------ légal

LEGAL_TEXT = {
    "nl": {
        "legal_title": "Colofon",
        "legal_body": """
<h2>Uitgever</h2>
<p>Maxime Silla Pellicer, eenmanszaak naar Frans recht (entrepreneur individuel), handelsnaam Sillapps.<br>
19 Rue des Causses, 91940 Les Ulis, Frankrijk.<br>
SIREN 843 074 303. Btw-nummer FR10843074303.<br>
Contact: <a href="mailto:contact@sillapps.com">contact@sillapps.com</a></p>
<p>Verantwoordelijk voor de inhoud: Maxime Silla Pellicer.</p>
<h2>Hosting</h2>
<p>GitHub Inc., 88 Colin P Kelly Jr St, San Francisco, CA 94107, Verenigde Staten.</p>
<h2>Gegevens</h2>
<p>Prijzen: Bundesnetzagentur | SMARD.de, via Energy-Charts (Fraunhofer ISE), licentie
<a href="https://creativecommons.org/licenses/by/4.0/deed.nl">CC BY 4.0</a>. Wij rekenen de prijzen om van EUR/MWh naar ct/kWh
en berekenen gemiddelden per uur, dag en maand.</p>
<p>Deze site is onafhankelijk en niet officieel. Er is geen band met de Bundesnetzagentur, Fraunhofer ISE, de energiebeurs
of een energieleverancier. De prijzen zijn kale marktprijzen. Je eigen tarief hangt af van je contract.
We doen ons best, maar kunnen fouten of vertraging in de gegevens niet uitsluiten.</p>
<h2>Lettertype</h2>
<p>IBM Plex, onder de SIL Open Font License 1.1.</p>""",
        "privacy_title": "Privacy",
        "privacy_body": """
<h2>Advertenties van Google</h2>
<p>Deze site toont advertenties van Google AdSense. Google en zijn partners kunnen cookies of andere identificatoren
op je apparaat plaatsen en lezen om advertenties te tonen en te meten. Gepersonaliseerde advertenties zie je alleen als je
daarvoor toestemming geeft in de melding van Google.</p>
<p>Rechtsgrond: je toestemming (artikel 6, lid 1, onder a, AVG).</p>
<p>Je kunt je keuze op elk moment intrekken of wijzigen met de knop „Cookies beheren” onderaan elke pagina.</p>
<p>Hoe Google gegevens gebruikt op sites van partners:
<a href="https://policies.google.com/technologies/partner-sites">policies.google.com/technologies/partner-sites</a>.</p>
<h2>Wat deze site zelf doet</h2>
<p>De site zelf verzamelt geen persoonsgegevens en gebruikt geen andere trackers of statistiekdiensten.
Er is geen formulier en geen account.</p>
<h2>Hosting</h2>
<p>De site staat op GitHub Pages. GitHub registreert het IP-adres van bezoekers om de dienst te beveiligen en te laten
werken. Zie de <a href="https://docs.github.com/nl/site-policy/privacy-policies/github-general-privacy-statement">privacyverklaring van GitHub</a>.</p>
<h2>Verantwoordelijke en contact</h2>
<p>Maxime Silla Pellicer (Sillapps), 19 Rue des Causses, 91940 Les Ulis, Frankrijk,
<a href="mailto:contact@sillapps.com">contact@sillapps.com</a>.</p>
<h2>Klachten</h2>
<p>De toezichthouder is de Franse CNIL: 3 Place de Fontenoy, TSA 80715, 75334 Paris Cedex 07, Frankrijk,
<a href="https://www.cnil.fr/">www.cnil.fr</a>.</p>""",
        "updated": "Laatst bijgewerkt: {d}.",
    },
    "fr": {
        "legal_title": "Mentions légales",
        "legal_body": """
<h2>Éditeur</h2>
<p>Maxime Silla Pellicer, entrepreneur individuel, nom commercial Sillapps.<br>
19 Rue des Causses, 91940 Les Ulis, France.<br>
SIREN 843 074 303. N° de TVA intracommunautaire FR10843074303.<br>
Contact : <a href="mailto:contact@sillapps.com">contact@sillapps.com</a></p>
<p>Directeur de la publication : Maxime Silla Pellicer.</p>
<h2>Hébergeur</h2>
<p>GitHub Inc., 88 Colin P Kelly Jr St, San Francisco, CA 94107, États-Unis.</p>
<h2>Données</h2>
<p>Prix : Bundesnetzagentur | SMARD.de, via Energy-Charts (Fraunhofer ISE), licence
<a href="https://creativecommons.org/licenses/by/4.0/deed.fr">CC BY 4.0</a>. Les prix sont convertis de EUR/MWh en ct/kWh,
et les moyennes par heure, par jour et par mois sont calculées par ce site.</p>
<p>Ce site est indépendant et non officiel. Il n'a aucun lien avec la Bundesnetzagentur, le Fraunhofer ISE, la bourse de
l'électricité ou un fournisseur. Les prix affichés sont des prix de gros. Le prix payé dépend du contrat.
Des erreurs ou des retards dans les données restent possibles.</p>
<h2>Police de caractères</h2>
<p>IBM Plex, sous licence SIL Open Font License 1.1.</p>""",
        "privacy_title": "Confidentialité",
        "privacy_body": """
<h2>Annonces Google</h2>
<p>Ce site affiche des annonces Google AdSense. Google et ses partenaires peuvent déposer et lire des cookies ou d'autres
identifiants sur l'appareil pour diffuser les annonces et en mesurer les résultats. Les annonces ne sont personnalisées
qu'avec le consentement donné dans le message de Google.</p>
<p>Base légale : le consentement (article 6, paragraphe 1, point a, du RGPD).</p>
<p>Ce choix peut être retiré ou modifié à tout moment avec le bouton « Gérer les cookies » en bas de chaque page.</p>
<p>Utilisation des données par Google sur les sites partenaires :
<a href="https://policies.google.com/technologies/partner-sites">policies.google.com/technologies/partner-sites</a>.</p>
<h2>Ce que fait le site lui-même</h2>
<p>Le site lui-même ne collecte aucune donnée personnelle et n'utilise aucun autre traceur ni outil de statistiques.
Il n'y a ni formulaire ni compte.</p>
<h2>Hébergement</h2>
<p>Le site est hébergé par GitHub Pages. GitHub enregistre l'adresse IP des visiteurs pour la sécurité et le bon
fonctionnement du service. Voir la <a href="https://docs.github.com/fr/site-policy/privacy-policies/github-general-privacy-statement">déclaration de confidentialité de GitHub</a>.</p>
<h2>Responsable et contact</h2>
<p>Maxime Silla Pellicer (Sillapps), 19 Rue des Causses, 91940 Les Ulis, France,
<a href="mailto:contact@sillapps.com">contact@sillapps.com</a>.</p>
<h2>Réclamation</h2>
<p>Autorité de contrôle : CNIL, 3 Place de Fontenoy, TSA 80715, 75334 Paris Cedex 07,
<a href="https://www.cnil.fr/">www.cnil.fr</a>.</p>""",
        "updated": "Dernière mise à jour : {d}.",
    },
    "de": {
        "legal_title": "Impressum",
        "legal_body": """
<h2>Anbieter</h2>
<p>Maxime Silla Pellicer, Einzelunternehmer nach französischem Recht (entrepreneur individuel), Handelsname Sillapps.<br>
19 Rue des Causses, 91940 Les Ulis, Frankreich.<br>
SIREN 843 074 303. USt-IdNr. FR10843074303.<br>
Kontakt: <a href="mailto:contact@sillapps.com">contact@sillapps.com</a></p>
<p>Verantwortlich für den Inhalt: Maxime Silla Pellicer.</p>
<h2>Hosting</h2>
<p>GitHub Inc., 88 Colin P Kelly Jr St, San Francisco, CA 94107, USA.</p>
<h2>Daten</h2>
<p>Preise: Bundesnetzagentur | SMARD.de, über Energy-Charts (Fraunhofer ISE), Lizenz
<a href="https://creativecommons.org/licenses/by/4.0/deed.de">CC BY 4.0</a>. Die Preise werden von EUR/MWh in ct/kWh
umgerechnet, Mittelwerte pro Stunde, Tag und Monat berechnet diese Seite selbst.</p>
<p>Diese Seite ist unabhängig und nicht offiziell. Sie steht in keiner Verbindung zur Bundesnetzagentur, zum Fraunhofer
ISE, zur Strombörse oder zu einem Stromanbieter. Gezeigt werden Börsenstrompreise. Was du zahlst, hängt von deinem
Vertrag ab. Fehler oder Verzögerungen in den Daten sind möglich.</p>
<h2>Schrift</h2>
<p>IBM Plex, unter der SIL Open Font License 1.1.</p>""",
        "privacy_title": "Datenschutz",
        "privacy_body": """
<h2>Anzeigen von Google</h2>
<p>Diese Seite zeigt Anzeigen von Google AdSense. Google und seine Partner können Cookies oder andere Kennungen auf deinem
Gerät speichern und auslesen, um Anzeigen auszuliefern und ihre Wirkung zu messen. Personalisierte Anzeigen gibt es nur,
wenn du im Hinweis von Google einwilligst.</p>
<p>Rechtsgrundlage: deine Einwilligung (Art. 6 Abs. 1 lit. a DSGVO). Für das Speichern und Auslesen von Informationen auf
deinem Gerät gilt in Deutschland § 25 Abs. 1 TDDDG, in Österreich § 165 Abs. 3 TKG 2021.</p>
<p>Du kannst deine Wahl jederzeit mit der Schaltfläche „Cookies verwalten“ unten auf jeder Seite widerrufen oder ändern.</p>
<p>Wie Google Daten auf Partnerseiten nutzt:
<a href="https://policies.google.com/technologies/partner-sites">policies.google.com/technologies/partner-sites</a>.</p>
<h2>Was diese Seite selbst tut</h2>
<p>Die Seite selbst erhebt keine personenbezogenen Daten und nutzt keine anderen Tracker oder Statistikdienste.
Es gibt kein Formular und kein Konto.</p>
<h2>Hosting</h2>
<p>Die Seite liegt bei GitHub Pages. GitHub speichert die IP-Adresse der Besucher, um den Dienst zu sichern und zu
betreiben. Siehe die <a href="https://docs.github.com/de/site-policy/privacy-policies/github-general-privacy-statement">Datenschutzerklärung von GitHub</a>.</p>
<h2>Verantwortlicher und Kontakt</h2>
<p>Maxime Silla Pellicer (Sillapps), 19 Rue des Causses, 91940 Les Ulis, Frankreich,
<a href="mailto:contact@sillapps.com">contact@sillapps.com</a>.</p>
<h2>Beschwerde</h2>
<p>Zuständige Aufsichtsbehörde ist die französische CNIL: 3 Place de Fontenoy, TSA 80715, 75334 Paris Cedex 07,
Frankreich, <a href="https://www.cnil.fr/">www.cnil.fr</a>.</p>""",
        "updated": "Zuletzt aktualisiert: {d}.",
    },
}


def page_legal(ctx, lang, which):
    lg = LEGAL[lang]
    site = SITE_BY_KEY[lg["site"]]
    L = lang_of(site)
    T = LEGAL_TEXT[lang]
    path = lg[which]
    title = T[which + "_title"]
    alts = [({"nl": "nl", "fr": "fr", "de": "de"}[x], LEGAL[x][which]) for x in ("nl", "fr", "de")]
    crumbs = crumbs_for(site, L, (title, path))
    body = ('<div class="wrap prose"><h1>%s</h1>%s<p class="upd">%s</p></div>'
            % (escape(title), T[which + "_body"], escape(T["updated"].format(d=L.date_short(LEGAL_UPDATED) + " " + str(LEGAL_UPDATED.year)))))
    html = page_html(site, L, path=path, title="%s | energie.sillapps.com" % title, desc=title, body=body,
                     alternates=alts, crumbs=crumbs, ld=[breadcrumb_ld(crumbs)])
    ctx.add(path, html, LEGAL_UPDATED)


def page_404(ctx):
    body = ('<div class="wrap prose"><h1>404</h1>'
            '<p lang="nl">Deze pagina bestaat niet. <a href="/nl/">Stroomprijs Nederland</a>, <a href="/be/nl/">België</a>.</p>'
            '<p lang="fr">Cette page n\'existe pas. <a href="/be/fr/">Prix de l\'électricité en Belgique</a>.</p>'
            '<p lang="de">Diese Seite gibt es nicht. <a href="/de/">Strompreis Deutschland</a>, <a href="/at/">Österreich</a>.</p></div>')
    html = page_html(None, None, path="/404.html", title="404 | energie.sillapps.com", desc="404", body=body,
                     alternates=[], crumbs=None, noindex=True)
    ctx.add("/404.html", html, None)
