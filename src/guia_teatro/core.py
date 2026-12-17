"""Core of ARA 1346 Theatre Guide.

Scores theatre stops against the visitor's interests, fits the best
story into a time budget (greedy by score per minute) and orders the
included route chronologically. Pure standard library.
"""


class GuideError(ValueError):
    pass


def _round2(n):
    return round(float(n) + 1e-9, 2)


def era_of(year):
    if year < 1946:
        return "classic"
    if year < 1990:
        return "modern"
    return "contemporary"


def score_stop(stop, interests):
    """Interest 0-100 plus 12 per matching theme, capped at 100."""
    wanted = {str(t).strip().lower() for t in interests}
    matches = sum(1 for t in stop["themes"] if t.strip().lower() in wanted)
    return _round2(min(100.0, stop["interest"] + 12 * matches)), matches


def validate_stops(raw):
    if not isinstance(raw, list) or not raw:
        raise GuideError("stops must be a non-empty array")
    seen = set()
    stops = []
    for i, entry in enumerate(raw):
        if not isinstance(entry, dict):
            raise GuideError(f"stops[{i}] must be an object")
        sid = str(entry.get("id", "")).strip()
        if not sid:
            raise GuideError(f"stops[{i}]: id is required")
        if sid in seen:
            raise GuideError(f"duplicate id: {sid}")
        seen.add(sid)
        name = str(entry.get("name", "")).strip()
        if not name:
            raise GuideError(f"stop {sid}: name is required")
        year = entry.get("year")
        if not isinstance(year, int) or isinstance(year, bool) or not 1500 <= year <= 2026:
            raise GuideError(f"stop {sid}: year must be an integer 1500..2026")
        minutes = entry.get("minutes")
        if not isinstance(minutes, (int, float)) or isinstance(minutes, bool) \
                or not 5 <= minutes <= 240:
            raise GuideError(f"stop {sid}: minutes must be 5..240")
        interest = entry.get("interest")
        if not isinstance(interest, (int, float)) or isinstance(interest, bool) \
                or not 0 <= interest <= 100:
            raise GuideError(f"stop {sid}: interest must be 0..100")
        themes = entry.get("themes", [])
        if not isinstance(themes, list) or not all(isinstance(t, str) for t in themes):
            raise GuideError(f"stop {sid}: themes must be an array of strings")
        stops.append({
            "id": sid, "name": name, "year": year, "minutes": minutes,
            "interest": interest, "themes": list(themes),
            "accessible": bool(entry.get("accessible", False)),
        })
    return stops


def guide(raw_stops, budget_minutes=180, interests=None):
    stops = validate_stops(raw_stops)
    if not isinstance(budget_minutes, (int, float)) or isinstance(budget_minutes, bool) \
            or not 15 <= budget_minutes <= 1440:
        raise GuideError("budgetMinutes must be 15..1440")
    interests = list(interests or [])
    if not all(isinstance(t, str) for t in interests):
        raise GuideError("interests must be an array of strings")

    scored = []
    for stop in stops:
        score, matches = score_stop(stop, interests)
        scored.append({**stop, "score": score, "themeMatches": matches,
                       "efficiency": _round2(score / stop["minutes"])})

    by_efficiency = sorted(scored, key=lambda s: (-s["efficiency"], -s["score"], s["id"]))
    included_ids, used = set(), 0
    for stop in by_efficiency:
        if used + stop["minutes"] <= budget_minutes:
            included_ids.add(stop["id"])
            used += stop["minutes"]

    def decorate(stop):
        label = "included" if stop["id"] in included_ids else "waitlist"
        era = era_of(stop["year"])
        themes = ", ".join(stop["themes"]) or "—"
        story = (f"{era} era · {stop['minutes']} min · themes: {themes}"
                 + (" · step-free access" if stop["accessible"] else "")
                 + (f" · {stop['themeMatches']} interest match(es)" if stop["themeMatches"] else "")
                 + (" · in the route" if label == "included" else " · waitlist (budget)"))
        return {**stop, "label": label, "era": era, "title": stop["name"], "detail": story}

    included = sorted((decorate(s) for s in scored if s["id"] in included_ids),
                      key=lambda s: (s["year"], s["id"]))
    waitlist = sorted((decorate(s) for s in scored if s["id"] not in included_ids),
                      key=lambda s: (-s["score"], s["id"]))
    items = included + waitlist
    top = max(scored, key=lambda s: (s["score"], ))
    top = sorted([s for s in scored if s["score"] == top["score"]], key=lambda s: s["id"])[0]
    years = [s["year"] for s in included] or [s["year"] for s in scored]
    summary = {
        "count": len(scored),
        "included": len(included),
        "waitlist": len(waitlist),
        "budgetMinutes": budget_minutes,
        "usedMinutes": used,
        "remainingMinutes": budget_minutes - used,
        "accessibleIncluded": sum(1 for s in included if s["accessible"]),
        "meanScore": _round2(sum(s["score"] for s in scored) / len(scored)),
        "topId": top["id"],
        "topTitle": top["name"],
        "yearSpan": max(years) - min(years),
        "route": [s["id"] for s in included],
    }
    return {"agente": "ara1346", "referenceDate": "2026-12-17",
            "interests": interests, "items": items, "summary": summary}


