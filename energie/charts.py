"""Graphiques en barres : SVG étiré (barres) + étiquettes en HTML (texte toujours lisible).

Lisible sans JavaScript, aucune dépendance.
"""
from html import escape


def _nice_step(span):
    for s in (0.5, 1, 2, 2.5, 5, 10, 20, 25, 50, 100, 200, 250, 500):
        if span / s <= 5:
            return s
    return 1000


def levels(vals):
    """Classe de chaque valeur : neg, lo, mid, hi (tiers de la série)."""
    pos = sorted(v for v in vals if v is not None)
    if not pos:
        return []
    a = pos[len(pos) // 3]
    b = pos[(2 * len(pos)) // 3]
    out = []
    for v in vals:
        if v is None:
            out.append("")
        elif v < 0:
            out.append("neg")
        elif v <= a:
            out.append("lo")
        elif v >= b:
            out.append("hi")
        else:
            out.append("mid")
    return out


def bar_chart(vals, xticks, aria, fmt, titles=None, band=None, cls=None, ylabel="ct/kWh",
              data_attrs="", height_class=""):
    """vals : liste de nombres (ou None), en ct/kWh.
    xticks : [(index, libellé)] ; band : (début, fin) en index, surligné.
    fmt : fonction de formatage des nombres pour l'axe.
    """
    n = len(vals)
    known = [v for v in vals if v is not None]
    lo = min(0.0, min(known))
    hi = max(0.0, max(known))
    if hi - lo < 1e-9:
        hi = lo + 1
    step = _nice_step(hi - lo)
    # bornes arrondies au pas
    import math
    lo_r = math.floor(lo / step) * step
    hi_r = math.ceil(hi / step) * step
    if hi_r - hi < step * 0.08:
        hi_r += 0  # pas de marge inutile
    span = hi_r - lo_r

    def y(v):
        return 100.0 * (hi_r - v) / span

    cls = cls or levels(vals)
    parts = []
    # grille
    ticks = []
    t = lo_r
    while t <= hi_r + 1e-9:
        ticks.append(t)
        t += step
    for t in ticks:
        parts.append('<line x1="0" x2="%d" y1="%.2f" y2="%.2f" class="%s" vector-effect="non-scaling-stroke"/>'
                     % (n, y(t), y(t), "zero" if abs(t) < 1e-9 else "grid"))
    if band:
        parts.append('<rect class="band" x="%d" width="%d" y="0" height="100"/>' % (band[0], band[1] - band[0]))
    bars = []
    y0 = y(0)
    for i, v in enumerate(vals):
        if v is None:
            bars.append('<rect class="none" x="%d" width="0" y="0" height="0"/>' % i)
            continue
        top = min(y(v), y0)
        h = max(abs(y(v) - y0), 0.35)
        title = ("<title>%s</title>" % escape(titles[i])) if titles else ""
        bars.append('<rect class="%s" x="%.2f" width="%.2f" y="%.2f" height="%.2f">%s</rect>'
                    % (cls[i], i + 0.12, 0.76, top, h, title))
    svg = ('<svg viewBox="0 0 %d 100" preserveAspectRatio="none" role="img" aria-label="%s"%s>%s<g class="bars">%s</g></svg>'
           % (n, escape(aria), (" " + data_attrs) if data_attrs else "", "".join(parts), "".join(bars)))
    ylab = "".join('<span style="top:%.1f%%">%s</span>' % (y(t), fmt(t, 0 if step >= 1 else 1)) for t in ticks)
    xlab = "".join('<span style="left:%.2f%%">%s</span>' % (100.0 * (i + 0.5) / n, escape(lbl)) for i, lbl in xticks)
    return ('<figure class="chart%s"><div class="plot">%s<div class="yl" aria-hidden="true">%s</div></div>'
            '<div class="xl" aria-hidden="true">%s</div><figcaption class="unit">%s</figcaption></figure>'
            % ((" " + height_class) if height_class else "", svg, ylab, xlab, escape(ylabel)))
