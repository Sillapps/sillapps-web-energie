"""Textes et formats : néerlandais, français (Belgique), allemand (Allemagne, Autriche).

Règles : phrases courtes, pas de tiret cadratin ni demi-cadratin, le chiffre d'abord.
"""

MONTHS = {
    "nl": ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus",
           "september", "oktober", "november", "december"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
           "septembre", "octobre", "novembre", "décembre"],
    "de": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
           "September", "Oktober", "November", "Dezember"],
}
MONTHS_AT = ["Jänner"] + MONTHS["de"][1:]

MONTHS_ABBR = {
    "nl": ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"],
    "fr": ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
    "de": ["Jan.", "Feb.", "März", "Apr.", "Mai", "Juni", "Juli", "Aug.", "Sep.", "Okt.", "Nov.", "Dez."],
}

MONTH_SLUGS = {
    "nl": ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus",
           "september", "oktober", "november", "december"],
    "fr": ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout",
           "septembre", "octobre", "novembre", "decembre"],
    "de": ["januar", "februar", "maerz", "april", "mai", "juni", "juli", "august",
           "september", "oktober", "november", "dezember"],
}
MONTH_SLUGS_AT = ["jaenner"] + MONTH_SLUGS["de"][1:]

WEEKDAYS = {
    "nl": ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"],
    "fr": ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
    "de": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
}

MINUS = "−"
NBSP = " "


class Lang:
    def __init__(self, lang, variant=None):
        self.lang = lang
        self.variant = variant
        self.t = dict(TEXTS[lang])
        if variant == "at":
            self.t.update(TEXTS_AT)
        self.months = MONTHS_AT if variant == "at" else MONTHS[lang]
        self.month_slugs = MONTH_SLUGS_AT if variant == "at" else MONTH_SLUGS[lang]

    def __getitem__(self, k):
        return self.t[k]

    def colon(self, a, b):
        """« a : b » en français (espace insécable), « a: b » ailleurs"""
        return ("%s\u00a0: %s" if self.lang == "fr" else "%s: %s") % (a, b)

    # -- nombres
    def num(self, x, dec=2):
        s = ("%." + str(dec) + "f") % abs(x)
        if s.strip("0.") == "":
            x = 0
        s = s.replace(".", ",")
        return (MINUS + s) if x < 0 else s

    def signed(self, x, dec=2):
        if round(x, dec) == 0:
            return self.num(0, dec)
        return ("+" if x > 0 else "") + self.num(x, dec)

    def ct(self, eur_mwh):
        return self.num(eur_mwh / 10.0)

    def euro(self, x):
        return self.num(x) + NBSP + "€" if self.lang != "nl" else "€" + NBSP + self.num(x)

    # -- dates
    def month_name(self, m):
        return self.months[m - 1]

    def month_year(self, y, m):
        return "%s %d" % (self.month_name(m), y)

    def month_slug(self, y, m):
        return "%s-%d" % (self.month_slugs[m - 1], y)

    def weekday(self, d):
        return WEEKDAYS[self.lang][d.weekday()]

    def day_num(self, d):
        """numéro du jour : « 1er » en français"""
        return "1er" if self.lang == "fr" and d.day == 1 else str(d.day)

    def date_long(self, d):
        if self.lang == "de":
            return "%s, %d. %s %d" % (self.weekday(d), d.day, self.month_name(d.month), d.year)
        return "%s %s %s %d" % (self.weekday(d), self.day_num(d), self.month_name(d.month), d.year)

    def date_mid(self, d):
        """jour et mois, sans l'année"""
        if self.lang == "de":
            return "%s, %d. %s" % (self.weekday(d), d.day, self.month_name(d.month))
        return "%s %s %s" % (self.weekday(d), self.day_num(d), self.month_name(d.month))

    def date_short(self, d):
        if self.lang == "de":
            return "%d. %s" % (d.day, self.month_name(d.month))
        return "%s %s" % (self.day_num(d), self.month_name(d.month))

    def month_abbr(self, m):
        if self.variant == "at" and m == 1:
            return "Jän."
        return MONTHS_ABBR[self.lang][m - 1]

    def date_abbr(self, d):
        ab = MONTHS_ABBR[self.lang][d.month - 1]
        if self.variant == "at" and d.month == 1:
            ab = "Jän."
        return ("%d. %s" if self.lang == "de" else "%d %s") % (d.day, ab)

    def hours_dec(self, q):
        """quarts d'heure -> heures avec une décimale, pour les tableaux"""
        return self.num(q / 4.0, 1)

    def date_day(self, d):
        """ex. 'ma 30', 'lun. 30', 'Mo, 30.' pour les tableaux du mois"""
        w = self.weekday(d)
        if self.lang == "de":
            return "%s, %d." % (w[:2], d.day)
        if self.lang == "fr":
            return "%s %d" % (w[:3] + ".", d.day)
        return "%s %d" % (w[:2], d.day)

    def time(self, loc):
        return "%02d:%02d" % (loc.hour, loc.minute)

    def span(self, a, b):
        return self.t["span"].format(a=self.time(a), b=self.time(b))

    def duration_quarters(self, q):
        h, m = divmod(q * 15, 60)
        if self.lang == "nl":
            return ("%d uur" % h) if not m else ("%d u %02d" % (h, m) if h else "%d min" % m)
        if self.lang == "fr":
            return ("%d h" % h) if not m else ("%d h %02d" % (h, m) if h else "%d min" % m)
        return ("%d Std." % h) if not m else ("%d Std. %d Min." % (h, m) if h else "%d Min." % m)

    def n_days(self, n):
        """« 3 dagen », « 3 jours », « 3 Tagen » (allemand au datif : « an 3 Tagen »)"""
        one, many = {"nl": ("dag", "dagen"), "fr": ("jour", "jours"), "de": ("Tag", "Tagen")}[self.lang]
        return "%d %s" % (n, one if n == 1 else many)

    def hours_label(self, h):
        return self.t["hours_n"].format(n=h) if h != 1 else self.t["hour_1"]