def guide_input(data):
    if isinstance(data, list):
        return guide(data)
    if isinstance(data, dict):
        return guide(data.get("stops"), data.get("budgetMinutes", 180),
                     data.get("interests", []))
    raise GuideError("input must be an array or {stops:[...],budgetMinutes:n,interests:[...]}")


DEMO_STOPS = [
    {"id": "T1", "name": "Old Municipal Stage", "year": 1911, "minutes": 45, "interest": 88, "themes": ["tragedy", "architecture"], "accessible": True},
    {"id": "T2", "name": "Puppet Workshop Alley", "year": 1968, "minutes": 30, "interest": 76, "themes": ["puppetry", "backstage"], "accessible": False},
    {"id": "T3", "name": "Mask Maker's Atelier", "year": 1935, "minutes": 40, "interest": 82, "themes": ["backstage", "craft"], "accessible": True},
    {"id": "T4", "name": "Open-Air Amphitheatre", "year": 1999, "minutes": 60, "interest": 70, "themes": ["comedy"], "accessible": True},
    {"id": "T5", "name": "Radio Drama Studio", "year": 1952, "minutes": 35, "interest": 81, "themes": ["backstage", "tragedy"], "accessible": True},
    {"id": "T6", "name": "Street Theatre Corner", "year": 1983, "minutes": 25, "interest": 68, "themes": ["comedy", "street"], "accessible": True},
    {"id": "T7", "name": "Costume Vault", "year": 1947, "minutes": 50, "interest": 79, "themes": ["craft", "backstage"], "accessible": False},
    {"id": "T8", "name": "New Black-Box Theatre", "year": 2016, "minutes": 40, "interest": 73, "themes": ["tragedy", "experiment"], "accessible": True},
]


def demo():
    return guide(DEMO_STOPS, budget_minutes=180, interests=["tragedy", "backstage"])


TITLES = {
    "en": "ARA 1346 Theatre Guide — demo (fictional stops) (2026-12-17)",
    "pt": "ARA 1346 Guia de Teatro — demo (paradas fictícias) (2026-12-17)",
    "es": "ARA 1346 Guía de Teatro — demo (paradas ficticias) (2026-12-17)",
}


def report(result, lang="en"):
    s = result["summary"]
    lines = [
        TITLES.get(lang, TITLES["en"]),
        f"Stops: {s['count']} · In route: {s['included']} · Budget: {s['usedMinutes']}/{s['budgetMinutes']} min "
        f"(remaining {s['remainingMinutes']}) · Accessible in route: {s['accessibleIncluded']}",
        f"Interests: {', '.join(result['interests']) or '—'} · Story span: {s['yearSpan']} years · Route: {' -> '.join(s['route'])}",
        "",
    ]
    for item in result["items"]:
        lines.append(f"  {item['id']:<4} {item['name']:<26} {item['year']}  {item['minutes']:>3} min  "
                     f"score {item['score']:>6}  {item['label']}")
    lines += ["", f"Top stop: {s['topId']} — {s['topTitle']}"]
    return "\n".join(lines) + "\n"


def _esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def chart_svg():
    """Deterministic SVG bar chart of the demo scores."""
    result = demo()
    items = sorted(result["items"], key=lambda i: (-i["score"], i["id"]))
    row_h, top, width = 34, 64, 860
    height = top + len(items) * row_h + 28
    rows = []
    for idx, item in enumerate(items):
        y = top + idx * row_h
        bw = round(item["score"] / 100 * 420)
        fill = "#f5c542" if item["label"] == "included" else "#7a6234"
        rows.append(
            f'<text x="24" y="{y + 16}" fill="#f2e8d5" font-size="14">{_esc(item["name"])}</text>'
            f'<rect x="380" y="{y}" width="{bw}" height="18" rx="9" fill="{fill}"/>'
            f'<text x="{392 + bw}" y="{y + 15}" fill="#ff8a5c" font-size="14" font-weight="bold">{item["score"]:.2f}</text>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="ARA 1346 stop scores">\n'
        f'<rect width="{width}" height="{height}" rx="18" fill="#1c1408"/>\n'
        '<text x="24" y="38" fill="#f4f1ea" font-size="22" font-weight="bold">ARA 1346 · Theatre Guide — interest score (demo)</text>\n'
        + "\n".join(rows) + "\n</svg>\n"
    )
