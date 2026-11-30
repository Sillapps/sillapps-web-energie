"""Calculs sur les prix : moyennes, heures, meilleures fenêtres, mois."""
import datetime as dt
from zoneinfo import ZoneInfo

from .data import QUARTER, local_midnight_utc

# Seuils anti-pages vides (documentés dans le README)
MIN_DAY_COVERAGE = 0.95     # un jour compte s'il a au moins 95 % de ses quarts d'heure
MIN_MONTH_DAYS = 7          # une page de mois n'existe qu'à partir de 7 jours complets
WINDOW_HOURS = (1, 2, 3, 4)


def ct(eur_mwh):
    """EUR/MWh -> centimes par kWh."""
    return eur_mwh / 10.0


class Day:
    """Statistiques d'un jour local complet."""

    def __init__(self, date, series, tz):
        self.date = date
        self.tz = tz
        self.t0 = local_midnight_utc(date, tz)
        self.n = len(series)
        self.raw = series
        known = [p for p in series if p is not None]
        self.coverage = len(known) / self.n if self.n else 0
        # quarts manquants isolés : on reprend la valeur voisine pour les fenêtres
        self.q = _fill(series)
        self.avg = sum(known) / len(known) if known else None
        self.hours = self._hours()
        self.neg_quarters = sum(1 for p in known if p < 0)
        qi_min = min(range(self.n), key=lambda i: self.q[i])
        qi_max = max(range(self.n), key=lambda i: self.q[i])
        self.min_q = (qi_min, self.q[qi_min])
        self.max_q = (qi_max, self.q[qi_max])
        self.min_h = min(self.hours, key=lambda h: h["avg"])
        self.max_h = max(self.hours, key=lambda h: h["avg"])

    @property
    def complete(self):
        return self.coverage >= MIN_DAY_COVERAGE

    def t(self, i):
        return self.t0 + i * QUARTER

    def local(self, i):
        return dt.datetime.fromtimestamp(self.t(i), ZoneInfo(self.tz))

    def _hours(self):
        out = []
        for i in range(self.n):
            loc = self.local(i)
            key = (loc.hour, loc.utcoffset())
            if not out or out[-1]["key"] != key:
                out.append({"key": key, "hour": loc.hour, "start": i, "t": self.t(i), "q": []})
            out[-1]["q"].append(self.q[i])
        for h in out:
            h["avg"] = sum(h["q"]) / len(h["q"])
        return out

    def windows(self):
        return best_windows(self.q, self.t0)


def _fill(series):
    out = list(series)
    last = None
    for i, p in enumerate(out):
        if p is None:
            out[i] = last
        else:
            last = p
    first = next((p for p in out if p is not None), 0.0)
    return [first if p is None else p for p in out]


def best_windows(q, t0, hours=WINDOW_HOURS, start=0):
    """Pour chaque durée en heures : (index de début, moyenne) de la fenêtre la moins chère.

    Les fenêtres commencent à un quart d'heure et ne débordent pas de la série.
    """
    res = {}
    for h in hours:
        k = h * 4
        if len(q) - start < k:
            continue
        s = sum(q[start:start + k])
        best = (start, s)
        for i in range(start + 1, len(q) - k + 1):
            s += q[i + k - 1] - q[i - 1]
            if s < best[1] - 1e-9:
                best = (i, s)
        res[h] = (best[0], best[1] / k, t0 + best[0] * QUARTER)
    return res


def worst_window(q, k, start=0):
    if len(q) - start < k:
        return None
    s = sum(q[start:start + k])
    worst = (start, s)
    for i in range(start + 1, len(q) - k + 1):
        s += q[i + k - 1] - q[i - 1]
        if s > worst[1]:
            worst = (i, s)
    return worst[0], worst[1] / k


def best_window_between(q, t0, tz, k, from_hour, to_hour, start=0):
    """Meilleure fenêtre de k quarts entièrement comprise entre from_hour et to_hour (heure locale)."""
    z = ZoneInfo(tz)
    best = None
    for i in range(start, len(q) - k + 1):
        a = dt.datetime.fromtimestamp(t0 + i * QUARTER, z)
        b = dt.datetime.fromtimestamp(t0 + (i + k) * QUARTER, z)
        if a.hour < from_hour:
            continue
        end_h = b.hour + b.minute / 60.0
        if b.date() != a.date() or end_h > to_hour:
            continue
        avg = sum(q[i:i + k]) / k
        if best is None or avg < best[1] - 1e-9:
            best = (i, avg)
    return best


def make_day(store, date):
    s = store.series(date)
    if not s:
        return None
    d = Day(date, s, store.tz)
    return d if d.complete else None


class Month:
    def __init__(self, year, month, days):
        self.year = year
        self.month = month
        self.days = days  # liste de Day complets, triés
        q = [p for d in days for p in d.raw if p is not None]
        self.avg = sum(q) / len(q) if q else None
        self.neg_quarters = sum(d.neg_quarters for d in days)
        self.min_day = min(days, key=lambda d: d.avg) if days else None
        self.max_day = max(days, key=lambda d: d.avg) if days else None
        # profil : moyenne par heure locale de la journée
        acc = {}
        for d in days:
            for h in d.hours:
                acc.setdefault(h["hour"], []).extend(h["q"])
        self.profile = [(h, sum(v) / len(v)) for h, v in sorted(acc.items())]
        self.min_q = min(((d, d.min_q) for d in days), key=lambda x: x[1][1]) if days else None
        self.max_q = max(((d, d.max_q) for d in days), key=lambda x: x[1][1]) if days else None

    @property
    def key(self):
        return (self.year, self.month)

    @property
    def publishable(self):
        return len(self.days) >= MIN_MONTH_DAYS


def make_month(store, year, month, until=None):
    days = []
    d = dt.date(year, month, 1)
    while d.month == month:
        if until is None or d <= until:
            day = make_day(store, d)
            if day:
                days.append(day)
        d += dt.timedelta(days=1)
    return Month(year, month, days)
