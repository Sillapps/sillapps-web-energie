"""Stockage et récupération des prix day-ahead (Energy-Charts, Fraunhofer ISE).

Format conservé dans le dépôt : data/<ZONE>/<AAAA-MM>.csv
  une ligne par jour local : date,prix_q0,prix_q1,...
  les prix sont en EUR/MWh, un par quart d'heure à partir de 00:00 heure locale,
  92 valeurs le jour du passage à l'heure d'été, 100 le jour du retour, 96 sinon.
  Une valeur vide = quart d'heure sans donnée.
"""
import csv
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

API_URL = "https://api.energy-charts.info/price"
LICENSE_MARK = "CC BY 4.0"
MIN_SECONDS_BETWEEN_CALLS = 35  # limite de l'API : 2 requêtes par minute sur /price
USER_AGENT = "energie-site-builder/1.0"

ZONES = {
    "NL": "Europe/Amsterdam",
    "BE": "Europe/Brussels",
    "DE-LU": "Europe/Berlin",
    "AT": "Europe/Vienna",
}

QUARTER = 900


class LicenseError(Exception):
    """La réponse ne porte plus la licence CC BY 4.0."""


class FetchError(Exception):
    pass


# ---------------------------------------------------------------- temps local

def local_midnight_utc(day, tz):
    """Horodatage unix de 00:00 heure locale du jour `day`."""
    return int(dt.datetime(day.year, day.month, day.day, tzinfo=ZoneInfo(tz)).timestamp())


def quarters_in_day(day, tz):
    start = local_midnight_utc(day, tz)
    end = local_midnight_utc(day + dt.timedelta(days=1), tz)
    return (end - start) // QUARTER


def local_date_of(ts, tz):
    return dt.datetime.fromtimestamp(ts, ZoneInfo(tz)).date()


# ---------------------------------------------------------------- parsing API

def parse_response(payload):
    """Vérifie la licence et renvoie [(unix, eur_mwh ou None)] au pas de 15 min.

    Les anciennes données horaires (avant octobre 2025) sont étalées sur 4 quarts.
    """
    if not isinstance(payload, dict):
        raise FetchError("réponse inattendue")
    lic = payload.get("license_info") or ""
    if LICENSE_MARK not in lic:
        raise LicenseError(lic or "license_info absent")
    ts = payload.get("unix_seconds") or []
    prices = payload.get("price") or []
    if len(ts) != len(prices):
        raise FetchError("unix_seconds et price de longueurs différentes")
    out = []
    for i, t in enumerate(ts):
        p = prices[i]
        if p is not None:
            p = float(p)
        step = (ts[i + 1] - t) if i + 1 < len(ts) else (t - ts[i - 1] if i else QUARTER)
        if step == 3600:
            for k in range(4):
                out.append((t + k * QUARTER, p))
        else:
            out.append((int(t), p))
    return out


def points_to_days(points, tz):
    """Range des points (unix, prix) par jour local. Renvoie {date: {index: prix}}."""
    days = {}
    cache = {}
    for t, p in points:
        d = local_date_of(t, tz)
        if d not in cache:
            cache[d] = local_midnight_utc(d, tz)
        idx = (t - cache[d]) // QUARTER
        days.setdefault(d, {})[idx] = p
    return days


# ---------------------------------------------------------------- stockage

def _fmt_price(p):
    if p is None:
        return ""
    s = "%.2f" % p
    s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class Store:
    """Prix d'une zone, chargés depuis data/<ZONE>/*.csv."""

    def __init__(self, root, zone):
        self.root = root
        self.zone = zone
        self.tz = ZONES[zone]
        self.dir = os.path.join(root, zone)
        self.days = {}  # date -> list (longueur = quarts du jour), None si manquant
        self.load()

    def load(self):
        self.days = {}
        if not os.path.isdir(self.dir):
            return
        for name in sorted(os.listdir(self.dir)):
            if not name.endswith(".csv"):
                continue
            with open(os.path.join(self.dir, name), newline="") as f:
                for row in csv.reader(f):
                    if not row or row[0] == "date":
                        continue
                    d = dt.date.fromisoformat(row[0])
                    vals = [float(x) if x != "" else None for x in row[1:]]
                    n = quarters_in_day(d, self.tz)
                    vals = (vals + [None] * n)[:n]
                    self.days[d] = vals

    def merge(self, points):
        """Ajoute des points. Une valeur connue n'est jamais remplacée par un vide.

        Renvoie l'ensemble des mois modifiés.
        """
        changed = set()
        for d, idx_map in points_to_days(points, self.tz).items():
            n = quarters_in_day(d, self.tz)
            cur = self.days.get(d) or [None] * n
            new = list(cur)
            for idx, p in idx_map.items():
                if 0 <= idx < n and p is not None:
                    new[idx] = p
            if new != cur or d not in self.days:
                if any(v is not None for v in new):
                    self.days[d] = new
                    changed.add((d.year, d.month))
        return changed

    def save(self, months):
        os.makedirs(self.dir, exist_ok=True)
        for (y, m) in sorted(months):
            path = os.path.join(self.dir, "%04d-%02d.csv" % (y, m))
            rows = sorted(d for d in self.days if d.year == y and d.month == m)
            tmp = path + ".tmp"
            with open(tmp, "w", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["date", "eur_mwh_per_quarter_from_local_midnight"])
                for d in rows:
                    w.writerow([d.isoformat()] + [_fmt_price(p) for p in self.days[d]])
            os.replace(tmp, path)

    # -- lecture

    def series(self, day):
        """Liste des prix du jour (None si manquant), ou None si le jour est absent."""
        return self.days.get(day)

    def coverage(self, day):
        s = self.days.get(day)
        if not s:
            return 0.0
        return sum(1 for v in s if v is not None) / len(s)

    def months(self):
        return sorted({(d.year, d.month) for d in self.days})


# ---------------------------------------------------------------- réseau

_last_call = [0.0]


def _wait_rate_limit(sleep=time.sleep, clock=time.monotonic):
    wait = _last_call[0] + MIN_SECONDS_BETWEEN_CALLS - clock()
    if _last_call[0] and wait > 0:
        sleep(wait)
    _last_call[0] = clock()


def fetch(zone, start, end, opener=None, retries=1):
    """Appelle /price pour la zone, du jour `start` au jour `end` inclus (dates locales)."""
    q = urllib.parse.urlencode({"bzn": zone, "start": start.isoformat(), "end": end.isoformat()})
    url = API_URL + "?" + q
    opener = opener or urllib.request.urlopen
    last_err = None
    for attempt in range(retries + 1):
        _wait_rate_limit()
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        try:
            with opener(req, timeout=60) as r:
                payload = json.loads(r.read().decode("utf-8"))
            return parse_response(payload)
        except LicenseError:
            raise
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return []  # pas encore de données sur cette plage
            last_err = "HTTP %s" % e.code
            if e.code == 429:
                time.sleep(65)
        except (urllib.error.URLError, OSError, ValueError) as e:
            last_err = str(e)
    raise FetchError("%s: %s" % (zone, last_err))


# ---------------------------------------------------------------- état

def load_state(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"zones": {}, "blocked": {}}


def save_state(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)