TEXTS = {
    # ------------------------------------------------------------ néerlandais
    "nl": {
        "html_lang": "nl",
        "site_name": "Stroomprijs per uur",
        "nav_today": "Vandaag",
        "nav_tomorrow": "Morgen",
        "nav_best": "Beste tijd",
        "best_crumb": "Beste tijd",
        "nav_months": "Per maand",
        "breadcrumb_home": "Landen",
        "unit": "ct/kWh",
        "price_kind": "kale prijs, zonder belasting",
        "tile_now": "Nu",
        "tile_avg": "Gemiddeld",
        "tile_low": "Goedkoopste uur",
        "tile_high": "Duurste uur",
        "tile_neg": "Negatieve prijs",
        "tile_avg_month": "Gemiddeld",
        "tile_low_day": "Goedkoopste dag",
        "tile_high_day": "Duurste dag",
        "span": "{a} tot {b}",
        "hour_1": "1 uur",
        "hours_n": "{n} uur",
        "updated": "Prijzen opgehaald op {when}.",
        "today_title": "Stroomprijs vandaag per uur, {date} | {country}",
        "today_h1": "Stroomprijs vandaag per uur",
        "today_desc": "Stroomprijs vandaag {date} in {country}: gemiddeld {avg} ct/kWh, goedkoopste uur {low} ({lowp} ct), duurste {high} ({highp} ct). Per uur en per kwartier.",
        "tomorrow_title": "Stroomprijs morgen per uur, {date} | {country}",
        "tomorrow_h1": "Stroomprijs morgen per uur",
        "tomorrow_desc": "Stroomprijs morgen {date} in {country}: gemiddeld {avg} ct/kWh, goedkoopste uur {low} ({lowp} ct), duurste {high} ({highp} ct).",
        "tomorrow_desc_pending": "Stroomprijs morgen {date} in {country}: de day-aheadprijzen komen rond 13:00. Vandaag gemiddeld {avg} ct/kWh.",
        "intro_day": "{when} kost stroom op de day-aheadmarkt gemiddeld {avg} ct/kWh. Het goedkoopste uur begint om {low} ({lowp} ct), het duurste om {high} ({highp} ct).",
        "when_today": "Vandaag",
        "when_tomorrow": "Morgen",
        "cmp_yesterday": "Dat is {diff} ct {dir} dan gisteren ({ref} ct)",
        "cmp_today": "Dat is {diff} ct {dir} dan vandaag ({ref} ct)",
        "cmp_week": "en {diff} ct {dir} dan vorige {weekday} ({ref} ct).",
        "cmp_same": "evenveel als",
        "lower": "lager",
        "higher": "hoger",
        "neg_sentence": "De prijs is in totaal {n} negatief, voor het eerst om {first}.",
        "neg_none": "Er is geen kwartier met een negatieve prijs.",
        "spread": "Tussen het goedkoopste en het duurste uur zit {spread} ct/kWh.",
        "stale": "Deze pagina is van {date}. De nieuwe prijzen komen zo; ververs de pagina over een paar minuten.",
        "chart_title": "Prijs per kwartier",
        "chart_aria": "Staafgrafiek van de stroomprijs per kwartier op {date}, van {min} tot {max} ct/kWh.",
        "legend_low": "goedkoop",
        "legend_mid": "gemiddeld",
        "legend_high": "duur",
        "legend_neg": "negatief",
        "windows_title": "Beste moment voor een apparaat",
        "windows_note": "Goedkoopste aaneengesloten blok van de hele dag. Vanaf nu rekenen: zie {link}.",
        "col_duration": "Duur",
        "col_when": "Wanneer",
        "col_avg": "Gemiddeld",
        "hourly_title": "Prijs per uur",
        "hourly_note": "Gemiddelde van de vier kwartieren van elk uur, in ct/kWh.",
        "col_hour": "Uur",
        "col_price": "Prijs",
        "col_yesterday": "Gisteren",
        "col_today": "Vandaag",
        "quarters_summary": "Alle 96 kwartierprijzen",
        "pending_h": "Nog niet bekend",
        "pending": "De prijzen voor morgen, {date}, komen rond 13:00. Deze pagina toont ze meestal voor 14:30.",
        "pending_today": "Ter vergelijking: vandaag kost stroom gemiddeld {avg} ct/kWh, met het goedkoopste uur om {low}.",
        "missing_today": "De prijzen van vandaag zijn nog niet binnen. De laatste bekende dag is {date}.",
        "about_title": "Wat betekent deze prijs?",
        "neg_explain": "Een negatieve prijs betekent dat er meer stroom is dan nodig, vaak door zon of wind. Op de kale prijs krijg je dan geld terug, maar belasting en de opslag van je leverancier betaal je meestal nog wel.",
        "publish_explain": "De prijzen voor morgen worden elke dag rond 13:00 bekend, na de veiling van de day-aheadmarkt.",
        "month_title": "Stroomprijs {month}: per dag en per uur | {country}",
        "month_h1": "Stroomprijs {month}",
        "month_desc": "Stroomprijs {month} in {country}: gemiddeld {avg} ct/kWh over {n} dagen. Goedkoopste dag {low} ({lowp} ct), duurste {high} ({highp} ct).",
        "month_sub": "{country}, kale prijs in ct/kWh, gemiddelde per dag",
        "month_intro_past": "In {month} kostte stroom gemiddeld {avg} ct/kWh. De goedkoopste dag was {low} ({lowp} ct), de duurste {high} ({highp} ct).",
        "month_intro_current": "Tot en met {until} kost stroom in {month} gemiddeld {avg} ct/kWh. De goedkoopste dag tot nu toe was {low} ({lowp} ct), de duurste {high} ({highp} ct).",
        "month_cmp": "Dat is {diff} ct {dir} dan in {other} ({ref} ct).",
        "month_cmp_year": "Vergeleken met {other}, een jaar eerder ({ref} ct), is dat {diff} ct {dir}.",
        "month_neg": "In totaal was de prijs {n} negatief, verspreid over {days}.",
        "month_weekend": "Op zaterdag en zondag kostte stroom gemiddeld {we} ct, van maandag tot en met vrijdag {wd} ct.",
        "band_low": "Gemiddeld was stroom het goedkoopst tussen {a} en {b} ({avg} ct). Op {hits} van de {n} dagen viel het goedkoopste uur in dat blok.",
        "band_high": "Het duurst was het gemiddeld tussen {a} en {b} ({avg} ct).",
        "recent_title": "De laatste 30 dagen",
        "recent_avg": "Van {start} tot en met {end} kostte stroom gemiddeld {avg} ct/kWh{gap}.",
        "recent_gap": " ({n} dagen met volledige gegevens)",
        "recent_short_today": "Vandaag is stroom {diff} ct {dir} dan het gemiddelde van de laatste 30 dagen ({avg} ct).",
        "recent_short_tomorrow": "Morgen is stroom {diff} ct {dir} dan het gemiddelde van de laatste 30 dagen ({avg} ct).",
        "recent_same_today": "Vandaag kost stroom ongeveer evenveel als gemiddeld in de laatste 30 dagen ({avg} ct).",
        "recent_same_tomorrow": "Morgen kost stroom ongeveer evenveel als gemiddeld in de laatste 30 dagen ({avg} ct).",
        "recent_vs_today": "Vandaag is stroom {diff} ct {dir} dan dat gemiddelde.",
        "recent_vs_same_today": "Vandaag kost stroom ongeveer evenveel.",
        "recent_neg": "In die periode was de prijs {n} negatief, op {days}.",
        "recent_neg_none": "In die periode was er geen enkel kwartier met een negatieve prijs.",
        "recent_days": "De goedkoopste dag was {low} ({lowp} ct), de duurste {high} ({highp} ct).",
        "cheaper": "goedkoper",
        "dearer": "duurder",
        "archive_facts": "Van {first} tot en met {last} was {low} de goedkoopste maand ({lowp} ct) en {high} de duurste ({highp} ct). In die maanden was de prijs in totaal {neg} negatief.",
        "home_today_hours": "Vandaag: goedkoopste uur {low} ({lowp} ct), duurste uur {high} ({highp} ct).",
        "home_tomorrow_hours": "Morgen: goedkoopste uur {low} ({lowp} ct), duurste uur {high} ({highp} ct).",
        "year_line": "{country}: gemiddeld {avg} ct/kWh.",
        "year_winter": "Van december tot en met februari was stroom gemiddeld het goedkoopst tussen {la} en {lb} ({lp} ct) en het duurst tussen {ha} en {hb} ({hp} ct).",
        "year_summer": "Van juni tot en met augustus was het goedkoopste blok {la} tot {lb} ({lp} ct) en het duurste {ha} tot {hb} ({hp} ct).",
        "year_neg": "De prijs was {n} negatief, op {days}.",
        "year_neg_none": "Er was geen enkel kwartier met een negatieve prijs.",
        "guide_link": "Uitleg",
        "about_link": "Over deze site",
        "link_guide": "uitleg: zo werkt de day-aheadprijs",
        "month_neg_none": "Er was geen enkel kwartier met een negatieve prijs.",
        "month_extreme": "Het laagste kwartier was {low} op {lowd} om {lowt}, het hoogste {high} op {highd} om {hight}.",
        "month_missing": "Geen volledige gegevens voor: {days}.",
        "month_chart_title": "Gemiddelde per dag",
        "month_chart_aria": "Staafgrafiek van de gemiddelde stroomprijs per dag in {month}.",
        "profile_title": "Gemiddeld per uur van de dag",
        "profile_note": "Zo zag een gemiddelde dag in {month} eruit. Het goedkoopste uur was gemiddeld {low} ({lowp} ct), het duurste {high} ({highp} ct).",
        "profile_aria": "Staafgrafiek van de gemiddelde stroomprijs per uur van de dag in {month}.",
        "days_title": "Alle dagen",
        "col_date": "Datum",
        "col_low_hour": "Goedkoopste uur",
        "col_high_hour": "Duurste uur",
        "col_neg": "Negatief",
        "col_neg_h": "Negatief (uur)",
        "csv_link": "Download de kwartierprijzen van {month} (CSV, EUR/MWh)",
        "prev_month": "Vorige maand",
        "next_month": "Volgende maand",
        "archive_title": "Stroomprijs per maand: overzicht | {country}",
        "archive_h1": "Stroomprijs per maand",
        "archive_desc": "Gemiddelde kale stroomprijs per maand in {country} sinds {first}. {last}: {avg} ct/kWh.",
        "archive_intro": "Gemiddelde kale stroomprijs per maand in {country}, van {first} tot {last}. Klik op een maand voor alle dagen.",
        "col_month": "Maand",
        "archive_chart_aria": "Staafgrafiek van de gemiddelde stroomprijs per maand.",
        "countries_title": "Vergelijking met de buurlanden",
        "countries_note": "Gemiddelde per maand in ct/kWh, kale prijs.",
        "best_title": "Wanneer is stroom het goedkoopst? Wasmachine, auto laden, warmtepomp | {country}",
        "best_h1": "Wanneer is stroom het goedkoopst?",
        "best_desc": "Beste tijd voor wasmachine, vaatwasser, elektrische auto en warmtepomp in {country}, berekend op de stroomprijs van vandaag en morgen.",
        "best_sub": "{country}, vandaag en morgen, vanaf {from}",
        "best_sub_today": "{country}, vandaag, vanaf {from}. De prijzen van morgen komen rond 13:00.",
        "best_intro": "De goedkoopste blokken op basis van de day-aheadprijzen. Het blok moet aaneengesloten zijn, want een apparaat stopt niet halverwege.",
        "col_device": "Apparaat",
        "col_start": "Beste start",
        "col_saving": "Duurste blok",
        "dev_wash": "Wasmachine",
        "dev_dish": "Vaatwasser",
        "dev_ev": "Elektrische auto laden",
        "dev_hp": "Warmtepomp of boiler",
        "day_title": "Liever overdag?",
        "day_note": "Wasmachine tussen 07:00 en 22:00: {start} ({avg} ct gemiddeld).",
        "day_none": "Tussen 07:00 en 22:00 is er geen blok van 2 uur meer over.",
        "ev_title": "Elektrische auto laden",
        "ev_note": "Met 40 kWh in het goedkoopste blok van 4 uur betaal je {best} aan kale stroomprijs. In het duurste blok van 4 uur is dat {worst}.",
        "hp_title": "Warmtepomp en boiler",
        "hp_note": "Een warmtepomp draait vaak de hele dag. Laat de boiler of het buffervat warm worden in de goedkoopste uren hieronder.",
        "hp_list": "De 6 goedkoopste uren",
        "best_chart_title": "Prijs per kwartier, vandaag en morgen",
        "best_chart_aria": "Staafgrafiek van de stroomprijs per kwartier, vandaag en morgen.",
        "from": "vanaf",
        "past": "voorbij",
        "home_pending": "rond 13:00",
        "home_title": "Stroomprijs per uur vandaag: Nederland, België, Duitsland, Oostenrijk",
        "legal_link": "Colofon",
        "privacy_link": "Privacy",
        "footer_indep": "Onafhankelijke site, niet officieel. Kale marktprijzen zonder belasting, tenzij anders vermeld.",
        "footer_source": "Bron: {smard}, via {ec}, licentie {cc}. Omgerekend naar ct/kWh, uur- en daggemiddelden berekend.",
        "footer_made": "Een site van {sillapps}",
        "other_countries": "Andere landen",
        "lang_switch": "Taal",
        "see_also": "Zie ook",
        "link_tomorrow": "stroomprijs morgen",
        "link_today": "stroomprijs vandaag",
        "link_best": "beste tijd voor wasmachine en auto",
        "link_month": "stroomprijs {month}",
        "link_archive": "alle maanden",
    },
    # ------------------------------------------------------------ français (Belgique)
    "fr": {
        "html_lang": "fr",
        "site_name": "Prix de l'électricité par heure",
        "nav_today": "Aujourd'hui",
        "nav_tomorrow": "Demain",
        "nav_best": "Créneaux",
        "best_crumb": "Meilleurs moments",
        "nav_months": "Par mois",
        "breadcrumb_home": "Pays",
        "unit": "ct/kWh",
        "price_kind": "prix de gros, hors taxes",
        "tile_now": "Maintenant",
        "tile_avg": "Moyenne",
        "tile_low": "Heure la moins chère",
        "tile_high": "Heure la plus chère",
        "tile_neg": "Prix négatif",
        "tile_avg_month": "Moyenne",
        "tile_low_day": "Jour le moins cher",
        "tile_high_day": "Jour le plus cher",
        "span": "{a} à {b}",
        "hour_1": "1 heure",
        "hours_n": "{n} heures",
        "updated": "Prix récupérés le {when}.",
        "today_title": "Prix de l'électricité aujourd'hui heure par heure, {date} | {country}",
        "today_h1": "Prix de l'électricité heure par heure aujourd'hui",
        "today_desc": "Prix de l'électricité aujourd'hui {date} en {country} : {avg} ct/kWh en moyenne, heure la moins chère {low} ({lowp} ct), la plus chère {high} ({highp} ct).",
        "tomorrow_title": "Prix de l'électricité demain heure par heure, {date} | {country}",
        "tomorrow_h1": "Prix de l'électricité demain",
        "tomorrow_desc": "Prix de l'électricité demain {date} en {country} : {avg} ct/kWh en moyenne, heure la moins chère {low} ({lowp} ct), la plus chère {high} ({highp} ct).",
        "tomorrow_desc_pending": "Prix de l'électricité demain {date} en {country} : les prix day-ahead sont publiés vers 13:00. Aujourd'hui, {avg} ct/kWh en moyenne.",
        "intro_day": "{when}, l'électricité coûte en moyenne {avg} ct/kWh sur le marché day-ahead. L'heure la moins chère commence à {low} ({lowp} ct), la plus chère à {high} ({highp} ct).",
        "when_today": "Aujourd'hui",
        "when_tomorrow": "Demain",
        "cmp_yesterday": "C'est {diff} ct de {dir} qu'hier ({ref} ct)",
        "cmp_today": "C'est {diff} ct de {dir} qu'aujourd'hui ({ref} ct)",
        "cmp_week": "et {diff} ct de {dir} que {weekday} dernier ({ref} ct).",
        "cmp_same": "autant que",
        "lower": "moins",
        "higher": "plus",
        "neg_sentence": "Le prix est négatif pendant {n}, la première fois à {first}.",
        "neg_none": "Aucun quart d'heure n'a de prix négatif.",
        "spread": "L'écart entre l'heure la moins chère et la plus chère est de {spread} ct/kWh.",
        "stale": "Cette page date du {date}. Les nouveaux prix arrivent : rechargez la page dans quelques minutes.",
        "chart_title": "Prix par quart d'heure",
        "chart_aria": "Graphique en barres du prix de l'électricité par quart d'heure le {date}, de {min} à {max} ct/kWh.",
        "legend_low": "bon marché",
        "legend_mid": "moyen",
        "legend_high": "cher",
        "legend_neg": "négatif",
        "windows_title": "Meilleur créneau pour un appareil",
        "windows_note": "Créneau continu le moins cher de la journée entière. Calcul à partir de maintenant : voir {link}.",
        "col_duration": "Durée",
        "col_when": "Créneau",
        "col_avg": "Moyenne",
        "hourly_title": "Prix heure par heure",
        "hourly_note": "Moyenne des quatre quarts d'heure de chaque heure, en ct/kWh.",
        "col_hour": "Heure",
        "col_price": "Prix",
        "col_yesterday": "Hier",
        "col_today": "Aujourd'hui",
        "quarters_summary": "Les 96 prix par quart d'heure",
        "pending_h": "Pas encore connus",
        "pending": "Les prix de demain, {date}, sont publiés vers 13:00. Cette page les affiche en général avant 14:30.",
        "pending_today": "Pour comparer : aujourd'hui, l'électricité coûte en moyenne {avg} ct/kWh, et l'heure la moins chère commence à {low}.",
        "missing_today": "Les prix d'aujourd'hui ne sont pas encore arrivés. Le dernier jour connu est le {date}.",
        "about_title": "Que représente ce prix ?",
        "neg_explain": "Un prix négatif veut dire qu'il y a plus d'électricité que nécessaire, souvent grâce au soleil ou au vent. Le prix de gros devient alors un crédit, mais les taxes et la marge du fournisseur restent en général dues.",
        "publish_explain": "Les prix du lendemain sont connus chaque jour vers 13:00, après l'enchère du marché day-ahead.",
        "month_title": "Prix de l'électricité {month} : par jour et par heure | {country}",
        "month_h1": "Prix de l'électricité {month}",
        "month_desc": "Prix de l'électricité {month} en {country} : {avg} ct/kWh en moyenne sur {n} jours. Jour le moins cher {low} ({lowp} ct), le plus cher {high} ({highp} ct).",
        "month_sub": "{country}, prix de gros en ct/kWh, moyenne par jour",
        "month_intro_past": "En {month}, l'électricité a coûté en moyenne {avg} ct/kWh. Le jour le moins cher était le {low} ({lowp} ct), le plus cher le {high} ({highp} ct).",
        "month_intro_current": "Jusqu'au {until}, l'électricité coûte en moyenne {avg} ct/kWh en {month}. Le jour le moins cher jusqu'ici était le {low} ({lowp} ct), le plus cher le {high} ({highp} ct).",
        "month_cmp": "C'est {diff} ct de {dir} qu'en {other} ({ref} ct).",
        "month_cmp_year": "Par rapport à {other}, un an plus tôt ({ref} ct), c'est {diff} ct de {dir}.",
        "month_neg": "Au total, le prix a été négatif pendant {n}, sur {days}.",
        "month_weekend": "Le samedi et le dimanche, l'électricité a coûté en moyenne {we} ct, du lundi au vendredi {wd} ct.",
        "band_low": "En moyenne, l'électricité était la moins chère entre {a} et {b} ({avg} ct). Sur {n} jours, l'heure la moins chère est tombée {hits} fois dans ce créneau.",
        "band_high": "Le créneau le plus cher était en moyenne entre {a} et {b} ({avg} ct).",
        "recent_title": "Les 30 derniers jours",
        "recent_avg": "Du {start} au {end}, l'électricité a coûté en moyenne {avg} ct/kWh{gap}.",
        "recent_gap": " ({n} jours aux données complètes)",
        "recent_short_today": "Aujourd'hui, l'électricité est {diff} ct {dir} que la moyenne des 30 derniers jours ({avg} ct).",
        "recent_short_tomorrow": "Demain, l'électricité sera {diff} ct {dir} que la moyenne des 30 derniers jours ({avg} ct).",
        "recent_same_today": "Aujourd'hui, l'électricité coûte à peu près autant qu'en moyenne sur les 30 derniers jours ({avg} ct).",
        "recent_same_tomorrow": "Demain, l'électricité coûtera à peu près autant qu'en moyenne sur les 30 derniers jours ({avg} ct).",
        "recent_vs_today": "Aujourd'hui, l'électricité est {diff} ct {dir} que cette moyenne.",
        "recent_vs_same_today": "Aujourd'hui, l'électricité coûte à peu près autant.",
        "recent_neg": "Sur cette période, le prix a été négatif pendant {n}, sur {days}.",
        "recent_neg_none": "Sur cette période, aucun quart d'heure n'a eu de prix négatif.",
        "recent_days": "Le jour le moins cher était le {low} ({lowp} ct), le plus cher le {high} ({highp} ct).",
        "cheaper": "moins chère",
        "dearer": "plus chère",
        "archive_facts": "De {first} à {last}, le mois le moins cher a été {low} ({lowp} ct) et le plus cher {high} ({highp} ct). Sur ces mois, le prix a été négatif pendant {neg} au total.",
        "home_today_hours": "Aujourd'hui : heure la moins chère {low} ({lowp} ct), la plus chère {high} ({highp} ct).",
        "home_tomorrow_hours": "Demain : heure la moins chère {low} ({lowp} ct), la plus chère {high} ({highp} ct).",
        "year_line": "{country}\u00a0: {avg} ct/kWh en moyenne.",
        "year_winter": "De décembre à février, l'électricité était en moyenne la moins chère entre {la} et {lb} ({lp} ct) et la plus chère entre {ha} et {hb} ({hp} ct).",
        "year_summer": "De juin à août, le créneau le moins cher était {la} à {lb} ({lp} ct) et le plus cher {ha} à {hb} ({hp} ct).",
        "year_neg": "Le prix a été négatif pendant {n}, sur {days}.",
        "year_neg_none": "Aucun quart d'heure n'a eu de prix négatif.",
        "guide_link": "Guide",
        "about_link": "À propos",
        "link_guide": "guide : comment fonctionne le prix day-ahead",
        "month_neg_none": "Aucun quart d'heure n'a eu de prix négatif.",
        "month_extreme": "Le quart d'heure le plus bas était {low} le {lowd} à {lowt}, le plus haut {high} le {highd} à {hight}.",
        "month_missing": "Données incomplètes pour : {days}.",
        "month_chart_title": "Moyenne par jour",
        "month_chart_aria": "Graphique en barres du prix moyen de l'électricité par jour en {month}.",
        "profile_title": "Moyenne par heure de la journée",
        "profile_note": "Voici une journée moyenne de {month}. L'heure la moins chère était en moyenne {low} ({lowp} ct), la plus chère {high} ({highp} ct).",
        "profile_aria": "Graphique en barres du prix moyen par heure de la journée en {month}.",
        "days_title": "Tous les jours",
        "col_date": "Date",
        "col_low_hour": "Heure la moins chère",
        "col_high_hour": "Heure la plus chère",
        "col_neg": "Négatif",
        "col_neg_h": "Négatif (h)",
        "csv_link": "Télécharger les prix par quart d'heure de {month} (CSV, EUR/MWh)",
        "prev_month": "Mois précédent",
        "next_month": "Mois suivant",
        "archive_title": "Prix de l'électricité par mois : historique | {country}",
        "archive_h1": "Prix de l'électricité par mois",
        "archive_desc": "Prix de gros moyen de l'électricité par mois en {country} depuis {first}. {last} : {avg} ct/kWh.",
        "archive_intro": "Prix de gros moyen de l'électricité par mois en {country}, de {first} à {last}. Un clic sur un mois affiche tous ses jours.",
        "col_month": "Mois",
        "archive_chart_aria": "Graphique en barres du prix moyen de l'électricité par mois.",
        "countries_title": "Comparaison avec les pays voisins",
        "countries_note": "Moyenne par mois en ct/kWh, prix de gros.",
        "best_title": "Quand lancer le lave-linge ou charger la voiture ? Meilleurs moments | {country}",
        "best_h1": "Quand l'électricité est-elle la moins chère ?",
        "best_desc": "Meilleur moment pour le lave-linge, le lave-vaisselle, la voiture électrique et la pompe à chaleur en {country}, calculé sur les prix d'aujourd'hui et de demain.",
        "best_sub": "{country}, aujourd'hui et demain, à partir de {from}",
        "best_sub_today": "{country}, aujourd'hui, à partir de {from}. Les prix de demain arrivent vers 13:00.",
        "best_intro": "Les créneaux les moins chers d'après les prix day-ahead. Le créneau est continu, car un appareil ne s'arrête pas en cours de route.",
        "col_device": "Appareil",
        "col_start": "Meilleur départ",
        "col_saving": "Créneau le plus cher",
        "dev_wash": "Lave-linge",
        "dev_dish": "Lave-vaisselle",
        "dev_ev": "Recharge de voiture électrique",
        "dev_hp": "Pompe à chaleur ou boiler",
        "day_title": "Plutôt en journée ?",
        "day_note": "Lave-linge entre 07:00 et 22:00 : {start} ({avg} ct en moyenne).",
        "day_none": "Il ne reste pas de créneau de 2 heures entre 07:00 et 22:00.",
        "ev_title": "Recharger une voiture électrique",
        "ev_note": "Charger 40 kWh dans le créneau de 4 heures le moins cher coûte {best} au prix de gros. Dans le créneau de 4 heures le plus cher, c'est {worst}.",
        "hp_title": "Pompe à chaleur et boiler",
        "hp_note": "Une pompe à chaleur tourne souvent toute la journée. Le boiler ou le ballon tampon peut chauffer pendant les heures les moins chères ci-dessous.",
        "hp_list": "Les 6 heures les moins chères",
        "best_chart_title": "Prix par quart d'heure, aujourd'hui et demain",
        "best_chart_aria": "Graphique en barres du prix de l'électricité par quart d'heure, aujourd'hui et demain.",
        "from": "à partir de",
        "past": "passé",
        "home_pending": "vers 13:00",
        "home_title": "Prix de l'électricité heure par heure : Pays-Bas, Belgique, Allemagne, Autriche",
        "legal_link": "Mentions légales",
        "privacy_link": "Confidentialité",
        "footer_indep": "Site indépendant, non officiel. Prix de gros hors taxes, sauf mention contraire.",
        "footer_source": "Source : {smard}, via {ec}, licence {cc}. Converti en ct/kWh, moyennes par heure et par jour calculées.",
        "footer_made": "Un site {sillapps}",
        "other_countries": "Autres pays",
        "lang_switch": "Langue",
        "see_also": "Voir aussi",
        "link_tomorrow": "prix de l'électricité demain",
        "link_today": "prix de l'électricité aujourd'hui",
        "link_best": "meilleurs moments pour le lave-linge et la voiture",
        "link_month": "prix de l'électricité {month}",
        "link_archive": "tous les mois",
    },
    # ------------------------------------------------------------ allemand
    "de": {
        "html_lang": "de",
        "site_name": "Strompreis pro Stunde",
        "nav_today": "Heute",
        "nav_tomorrow": "Morgen",
        "nav_best": "Beste Zeit",
        "best_crumb": "Beste Zeit",
        "nav_months": "Pro Monat",
        "breadcrumb_home": "Länder",
        "unit": "ct/kWh",
        "price_kind": "Börsenstrompreis, ohne Steuern und Netzentgelte",
        "tile_now": "Jetzt",
        "tile_avg": "Durchschnitt",
        "tile_low": "Günstigste Stunde",
        "tile_high": "Teuerste Stunde",
        "tile_neg": "Negativer Preis",
        "tile_avg_month": "Durchschnitt",
        "tile_low_day": "Günstigster Tag",
        "tile_high_day": "Teuerster Tag",
        "span": "{a} bis {b}",
        "hour_1": "1 Stunde",
        "hours_n": "{n} Stunden",
        "updated": "Preise abgerufen am {when}.",
        "today_title": "Strompreis heute pro Stunde, {date} | Dynamischer Strompreis {country}",
        "today_h1": "Strompreis heute pro Stunde",
        "today_desc": "Strompreis heute, {date}, in {country}: im Schnitt {avg} ct/kWh, günstigste Stunde {low} ({lowp} ct), teuerste {high} ({highp} ct). Pro Stunde und Viertelstunde.",
        "tomorrow_title": "Strompreis morgen pro Stunde, {date} | {country}",
        "tomorrow_h1": "Strompreis morgen pro Stunde",
        "tomorrow_desc": "Strompreis morgen, {date}, in {country}: im Schnitt {avg} ct/kWh, günstigste Stunde {low} ({lowp} ct), teuerste {high} ({highp} ct).",
        "tomorrow_desc_pending": "Strompreis morgen, {date}, in {country}: die Day-Ahead-Preise kommen gegen 13:00 Uhr. Heute im Schnitt {avg} ct/kWh.",
        "intro_day": "{when} kostet Strom an der Day-Ahead-Börse im Schnitt {avg} ct/kWh. Die günstigste Stunde beginnt um {low} Uhr ({lowp} ct), die teuerste um {high} Uhr ({highp} ct).",
        "when_today": "Heute",
        "when_tomorrow": "Morgen",
        "cmp_yesterday": "Das sind {diff} ct {dir} als gestern ({ref} ct)",
        "cmp_today": "Das sind {diff} ct {dir} als heute ({ref} ct)",
        "cmp_week": "und {diff} ct {dir} als letzten {weekday} ({ref} ct).",
        "cmp_same": "genauso viel wie",
        "lower": "weniger",
        "higher": "mehr",
        "neg_sentence": "Der Preis ist insgesamt {n} negativ, zum ersten Mal um {first} Uhr.",
        "neg_none": "Keine Viertelstunde hat einen negativen Preis.",
        "spread": "Zwischen der günstigsten und der teuersten Stunde liegen {spread} ct/kWh.",
        "stale": "Diese Seite ist vom {date}. Die neuen Preise kommen gleich: Lade die Seite in ein paar Minuten neu.",
        "chart_title": "Preis pro Viertelstunde",
        "chart_aria": "Balkendiagramm des Strompreises pro Viertelstunde am {date}, von {min} bis {max} ct/kWh.",
        "legend_low": "günstig",
        "legend_mid": "mittel",
        "legend_high": "teuer",
        "legend_neg": "negativ",
        "windows_title": "Bester Zeitraum für ein Gerät",
        "windows_note": "Günstigster zusammenhängender Block des ganzen Tages. Ab jetzt gerechnet: siehe {link}.",
        "col_duration": "Dauer",
        "col_when": "Zeitraum",
        "col_avg": "Schnitt",
        "hourly_title": "Preis pro Stunde",
        "hourly_note": "Mittelwert der vier Viertelstunden jeder Stunde, in ct/kWh.",
        "col_hour": "Stunde",
        "col_price": "Preis",
        "col_yesterday": "Gestern",
        "col_today": "Heute",
        "quarters_summary": "Alle 96 Viertelstundenpreise",
        "pending_h": "Noch nicht bekannt",
        "pending": "Die Preise für morgen, {date}, kommen gegen 13:00 Uhr. Diese Seite zeigt sie meist vor 14:30 Uhr.",
        "pending_today": "Zum Vergleich: Heute kostet Strom im Schnitt {avg} ct/kWh, die günstigste Stunde beginnt um {low} Uhr.",
        "missing_today": "Die Preise für heute sind noch nicht da. Der letzte bekannte Tag ist der {date}.",
        "about_title": "Was bedeutet dieser Preis?",
        "neg_explain": "Ein negativer Preis heißt: Es gibt mehr Strom als gebraucht wird, oft wegen Sonne oder Wind. Der Börsenpreis wird dann zur Gutschrift, Steuern, Netzentgelte und der Aufschlag des Anbieters fallen meist trotzdem an.",
        "publish_explain": "Die Preise für den nächsten Tag stehen jeden Tag gegen 13:00 Uhr fest, nach der Auktion am Day-Ahead-Markt.",
        "month_title": "Strompreis {month}: pro Tag und pro Stunde | {country}",
        "month_h1": "Strompreis {month}",
        "month_desc": "Strompreis {month} in {country}: im Schnitt {avg} ct/kWh an {n} Tagen. Günstigster Tag {low} ({lowp} ct), teuerster {high} ({highp} ct).",
        "month_sub": "{country}, Börsenstrompreis in ct/kWh, Mittelwert pro Tag",
        "month_intro_past": "Im {month} kostete Strom im Schnitt {avg} ct/kWh. Der günstigste Tag war der {low} ({lowp} ct), der teuerste der {high} ({highp} ct).",
        "month_intro_current": "Bis zum {until} kostet Strom im {month} im Schnitt {avg} ct/kWh. Der günstigste Tag bisher war der {low} ({lowp} ct), der teuerste der {high} ({highp} ct).",
        "month_cmp": "Das sind {diff} ct {dir} als im {other} ({ref} ct).",
        "month_cmp_year": "Gegenüber {other}, ein Jahr davor ({ref} ct), sind das {diff} ct {dir}.",
        "month_neg": "Insgesamt war der Preis {n} lang negativ, an {days}.",
        "month_weekend": "An Samstagen und Sonntagen kostete Strom im Schnitt {we} ct, von Montag bis Freitag {wd} ct.",
        "band_low": "Im Schnitt war Strom zwischen {a} und {b} Uhr am günstigsten ({avg} ct). An {hits} von {n} Tagen lag die günstigste Stunde in diesem Block.",
        "band_high": "Am teuersten war es im Schnitt zwischen {a} und {b} Uhr ({avg} ct).",
        "recent_title": "Die letzten 30 Tage",
        "recent_avg": "Vom {start} bis zum {end} kostete Strom im Schnitt {avg} ct/kWh{gap}.",
        "recent_gap": " ({n} Tage mit vollständigen Daten)",
        "recent_short_today": "Heute ist Strom {diff} ct {dir} als im Schnitt der letzten 30 Tage ({avg} ct).",
        "recent_short_tomorrow": "Morgen ist Strom {diff} ct {dir} als im Schnitt der letzten 30 Tage ({avg} ct).",
        "recent_same_today": "Heute kostet Strom etwa so viel wie im Schnitt der letzten 30 Tage ({avg} ct).",
        "recent_same_tomorrow": "Morgen kostet Strom etwa so viel wie im Schnitt der letzten 30 Tage ({avg} ct).",
        "recent_vs_today": "Heute ist Strom {diff} ct {dir} als dieser Schnitt.",
        "recent_vs_same_today": "Heute kostet Strom etwa gleich viel.",
        "recent_neg": "In diesem Zeitraum war der Preis {n} lang negativ, an {days}.",
        "recent_neg_none": "In diesem Zeitraum hatte keine Viertelstunde einen negativen Preis.",
        "recent_days": "Der günstigste Tag war der {low} ({lowp} ct), der teuerste der {high} ({highp} ct).",
        "cheaper": "günstiger",
        "dearer": "teurer",
        "archive_facts": "Von {first} bis {last} war {low} der günstigste Monat ({lowp} ct) und {high} der teuerste ({highp} ct). In diesen Monaten war der Preis insgesamt {neg} lang negativ.",
        "home_today_hours": "Heute: günstigste Stunde {low} ({lowp} ct), teuerste {high} ({highp} ct).",
        "home_tomorrow_hours": "Morgen: günstigste Stunde {low} ({lowp} ct), teuerste {high} ({highp} ct).",
        "year_line": "{country}: im Schnitt {avg} ct/kWh.",
        "year_winter": "Von Dezember bis Februar war Strom im Schnitt zwischen {la} und {lb} Uhr am günstigsten ({lp} ct) und zwischen {ha} und {hb} Uhr am teuersten ({hp} ct).",
        "year_summer": "Von Juni bis August war der günstigste Block {la} bis {lb} Uhr ({lp} ct), der teuerste {ha} bis {hb} Uhr ({hp} ct).",
        "year_neg": "Der Preis war {n} lang negativ, an {days}.",
        "year_neg_none": "Keine Viertelstunde hatte einen negativen Preis.",
        "guide_link": "Ratgeber",
        "about_link": "Über diese Seite",
        "link_guide": "Ratgeber: so funktioniert der Day-Ahead-Preis",
        "month_neg_none": "Keine einzige Viertelstunde hatte einen negativen Preis.",
        "month_extreme": "Die günstigste Viertelstunde lag bei {low} am {lowd} um {lowt}, die teuerste bei {high} am {highd} um {hight}.",
        "month_missing": "Keine vollständigen Daten für: {days}.",
        "month_chart_title": "Mittelwert pro Tag",
        "month_chart_aria": "Balkendiagramm des mittleren Strompreises pro Tag im {month}.",
        "profile_title": "Mittelwert pro Tageszeit",
        "profile_note": "So sah ein durchschnittlicher Tag im {month} aus. Die günstigste Stunde war im Schnitt {low} ({lowp} ct), die teuerste {high} ({highp} ct).",
        "profile_aria": "Balkendiagramm des mittleren Strompreises pro Stunde des Tages im {month}.",
        "days_title": "Alle Tage",
        "col_date": "Datum",
        "col_low_hour": "Günstigste Stunde",
        "col_high_hour": "Teuerste Stunde",
        "col_neg": "Negativ",
        "col_neg_h": "Negativ (Std.)",
        "csv_link": "Viertelstundenpreise {month} herunterladen (CSV, EUR/MWh)",
        "prev_month": "Vormonat",
        "next_month": "Nächster Monat",
        "archive_title": "Strompreis pro Monat: Verlauf | {country}",
        "archive_h1": "Strompreis pro Monat",
        "archive_desc": "Mittlerer Börsenstrompreis pro Monat in {country} seit {first}. {last}: {avg} ct/kWh.",
        "archive_intro": "Mittlerer Börsenstrompreis pro Monat in {country}, von {first} bis {last}. Ein Klick auf einen Monat zeigt alle Tage.",
        "col_month": "Monat",
        "archive_chart_aria": "Balkendiagramm des mittleren Strompreises pro Monat.",
        "countries_title": "Vergleich mit den Nachbarländern",
        "countries_note": "Mittelwert pro Monat in ct/kWh, Börsenstrompreis.",
        "best_title": "Wann ist Strom am günstigsten? Waschmaschine, E-Auto laden, Wärmepumpe | {country}",
        "best_h1": "Wann ist Strom am günstigsten?",
        "best_desc": "Beste Zeit für Waschmaschine, Geschirrspüler, E-Auto und Wärmepumpe in {country}, berechnet mit den Strompreisen von heute und morgen.",
        "best_sub": "{country}, heute und morgen, ab {from} Uhr",
        "best_sub_today": "{country}, heute, ab {from} Uhr. Die Preise für morgen kommen gegen 13:00 Uhr.",
        "best_intro": "Die günstigsten Blöcke nach den Day-Ahead-Preisen. Der Block ist zusammenhängend, denn ein Gerät hört nicht mittendrin auf.",
        "col_device": "Gerät",
        "col_start": "Bester Start",
        "col_saving": "Teuerster Block",
        "dev_wash": "Waschmaschine",
        "dev_dish": "Geschirrspüler",
        "dev_ev": "E-Auto laden",
        "dev_hp": "Wärmepumpe oder Warmwasserspeicher",
        "day_title": "Lieber tagsüber?",
        "day_note": "Waschmaschine zwischen 07:00 und 22:00 Uhr: {start} ({avg} ct im Schnitt).",
        "day_none": "Zwischen 07:00 und 22:00 Uhr bleibt kein Block von 2 Stunden mehr.",
        "ev_title": "E-Auto laden",
        "ev_note": "40 kWh im günstigsten 4-Stunden-Block kosten {best} zum Börsenpreis. Im teuersten 4-Stunden-Block sind es {worst}.",
        "hp_title": "Wärmepumpe und Warmwasser",
        "hp_note": "Eine Wärmepumpe läuft oft den ganzen Tag. Den Warmwasserspeicher oder Pufferspeicher kannst du in den günstigsten Stunden unten aufheizen.",
        "hp_list": "Die 6 günstigsten Stunden",
        "best_chart_title": "Preis pro Viertelstunde, heute und morgen",
        "best_chart_aria": "Balkendiagramm des Strompreises pro Viertelstunde, heute und morgen.",
        "from": "ab",
        "past": "vorbei",
        "home_pending": "gegen 13 Uhr",
        "home_title": "Strompreis heute pro Stunde: Niederlande, Belgien, Deutschland, Österreich",
        "legal_link": "Impressum",
        "privacy_link": "Datenschutz",
        "footer_indep": "Unabhängige Seite, nicht offiziell. Börsenstrompreise ohne Steuern und Abgaben, wenn nicht anders angegeben.",
        "footer_source": "Quelle: {smard}, über {ec}, Lizenz {cc}. Umgerechnet in ct/kWh, Stunden- und Tagesmittel berechnet.",
        "footer_made": "Eine Seite von {sillapps}",
        "other_countries": "Andere Länder",
        "lang_switch": "Sprache",
        "see_also": "Siehe auch",
        "link_tomorrow": "Strompreis morgen",
        "link_today": "Strompreis heute",
        "link_best": "beste Zeit für Waschmaschine und E-Auto",
        "link_month": "Strompreis {month}",
        "link_archive": "alle Monate",
    },
}

# Autriche : mêmes textes, quelques mots propres
TEXTS_AT = {
    "today_title": "Strompreis heute pro Stunde, {date} | Österreich",
}
