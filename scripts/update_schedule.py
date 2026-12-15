#!/usr/bin/env python3
"""
SporYayin — Cok Kaynakli Ucretsiz Otomatik Veri Toplayici
- ESPN Public Scoreboard API (Futbol onemli/onemsiz ligler, NBA/NCAA, UFC/MMA, ATP/WTA Tenis, F1/IndyCar/NASCAR)
- Jolpica F1 API (Formula 1 takvimi ve seanslari)
- Spor Ekrani (Turkiye TV & Dijital Platform canli yayin akisi)
- Istege bagli data/manual_overrides.json (Yagli Gures, Semih Sayginer vb.)
"""

import datetime
import json
import re
import urllib.request
from pathlib import Path

try:
    import requests
    from bs4 import BeautifulSoup
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

UA = "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
TR_OFFSET = datetime.timezone(datetime.timedelta(hours=3))

TURKISH_ATHLETE_PATTERNS = [
    r"\bturk(?:ey|iye|ish)?\b", r"\(tur\)", r"\btürkiye\b",
    r"ibo aslan", r"ibrahim aslan", r"g[oö]khan saki", r"alptekin [oö]zk[ıi]l[ıi][cç]",
    r"kaan ofli", r"volkan oezdemir", r"volkan [oö]zdemir", r"kerim engizek",
    r"busenaz s[uü]rmeneli", r"buse naz [cç]ak[ıi]ro[gğ]lu", r"avni y[ıi]ld[ıi]r[ıi]m",
    r"hatice akba[sş]", r"esra y[ıi]ld[ıi]z", r"samet g[uü]m[uü][sş]", r"agit kabayel",
    r"zeynep s[oö]nmez", r"altu[gğ] [cç]elikbilek", r"cem [ıi]lkel", r"ergi k[ıi]rk[ıi]n",
    r"[cç]a[gğ]la b[uü]y[uü]kak[cç]ay", r"yank[ıi] erel", r"berfu cengiz", r"ipek [oö]z",
    r"taha akg[uü]l", r"r[ıi]za kayaalp", r"buse tosun", r"yasemin adar", r"feyzullah akt[uü]rk",
    r"evin demirhan", r"nesrin ba[sş]", r"kerem kamal", r"enes ba[sş]ar",
    r"ersu [sş]a[sş]ma", r"tu[gğ]ba dan[ıi][sş]maz", r"yasemin can", r"necati er",
    r"emel dereli", r"alperen acet", r"berke ak[cç]am", r"mikdat sevler",
    r"muhammed furkan [oö]zbek", r"cansu bekta[sş]", r"yusuf fehmi gen[cç]",
    r"nuray g[uü]ng[oö]r", r"gamze altun", r"kaan kahriman",
    r"semih sayg[ıi]ner",
]
TURKISH_REGEX = re.compile("|".join(TURKISH_ATHLETE_PATTERNS), re.IGNORECASE)

LEAGUE_BROADCASTS = {
    "tur.1": {
        "TR": [{"name": "beIN Sports 1", "type": "tv", "note": "Uydu / Kablo"}, {"name": "TOD (beIN Connect)", "type": "digital", "note": "Dijital Platform"}],
        "FR": [{"name": "beIN Sports Max", "type": "tv", "note": "Fransa"}],
        "US": [{"name": "beIN Sports USA", "type": "tv", "note": "ABD"}, {"name": "Fanatiz", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "beIN Sports Canada", "type": "tv", "note": "Kanada"}, {"name": "fuboTV Canada", "type": "digital", "note": "Dijital Platform"}],
    },
    "tur.2": {
        "TR": [{"name": "TRT Spor", "type": "tv", "note": "Şifresiz TV"}, {"name": "beIN Sports 2", "type": "tv", "note": "Uydu / Kablo"}, {"name": "tabii", "type": "digital", "note": "Dijital Platform"}],
    },
    "eng.1": {
        "TR": [{"name": "beIN Sports 3", "type": "tv", "note": "Uydu / Kablo"}, {"name": "TOD", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "Sky Sports Premier League", "type": "tv", "note": "İngiltere"}, {"name": "NOW TV", "type": "digital", "note": "Dijital Platform"}],
        "DE": [{"name": "Sky Sport Premier League", "type": "tv", "note": "Almanya"}, {"name": "WOW", "type": "digital", "note": "Dijital Platform"}],
        "FR": [{"name": "Canal+ Foot", "type": "tv", "note": "Fransa"}, {"name": "myCANAL", "type": "digital", "note": "Dijital Platform"}],
        "ES": [{"name": "DAZN España", "type": "digital", "note": "İspanya"}],
        "US": [{"name": "USA Network / NBC", "type": "tv", "note": "ABD"}, {"name": "Peacock", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "fuboTV Canada", "type": "digital", "note": "Kanada"}],
    },
    "eng.2": {
        "TR": [{"name": "TV8,5 / Exxen", "type": "digital", "note": "Seçili Maçlar"}],
        "GB": [{"name": "Sky Sports Football", "type": "tv", "note": "İngiltere"}, {"name": "Sky Sports+", "type": "digital", "note": "Dijital Platform"}],
        "US": [{"name": "Paramount+", "type": "digital", "note": "ABD"}],
        "CA": [{"name": "DAZN Canada", "type": "digital", "note": "Kanada"}],
    },
    "esp.1": {
        "TR": [{"name": "S Sport", "type": "tv", "note": "Uydu / Kablo"}, {"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}],
        "ES": [{"name": "Movistar LaLiga TV", "type": "tv", "note": "İspanya"}, {"name": "DAZN España", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "Premier Sports 1", "type": "tv", "note": "İngiltere"}],
        "DE": [{"name": "DAZN Germany", "type": "digital", "note": "Almanya"}],
        "US": [{"name": "ESPN Deportes", "type": "tv", "note": "ABD"}, {"name": "ESPN+", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN+", "type": "digital", "note": "Kanada"}],
    },
    "ita.1": {
        "TR": [{"name": "S Sport 2", "type": "tv", "note": "Uydu / Kablo"}, {"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}],
        "IT": [{"name": "DAZN Italia", "type": "digital", "note": "İtalya"}, {"name": "Sky Sport Calcio", "type": "tv", "note": "İtalya"}],
        "GB": [{"name": "TNT Sports 1", "type": "tv", "note": "İngiltere"}, {"name": "Discovery+", "type": "digital", "note": "Dijital Platform"}],
        "US": [{"name": "Paramount+", "type": "digital", "note": "ABD"}],
        "CA": [{"name": "fuboTV Canada", "type": "digital", "note": "Kanada"}],
    },
    "ger.1": {
        "TR": [{"name": "beIN Sports 4", "type": "tv", "note": "Uydu / Kablo"}, {"name": "Tivibu Spor 1", "type": "tv", "note": "Uydu / IPTV"}, {"name": "TOD", "type": "digital", "note": "Dijital Platform"}],
        "DE": [{"name": "Sky Sport Bundesliga", "type": "tv", "note": "Almanya"}, {"name": "DAZN Germany", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "Sky Sports Football", "type": "tv", "note": "İngiltere"}],
        "US": [{"name": "ESPN+", "type": "digital", "note": "ABD"}],
        "CA": [{"name": "DAZN Canada", "type": "digital", "note": "Kanada"}],
    },
    "fra.1": {
        "TR": [{"name": "beIN Sports 4", "type": "tv", "note": "Uydu / Kablo"}, {"name": "TOD", "type": "digital", "note": "Dijital Platform"}],
        "FR": [{"name": "DAZN France", "type": "digital", "note": "Fransa"}, {"name": "beIN Sports 1 FR", "type": "tv", "note": "Fransa"}],
        "US": [{"name": "beIN Sports USA", "type": "tv", "note": "ABD"}, {"name": "Fanatiz", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "beIN Sports Canada", "type": "tv", "note": "Kanada"}],
    },
    "uefa": {
        "TR": [{"name": "TRT 1 / TRT Spor", "type": "tv", "note": "Şifresiz TV"}, {"name": "tabii Spor", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "TNT Sports 1", "type": "tv", "note": "İngiltere"}, {"name": "Discovery+", "type": "digital", "note": "Dijital Platform"}],
        "DE": [{"name": "DAZN Germany", "type": "digital", "note": "Almanya"}],
        "FR": [{"name": "Canal+", "type": "tv", "note": "Fransa"}],
        "ES": [{"name": "Movistar Liga de Campeones", "type": "tv", "note": "İspanya"}],
        "US": [{"name": "Paramount+", "type": "digital", "note": "ABD"}],
        "CA": [{"name": "DAZN Canada", "type": "digital", "note": "Kanada"}],
    },
    "minor_eu_soccer": {
        "TR": [{"name": "TV8,5", "type": "tv", "note": "Seçili Maçlar"}, {"name": "Exxen", "type": "digital", "note": "Dijital Platform"}],
        "NL": [{"name": "ESPN NL", "type": "tv", "note": "Hollanda"}],
        "US": [{"name": "ESPN+", "type": "digital", "note": "ABD"}],
    },
    "nba": {
        "TR": [{"name": "S Sport", "type": "tv", "note": "Uydu / Kablo"}, {"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}, {"name": "NBA League Pass", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "TNT Sports 2", "type": "tv", "note": "İngiltere"}],
        "DE": [{"name": "DAZN Germany", "type": "digital", "note": "Almanya"}],
        "FR": [{"name": "beIN Sports 1 FR", "type": "tv", "note": "Fransa"}],
        "US": [{"name": "ESPN / TNT", "type": "tv", "note": "ABD"}, {"name": "NBA League Pass", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN / Sportsnet", "type": "tv", "note": "Kanada"}, {"name": "Sportsnet+", "type": "digital", "note": "Dijital Platform"}],
    },
    "ncaa": {
        "US": [{"name": "ESPN / ESPN2", "type": "tv", "note": "ABD"}, {"name": "ESPN+", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN+", "type": "digital", "note": "Kanada"}],
    },
    "ufc": {
        "TR": [{"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "TNT Sports 1", "type": "tv", "note": "İngiltere"}, {"name": "Discovery+", "type": "digital", "note": "Dijital Platform"}],
        "DE": [{"name": "DAZN Germany", "type": "digital", "note": "Almanya"}],
        "FR": [{"name": "RMC Sport 2", "type": "tv", "note": "Fransa"}],
        "US": [{"name": "ESPN", "type": "tv", "note": "ABD"}, {"name": "ESPN+", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "Sportsnet 360", "type": "tv", "note": "Kanada"}, {"name": "Sportsnet+", "type": "digital", "note": "Dijital Platform"}],
    },
    "tennis": {
        "TR": [{"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}, {"name": "Eurosport 1", "type": "tv", "note": "Grand Slam"}],
        "GB": [{"name": "Sky Sports Tennis", "type": "tv", "note": "İngiltere"}],
        "DE": [{"name": "Sky Sport Tennis DE", "type": "tv", "note": "Almanya"}],
        "FR": [{"name": "Eurosport FR", "type": "tv", "note": "Fransa"}],
        "US": [{"name": "Tennis Channel", "type": "tv", "note": "ABD"}, {"name": "Tennis Channel Plus", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN+", "type": "digital", "note": "Kanada"}],
    },
    "f1": {
        "TR": [{"name": "beIN Sports 4", "type": "tv", "note": "Uydu / Kablo"}, {"name": "TOD", "type": "digital", "note": "Dijital Platform"}, {"name": "F1 TV Pro", "type": "digital", "note": "Resmi Platform"}],
        "GB": [{"name": "Sky Sports F1", "type": "tv", "note": "İngiltere"}, {"name": "NOW TV", "type": "digital", "note": "Dijital Platform"}],
        "DE": [{"name": "Sky Sport F1", "type": "tv", "note": "Almanya"}],
        "NL": [{"name": "Viaplay NL", "type": "digital", "note": "Hollanda"}],
        "US": [{"name": "ESPN / ESPN2", "type": "tv", "note": "ABD"}, {"name": "F1 TV Pro", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN", "type": "tv", "note": "Kanada"}, {"name": "TSN+", "type": "digital", "note": "Dijital Platform"}],
    },
    "motor_other": {
        "TR": [{"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "Sky Sports F1 / TNT", "type": "tv", "note": "İngiltere"}],
        "US": [{"name": "NBC / FOX", "type": "tv", "note": "ABD"}, {"name": "Peacock", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN+", "type": "digital", "note": "Kanada"}],
    },
}

ESPN_FEEDS = [
    ("soccer/tur.1", "futbol", "Trendyol Süper Lig", "important", "tur.1", None),
    ("soccer/eng.1", "futbol", "Premier League", "important", "eng.1", None),
    ("soccer/esp.1", "futbol", "La Liga", "important", "esp.1", None),
    ("soccer/ita.1", "futbol", "Serie A", "important", "ita.1", None),
    ("soccer/ger.1", "futbol", "Bundesliga", "important", "ger.1", None),
    ("soccer/fra.1", "futbol", "Ligue 1", "important", "fra.1", None),
    ("soccer/uefa.champions", "futbol", "UEFA Şampiyonlar Ligi", "important", "uefa", None),
    ("soccer/uefa.europa", "futbol", "UEFA Avrupa Ligi", "important", "uefa", None),
    ("soccer/uefa.europa.conf", "futbol", "UEFA Konferans Ligi", "important", "uefa", None),
    ("soccer/tur.2", "futbol", "Trendyol 1. Lig", "unimportant", "tur.2", None),
    ("soccer/eng.2", "futbol", "EFL Championship", "unimportant", "eng.2", None),
    ("soccer/ned.1", "futbol", "Eredivisie", "unimportant", "minor_eu_soccer", None),
    ("soccer/por.1", "futbol", "Primeira Liga", "unimportant", "minor_eu_soccer", None),
    ("soccer/bel.1", "futbol", "Belçika Pro League", "unimportant", "minor_eu_soccer", None),
    ("soccer/sco.1", "futbol", "İskoçya Premiership", "unimportant", "minor_eu_soccer", None),
    ("basketball/nba", "basketbol", "NBA", "important", "nba", None),
    ("basketball/mens-college-basketball", "basketbol", "NCAA Basketbol", "unimportant", "ncaa", None),
    ("mma/ufc", "mma", "UFC", "important", "ufc", None),
    ("tennis/atp", "tenis", "ATP Tour", "important", "tennis", None),
    ("tennis/wta", "tenis", "WTA Tour", "important", "tennis", None),
    ("racing/f1", "motor", "Formula 1", "important", "f1", "f1"),
    ("racing/irl", "motor", "IndyCar Series", "important", "motor_other", "diger"),
    ("racing/nascar-premier", "motor", "NASCAR Cup Series", "important", "motor_other", "diger"),
]


def fetch_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def format_tr_time(iso_str):
    try:
        dt = datetime.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.astimezone(TR_OFFSET).strftime("%H:%M")
    except Exception:
        return "TBA"


def is_digital_channel(name):
    return bool(re.search(
        r"plus|\+|tod|exxen|tabii|dazn|peacock|paramount|prime|apple tv|youtube|blutv|max|discovery|now tv|fubo|fanatiz|f1 tv|league pass|fight pass|uww|wta tv|stream|web|app|gem|iplayer",
        name,
        re.IGNORECASE,
    ))


def clone_broadcasts(bkey):
    base = LEAGUE_BROADCASTS.get(bkey, {})
    return {cc: [dict(item) for item in chs] for cc, chs in base.items()}


def merge_espn_us_broadcasts(broadcasts, espn_event):
    comps = espn_event.get("competitions") or []
    if not comps:
        return broadcasts
    b_list = comps[0].get("broadcasts") or []
    us_live = []
    seen = set()
    for b in b_list:
        for name in (b.get("names") or []):
            if name and name not in seen:
                seen.add(name)
                us_live.append({
                    "name": name,
                    "type": "digital" if is_digital_channel(name) else "tv",
                    "note": "ESPN Canlı Yayın Bilgisi",
                })
    if us_live:
        broadcasts["US"] = us_live
    return broadcasts


def collect_espn(days):
    from concurrent.futures import ThreadPoolExecutor, as_completed
    events = []
    valid_isos = {d.isoformat() for d in days}

    def fetch_one(day_obj, feed):
        path, sport, league_name, importance, bkey, motor_sub = feed
        d_str = day_obj.strftime("%Y%m%d")
        url = f"https://site.api.espn.com/apis/site/v2/sports/{path}/scoreboard?dates={d_str}&limit=100"
        out = []
        try:
            data = fetch_json(url, timeout=8)
        except Exception:
            return out
        for ev in (data.get("events") or []):
            raw_date = ev.get("date") or ""
            try:
                dt_tr = datetime.datetime.fromisoformat(raw_date.replace("Z", "+00:00")).astimezone(TR_OFFSET)
                date_iso = dt_tr.date().isoformat()
                time_tr = dt_tr.strftime("%H:%M")
            except Exception:
                continue
            if date_iso not in valid_isos:
                continue
            title = ev.get("name") or ev.get("shortName") or "Müsabaka"
            bcasts = merge_espn_us_broadcasts(clone_broadcasts(bkey), ev)
            rec = {
                "id": f"espn-{path.replace('/', '_')}-{ev.get('id')}",
                "dateIso": date_iso,
                "sport": sport,
                "importance": importance,
                "hasTurkishAthlete": bool(TURKISH_REGEX.search(title)),
                "time": time_tr,
                "league": league_name,
                "title": title,
                "source": "live",
                "sourceLabel": "ESPN API",
                "broadcasts": bcasts,
            }
            if motor_sub:
                rec["motorSub"] = motor_sub
            out.append(rec)
        return out

    query_days = [days[0] - datetime.timedelta(days=1)] + list(days)
    tasks = [(d, feed) for d in query_days for feed in ESPN_FEEDS]
    with ThreadPoolExecutor(max_workers=16) as pool:
        futs = [pool.submit(fetch_one, d, f) for d, f in tasks]
        for fut in as_completed(futs):
            try:
                events.extend(fut.result())
            except Exception:
                pass
    return events


def collect_jolpica_f1(days):
    events = []
    valid_isos = {d.isoformat() for d in days}
    try:
        data = fetch_json("https://api.jolpi.ca/ergast/f1/current.json", timeout=10)
        races = data.get("MRData", {}).get("RaceTable", {}).get("Races", [])
    except Exception:
        return events

    for race in races:
        r_name = race.get("raceName", "Formula 1 Grand Prix")
        sessions = [
            ("Yarış", race.get("date"), race.get("time")),
            ("Sıralama Turları", (race.get("Qualifying") or {}).get("date"), (race.get("Qualifying") or {}).get("time")),
            ("Sprint", (race.get("Sprint") or {}).get("date"), (race.get("Sprint") or {}).get("time")),
        ]
        for label, d_str, t_str in sessions:
            if not d_str or d_str not in valid_isos:
                continue
            iso_dt = f"{d_str}T{t_str or '14:00:00Z'}"
            events.append({
                "id": f"jolpica-f1-{race.get('round')}-{label.lower().replace(' ', '_')}",
                "dateIso": d_str,
                "sport": "motor",
                "motorSub": "f1",
                "importance": "important",
                "hasTurkishAthlete": False,
                "time": format_tr_time(iso_dt),
                "league": "Formula 1",
                "title": f"{r_name} — {label}",
                "source": "live",
                "sourceLabel": "Jolpica F1 API",
                "broadcasts": clone_broadcasts("f1"),
            })
    return events


def collect_sporekrani_tr(days):
    if not HAS_REQUESTS:
        return []
    events = []
    valid_isos = {d.isoformat() for d in days}
    try:
        r = requests.get("https://www.sporekrani.com/", headers={"User-Agent": UA}, timeout=12)
        if r.status_code != 200:
            return []
        soup = BeautifulSoup(r.text, "html.parser")
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                ld = json.loads(script.string or "{}")
            except Exception:
                continue
            items = ld if isinstance(ld, list) else [ld]
            for item in items:
                if item.get("@type") != "SportsEvent":
                    continue
                name = (item.get("name") or "").strip()
                start = item.get("startDate") or ""
                if not name or not start or start[:10] not in valid_isos:
                    continue
                date_iso = start[:10]
                desc = (item.get("description") or "").strip()
                sport_text = f"{name} {desc}".lower()
                if "semih saygıner" in sport_text or "semih sayginer" in sport_text:
                    sport = "semih_sayginer"
                elif any(k in sport_text for k in ["ufc", "mma", "pfl", "bellator"]):
                    sport = "mma"
                elif "boks" in sport_text or "boxing" in sport_text:
                    sport = "boks"
                elif "snooker" in sport_text:
                    sport = "snooker"
                elif any(k in sport_text for k in ["formula 1", "f1", "motogp", "wsbk", "superbike", "wrc", "ralli"]):
                    sport = "motor"
                elif any(k in sport_text for k in ["voleybol", "sultanlar", "efeler", "cev"]):
                    sport = "voleybol"
                elif any(k in sport_text for k in ["basketbol", "nba", "euroleague", "tbl", "bsl"]):
                    sport = "basketbol"
                elif any(k in sport_text for k in ["tenis", "atp", "wta"]):
                    sport = "tenis"
                elif "yağlı güreş" in sport_text or "kırkpınar" in sport_text:
                    sport = "yagli_gures"
                elif "güreş" in sport_text:
                    sport = "minder_guresi"
                elif "atletizm" in sport_text:
                    sport = "atletizm"
                elif "halter" in sport_text:
                    sport = "halter"
                else:
                    sport = "futbol"

                channel_guess = "TRT Spor / Yerel Yayıncı"
                m = re.search(
                    r"(beIN Sports\s*\d*|S Sport\s*Plus|S Sport\s*\d*|TRT Spor Yıldız|TRT Spor|TRT 1|Tivibu Spor\s*\d*|Eurosport\s*\d*|tabii Spor|TV8,5|Exxen|A Spor|HT Spor|DAZN)",
                    desc,
                    re.IGNORECASE,
                )
                if m:
                    channel_guess = m.group(1).strip()

                rec = {
                    "id": f"se-{abs(hash(date_iso + name))}",
                    "dateIso": date_iso,
                    "sport": sport,
                    "importance": "important",
                    "hasTurkishAthlete": bool(TURKISH_REGEX.search(f"{name} {desc}")),
                    "time": format_tr_time(start),
                    "league": "Spor Ekranı (TR)",
                    "title": name,
                    "source": "live",
                    "sourceLabel": "Spor Ekranı",
                    "broadcasts": {
                        "TR": [{
                            "name": channel_guess,
                            "type": "digital" if is_digital_channel(channel_guess) else "tv",
                            "note": "Türkiye Yayın Akışı",
                        }]
                    },
                }
                if sport == "motor":
                    if "motogp" in sport_text:
                        rec["motorSub"] = "motogp"
                    elif "formula 1" in sport_text or "f1" in sport_text:
                        rec["motorSub"] = "f1"
                    else:
                        rec["motorSub"] = "diger"
                events.append(rec)
    except Exception:
        return []
    return events


def load_manual_overrides(base_dir, valid_isos):
    path = base_dir / "data" / "manual_overrides.json"
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return [e for e in (raw.get("events") or []) if e.get("dateIso") in valid_isos]
    except Exception:
        return []


def main():
    base_dir = Path(__file__).resolve().parent.parent
    today = datetime.datetime.now(TR_OFFSET).date()
    days = [today + datetime.timedelta(days=i) for i in range(10)]
    valid_isos = {d.isoformat() for d in days}

    espn_events = collect_espn(days)
    f1_events = collect_jolpica_f1(days)
    se_events = collect_sporekrani_tr(days)
    manual_events = load_manual_overrides(base_dir, valid_isos)

    merged = []
    seen = set()
    for ev in (espn_events + f1_events + se_events + manual_events):
        key = (ev["dateIso"], ev["sport"], re.sub(r"\W+", "", ev["title"].lower()))
        if key not in seen:
            seen.add(key)
            merged.append(ev)

    merged.sort(key=lambda x: (x["dateIso"], x.get("time", "99:99")))

    sources_used = []
    if espn_events:
        sources_used.append(f"ESPN API ({len(espn_events)})")
    if f1_events:
        sources_used.append(f"Jolpica F1 ({len(f1_events)})")
    if se_events:
        sources_used.append(f"Spor Ekranı ({len(se_events)})")
    if manual_events:
        sources_used.append(f"Özel Kayıtlar ({len(manual_events)})")

    payload = {#!/usr/bin/env python3
"""
SporYayin — Cok Kaynakli Ucretsiz Otomatik Veri Toplayici
- ESPN Public Scoreboard API (Futbol onemli/onemsiz ligler, NBA/NCAA, UFC/MMA, ATP/WTA Tenis, F1/IndyCar/NASCAR)
- Jolpica F1 API (Formula 1 takvimi ve seanslari)
- Spor Ekrani (Turkiye TV & Dijital Platform canli yayin akisi)
- Istege bagli data/manual_overrides.json (Yagli Gures, Semih Sayginer vb.)
"""

import datetime
import json
import re
import urllib.request
from pathlib import Path

try:
    import requests
    from bs4 import BeautifulSoup
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

UA = "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
TR_OFFSET = datetime.timezone(datetime.timedelta(hours=3))

TURKISH_ATHLETE_PATTERNS = [
    r"\bturk(?:ey|iye|ish)?\b", r"\(tur\)", r"\btürkiye\b",
    r"ibo aslan", r"ibrahim aslan", r"g[oö]khan saki", r"alptekin [oö]zk[ıi]l[ıi][cç]",
    r"kaan ofli", r"volkan oezdemir", r"volkan [oö]zdemir", r"kerim engizek",
    r"busenaz s[uü]rmeneli", r"buse naz [cç]ak[ıi]ro[gğ]lu", r"avni y[ıi]ld[ıi]r[ıi]m",
    r"hatice akba[sş]", r"esra y[ıi]ld[ıi]z", r"samet g[uü]m[uü][sş]", r"agit kabayel",
    r"zeynep s[oö]nmez", r"altu[gğ] [cç]elikbilek", r"cem [ıi]lkel", r"ergi k[ıi]rk[ıi]n",
    r"[cç]a[gğ]la b[uü]y[uü]kak[cç]ay", r"yank[ıi] erel", r"berfu cengiz", r"ipek [oö]z",
    r"taha akg[uü]l", r"r[ıi]za kayaalp", r"buse tosun", r"yasemin adar", r"feyzullah akt[uü]rk",
    r"evin demirhan", r"nesrin ba[sş]", r"kerem kamal", r"enes ba[sş]ar",
    r"ersu [sş]a[sş]ma", r"tu[gğ]ba dan[ıi][sş]maz", r"yasemin can", r"necati er",
    r"emel dereli", r"alperen acet", r"berke ak[cç]am", r"mikdat sevler",
    r"muhammed furkan [oö]zbek", r"cansu bekta[sş]", r"yusuf fehmi gen[cç]",
    r"nuray g[uü]ng[oö]r", r"gamze altun", r"kaan kahriman",
    r"semih sayg[ıi]ner",
]
TURKISH_REGEX = re.compile("|".join(TURKISH_ATHLETE_PATTERNS), re.IGNORECASE)

LEAGUE_BROADCASTS = {
    "tur.1": {
        "TR": [{"name": "beIN Sports 1", "type": "tv", "note": "Uydu / Kablo"}, {"name": "TOD (beIN Connect)", "type": "digital", "note": "Dijital Platform"}],
        "FR": [{"name": "beIN Sports Max", "type": "tv", "note": "Fransa"}],
        "US": [{"name": "beIN Sports USA", "type": "tv", "note": "ABD"}, {"name": "Fanatiz", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "beIN Sports Canada", "type": "tv", "note": "Kanada"}, {"name": "fuboTV Canada", "type": "digital", "note": "Dijital Platform"}],
    },
    "tur.2": {
        "TR": [{"name": "TRT Spor", "type": "tv", "note": "Şifresiz TV"}, {"name": "beIN Sports 2", "type": "tv", "note": "Uydu / Kablo"}, {"name": "tabii", "type": "digital", "note": "Dijital Platform"}],
    },
    "eng.1": {
        "TR": [{"name": "beIN Sports 3", "type": "tv", "note": "Uydu / Kablo"}, {"name": "TOD", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "Sky Sports Premier League", "type": "tv", "note": "İngiltere"}, {"name": "NOW TV", "type": "digital", "note": "Dijital Platform"}],
        "DE": [{"name": "Sky Sport Premier League", "type": "tv", "note": "Almanya"}, {"name": "WOW", "type": "digital", "note": "Dijital Platform"}],
        "FR": [{"name": "Canal+ Foot", "type": "tv", "note": "Fransa"}, {"name": "myCANAL", "type": "digital", "note": "Dijital Platform"}],
        "ES": [{"name": "DAZN España", "type": "digital", "note": "İspanya"}],
        "US": [{"name": "USA Network / NBC", "type": "tv", "note": "ABD"}, {"name": "Peacock", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "fuboTV Canada", "type": "digital", "note": "Kanada"}],
    },
    "eng.2": {
        "TR": [{"name": "TV8,5 / Exxen", "type": "digital", "note": "Seçili Maçlar"}],
        "GB": [{"name": "Sky Sports Football", "type": "tv", "note": "İngiltere"}, {"name": "Sky Sports+", "type": "digital", "note": "Dijital Platform"}],
        "US": [{"name": "Paramount+", "type": "digital", "note": "ABD"}],
        "CA": [{"name": "DAZN Canada", "type": "digital", "note": "Kanada"}],
    },
    "esp.1": {
        "TR": [{"name": "S Sport", "type": "tv", "note": "Uydu / Kablo"}, {"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}],
        "ES": [{"name": "Movistar LaLiga TV", "type": "tv", "note": "İspanya"}, {"name": "DAZN España", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "Premier Sports 1", "type": "tv", "note": "İngiltere"}],
        "DE": [{"name": "DAZN Germany", "type": "digital", "note": "Almanya"}],
        "US": [{"name": "ESPN Deportes", "type": "tv", "note": "ABD"}, {"name": "ESPN+", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN+", "type": "digital", "note": "Kanada"}],
    },
    "ita.1": {
        "TR": [{"name": "S Sport 2", "type": "tv", "note": "Uydu / Kablo"}, {"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}],
        "IT": [{"name": "DAZN Italia", "type": "digital", "note": "İtalya"}, {"name": "Sky Sport Calcio", "type": "tv", "note": "İtalya"}],
        "GB": [{"name": "TNT Sports 1", "type": "tv", "note": "İngiltere"}, {"name": "Discovery+", "type": "digital", "note": "Dijital Platform"}],
        "US": [{"name": "Paramount+", "type": "digital", "note": "ABD"}],
        "CA": [{"name": "fuboTV Canada", "type": "digital", "note": "Kanada"}],
    },
    "ger.1": {
        "TR": [{"name": "beIN Sports 4", "type": "tv", "note": "Uydu / Kablo"}, {"name": "Tivibu Spor 1", "type": "tv", "note": "Uydu / IPTV"}, {"name": "TOD", "type": "digital", "note": "Dijital Platform"}],
        "DE": [{"name": "Sky Sport Bundesliga", "type": "tv", "note": "Almanya"}, {"name": "DAZN Germany", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "Sky Sports Football", "type": "tv", "note": "İngiltere"}],
        "US": [{"name": "ESPN+", "type": "digital", "note": "ABD"}],
        "CA": [{"name": "DAZN Canada", "type": "digital", "note": "Kanada"}],
    },
    "fra.1": {
        "TR": [{"name": "beIN Sports 4", "type": "tv", "note": "Uydu / Kablo"}, {"name": "TOD", "type": "digital", "note": "Dijital Platform"}],
        "FR": [{"name": "DAZN France", "type": "digital", "note": "Fransa"}, {"name": "beIN Sports 1 FR", "type": "tv", "note": "Fransa"}],
        "US": [{"name": "beIN Sports USA", "type": "tv", "note": "ABD"}, {"name": "Fanatiz", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "beIN Sports Canada", "type": "tv", "note": "Kanada"}],
    },
    "uefa": {
        "TR": [{"name": "TRT 1 / TRT Spor", "type": "tv", "note": "Şifresiz TV"}, {"name": "tabii Spor", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "TNT Sports 1", "type": "tv", "note": "İngiltere"}, {"name": "Discovery+", "type": "digital", "note": "Dijital Platform"}],
        "DE": [{"name": "DAZN Germany", "type": "digital", "note": "Almanya"}],
        "FR": [{"name": "Canal+", "type": "tv", "note": "Fransa"}],
        "ES": [{"name": "Movistar Liga de Campeones", "type": "tv", "note": "İspanya"}],
        "US": [{"name": "Paramount+", "type": "digital", "note": "ABD"}],
        "CA": [{"name": "DAZN Canada", "type": "digital", "note": "Kanada"}],
    },
    "minor_eu_soccer": {
        "TR": [{"name": "TV8,5", "type": "tv", "note": "Seçili Maçlar"}, {"name": "Exxen", "type": "digital", "note": "Dijital Platform"}],
        "NL": [{"name": "ESPN NL", "type": "tv", "note": "Hollanda"}],
        "US": [{"name": "ESPN+", "type": "digital", "note": "ABD"}],
    },
    "nba": {
        "TR": [{"name": "S Sport", "type": "tv", "note": "Uydu / Kablo"}, {"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}, {"name": "NBA League Pass", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "TNT Sports 2", "type": "tv", "note": "İngiltere"}],
        "DE": [{"name": "DAZN Germany", "type": "digital", "note": "Almanya"}],
        "FR": [{"name": "beIN Sports 1 FR", "type": "tv", "note": "Fransa"}],
        "US": [{"name": "ESPN / TNT", "type": "tv", "note": "ABD"}, {"name": "NBA League Pass", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN / Sportsnet", "type": "tv", "note": "Kanada"}, {"name": "Sportsnet+", "type": "digital", "note": "Dijital Platform"}],
    },
    "ncaa": {
        "US": [{"name": "ESPN / ESPN2", "type": "tv", "note": "ABD"}, {"name": "ESPN+", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN+", "type": "digital", "note": "Kanada"}],
    },
    "ufc": {
        "TR": [{"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "TNT Sports 1", "type": "tv", "note": "İngiltere"}, {"name": "Discovery+", "type": "digital", "note": "Dijital Platform"}],
        "DE": [{"name": "DAZN Germany", "type": "digital", "note": "Almanya"}],
        "FR": [{"name": "RMC Sport 2", "type": "tv", "note": "Fransa"}],
        "US": [{"name": "ESPN", "type": "tv", "note": "ABD"}, {"name": "ESPN+", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "Sportsnet 360", "type": "tv", "note": "Kanada"}, {"name": "Sportsnet+", "type": "digital", "note": "Dijital Platform"}],
    },
    "tennis": {
        "TR": [{"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}, {"name": "Eurosport 1", "type": "tv", "note": "Grand Slam"}],
        "GB": [{"name": "Sky Sports Tennis", "type": "tv", "note": "İngiltere"}],
        "DE": [{"name": "Sky Sport Tennis DE", "type": "tv", "note": "Almanya"}],
        "FR": [{"name": "Eurosport FR", "type": "tv", "note": "Fransa"}],
        "US": [{"name": "Tennis Channel", "type": "tv", "note": "ABD"}, {"name": "Tennis Channel Plus", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN+", "type": "digital", "note": "Kanada"}],
    },
    "f1": {
        "TR": [{"name": "beIN Sports 4", "type": "tv", "note": "Uydu / Kablo"}, {"name": "TOD", "type": "digital", "note": "Dijital Platform"}, {"name": "F1 TV Pro", "type": "digital", "note": "Resmi Platform"}],
        "GB": [{"name": "Sky Sports F1", "type": "tv", "note": "İngiltere"}, {"name": "NOW TV", "type": "digital", "note": "Dijital Platform"}],
        "DE": [{"name": "Sky Sport F1", "type": "tv", "note": "Almanya"}],
        "NL": [{"name": "Viaplay NL", "type": "digital", "note": "Hollanda"}],
        "US": [{"name": "ESPN / ESPN2", "type": "tv", "note": "ABD"}, {"name": "F1 TV Pro", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN", "type": "tv", "note": "Kanada"}, {"name": "TSN+", "type": "digital", "note": "Dijital Platform"}],
    },
    "motor_other": {
        "TR": [{"name": "S Sport Plus", "type": "digital", "note": "Dijital Platform"}],
        "GB": [{"name": "Sky Sports F1 / TNT", "type": "tv", "note": "İngiltere"}],
        "US": [{"name": "NBC / FOX", "type": "tv", "note": "ABD"}, {"name": "Peacock", "type": "digital", "note": "Dijital Platform"}],
        "CA": [{"name": "TSN+", "type": "digital", "note": "Kanada"}],
    },
}

ESPN_FEEDS = [
    ("soccer/tur.1", "futbol", "Trendyol Süper Lig", "important", "tur.1", None),
    ("soccer/eng.1", "futbol", "Premier League", "important", "eng.1", None),
    ("soccer/esp.1", "futbol", "La Liga", "important", "esp.1", None),
    ("soccer/ita.1", "futbol", "Serie A", "important", "ita.1", None),
    ("soccer/ger.1", "futbol", "Bundesliga", "important", "ger.1", None),
    ("soccer/fra.1", "futbol", "Ligue 1", "important", "fra.1", None),
    ("soccer/uefa.champions", "futbol", "UEFA Şampiyonlar Ligi", "important", "uefa", None),
    ("soccer/uefa.europa", "futbol", "UEFA Avrupa Ligi", "important", "uefa", None),
    ("soccer/uefa.europa.conf", "futbol", "UEFA Konferans Ligi", "important", "uefa", None),
    ("soccer/tur.2", "futbol", "Trendyol 1. Lig", "unimportant", "tur.2", None),
    ("soccer/eng.2", "futbol", "EFL Championship", "unimportant", "eng.2", None),
    ("soccer/ned.1", "futbol", "Eredivisie", "unimportant", "minor_eu_soccer", None),
    ("soccer/por.1", "futbol", "Primeira Liga", "unimportant", "minor_eu_soccer", None),
    ("soccer/bel.1", "futbol", "Belçika Pro League", "unimportant", "minor_eu_soccer", None),
    ("soccer/sco.1", "futbol", "İskoçya Premiership", "unimportant", "minor_eu_soccer", None),
    ("basketball/nba", "basketbol", "NBA", "important", "nba", None),
    ("basketball/mens-college-basketball", "basketbol", "NCAA Basketbol", "unimportant", "ncaa", None),
    ("mma/ufc", "mma", "UFC", "important", "ufc", None),
    ("tennis/atp", "tenis", "ATP Tour", "important", "tennis", None),
    ("tennis/wta", "tenis", "WTA Tour", "important", "tennis", None),
    ("racing/f1", "motor", "Formula 1", "important", "f1", "f1"),
    ("racing/irl", "motor", "IndyCar Series", "important", "motor_other", "diger"),
    ("racing/nascar-premier", "motor", "NASCAR Cup Series", "important", "motor_other", "diger"),
]


def fetch_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def format_tr_time(iso_str):
    try:
        dt = datetime.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.astimezone(TR_OFFSET).strftime("%H:%M")
    except Exception:
        return "TBA"


def is_digital_channel(name):
    return bool(re.search(
        r"plus|\+|tod|exxen|tabii|dazn|peacock|paramount|prime|apple tv|youtube|blutv|max|discovery|now tv|fubo|fanatiz|f1 tv|league pass|fight pass|uww|wta tv|stream|web|app|gem|iplayer",
        name,
        re.IGNORECASE,
    ))


def clone_broadcasts(bkey):
    base = LEAGUE_BROADCASTS.get(bkey, {})
    return {cc: [dict(item) for item in chs] for cc, chs in base.items()}


def merge_espn_us_broadcasts(broadcasts, espn_event):
    comps = espn_event.get("competitions") or []
    if not comps:
        return broadcasts
    b_list = comps[0].get("broadcasts") or []
    us_live = []
    seen = set()
    for b in b_list:
        for name in (b.get("names") or []):
            if name and name not in seen:
                seen.add(name)
                us_live.append({
                    "name": name,
                    "type": "digital" if is_digital_channel(name) else "tv",
                    "note": "ESPN Canlı Yayın Bilgisi",
                })
    if us_live:
        broadcasts["US"] = us_live
    return broadcasts


def collect_espn(days):
    from concurrent.futures import ThreadPoolExecutor, as_completed
    events = []
    valid_isos = {d.isoformat() for d in days}

    def fetch_one(day_obj, feed):
        path, sport, league_name, importance, bkey, motor_sub = feed
        d_str = day_obj.strftime("%Y%m%d")
        url = f"https://site.api.espn.com/apis/site/v2/sports/{path}/scoreboard?dates={d_str}&limit=100"
        out = []
        try:
            data = fetch_json(url, timeout=8)
        except Exception:
            return out
        for ev in (data.get("events") or []):
            raw_date = ev.get("date") or ""
            try:
                dt_tr = datetime.datetime.fromisoformat(raw_date.replace("Z", "+00:00")).astimezone(TR_OFFSET)
                date_iso = dt_tr.date().isoformat()
                time_tr = dt_tr.strftime("%H:%M")
            except Exception:
                continue
            if date_iso not in valid_isos:
                continue
            title = ev.get("name") or ev.get("shortName") or "Müsabaka"
            bcasts = merge_espn_us_broadcasts(clone_broadcasts(bkey), ev)
            rec = {
                "id": f"espn-{path.replace('/', '_')}-{ev.get('id')}",
                "dateIso": date_iso,
                "sport": sport,
                "importance": importance,
                "hasTurkishAthlete": bool(TURKISH_REGEX.search(title)),
                "time": time_tr,
                "league": league_name,
                "title": title,
                "source": "live",
                "sourceLabel": "ESPN API",
                "broadcasts": bcasts,
            }
            if motor_sub:
                rec["motorSub"] = motor_sub
            out.append(rec)
        return out

    query_days = [days[0] - datetime.timedelta(days=1)] + list(days)
    tasks = [(d, feed) for d in query_days for feed in ESPN_FEEDS]
    with ThreadPoolExecutor(max_workers=16) as pool:
        futs = [pool.submit(fetch_one, d, f) for d, f in tasks]
        for fut in as_completed(futs):
            try:
                events.extend(fut.result())
            except Exception:
                pass
    return events


def collect_jolpica_f1(days):
    events = []
    valid_isos = {d.isoformat() for d in days}
    try:
        data = fetch_json("https://api.jolpi.ca/ergast/f1/current.json", timeout=10)
        races = data.get("MRData", {}).get("RaceTable", {}).get("Races", [])
    except Exception:
        return events

    for race in races:
        r_name = race.get("raceName", "Formula 1 Grand Prix")
        sessions = [
            ("Yarış", race.get("date"), race.get("time")),
            ("Sıralama Turları", (race.get("Qualifying") or {}).get("date"), (race.get("Qualifying") or {}).get("time")),
            ("Sprint", (race.get("Sprint") or {}).get("date"), (race.get("Sprint") or {}).get("time")),
        ]
        for label, d_str, t_str in sessions:
            if not d_str or d_str not in valid_isos:
                continue
            iso_dt = f"{d_str}T{t_str or '14:00:00Z'}"
            events.append({
                "id": f"jolpica-f1-{race.get('round')}-{label.lower().replace(' ', '_')}",
                "dateIso": d_str,
                "sport": "motor",
                "motorSub": "f1",
                "importance": "important",
                "hasTurkishAthlete": False,
                "time": format_tr_time(iso_dt),
                "league": "Formula 1",
                "title": f"{r_name} — {label}",
                "source": "live",
                "sourceLabel": "Jolpica F1 API",
                "broadcasts": clone_broadcasts("f1"),
            })
    return events


def collect_sporekrani_tr(days):
    if not HAS_REQUESTS:
        return []
    events = []
    valid_isos = {d.isoformat() for d in days}
    try:
        r = requests.get("https://www.sporekrani.com/", headers={"User-Agent": UA}, timeout=12)
        if r.status_code != 200:
            return []
        soup = BeautifulSoup(r.text, "html.parser")
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                ld = json.loads(script.string or "{}")
            except Exception:
                continue
            items = ld if isinstance(ld, list) else [ld]
            for item in items:
                if item.get("@type") != "SportsEvent":
                    continue
                name = (item.get("name") or "").strip()
                start = item.get("startDate") or ""
                if not name or not start or start[:10] not in valid_isos:
                    continue
                date_iso = start[:10]
                desc = (item.get("description") or "").strip()
                sport_text = f"{name} {desc}".lower()
                if "semih saygıner" in sport_text or "semih sayginer" in sport_text:
                    sport = "semih_sayginer"
                elif any(k in sport_text for k in ["ufc", "mma", "pfl", "bellator"]):
                    sport = "mma"
                elif "boks" in sport_text or "boxing" in sport_text:
                    sport = "boks"
                elif "snooker" in sport_text:
                    sport = "snooker"
                elif any(k in sport_text for k in ["formula 1", "f1", "motogp", "wsbk", "superbike", "wrc", "ralli"]):
                    sport = "motor"
                elif any(k in sport_text for k in ["voleybol", "sultanlar", "efeler", "cev"]):
                    sport = "voleybol"
                elif any(k in sport_text for k in ["basketbol", "nba", "euroleague", "tbl", "bsl"]):
                    sport = "basketbol"
                elif any(k in sport_text for k in ["tenis", "atp", "wta"]):
                    sport = "tenis"
                elif "yağlı güreş" in sport_text or "kırkpınar" in sport_text:
                    sport = "yagli_gures"
                elif "güreş" in sport_text:
                    sport = "minder_guresi"
                elif "atletizm" in sport_text:
                    sport = "atletizm"
                elif "halter" in sport_text:
                    sport = "halter"
                else:
                    sport = "futbol"

                channel_guess = "TRT Spor / Yerel Yayıncı"
                m = re.search(
                    r"(beIN Sports\s*\d*|S Sport\s*Plus|S Sport\s*\d*|TRT Spor Yıldız|TRT Spor|TRT 1|Tivibu Spor\s*\d*|Eurosport\s*\d*|tabii Spor|TV8,5|Exxen|A Spor|HT Spor|DAZN)",
                    desc,
                    re.IGNORECASE,
                )
                if m:
                    channel_guess = m.group(1).strip()

                rec = {
                    "id": f"se-{abs(hash(date_iso + name))}",
                    "dateIso": date_iso,
                    "sport": sport,
                    "importance": "important",
                    "hasTurkishAthlete": bool(TURKISH_REGEX.search(f"{name} {desc}")),
                    "time": format_tr_time(start),
                    "league": "Spor Ekranı (TR)",
                    "title": name,
                    "source": "live",
                    "sourceLabel": "Spor Ekranı",
                    "broadcasts": {
                        "TR": [{
                            "name": channel_guess,
                            "type": "digital" if is_digital_channel(channel_guess) else "tv",
                            "note": "Türkiye Yayın Akışı",
                        }]
                    },
                }
                if sport == "motor":
                    if "motogp" in sport_text:
                        rec["motorSub"] = "motogp"
                    elif "formula 1" in sport_text or "f1" in sport_text:
                        rec["motorSub"] = "f1"
                    else:
                        rec["motorSub"] = "diger"
                events.append(rec)
    except Exception:
        return []
    return events


def load_manual_overrides(base_dir, valid_isos):
    path = base_dir / "data" / "manual_overrides.json"
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return [e for e in (raw.get("events") or []) if e.get("dateIso") in valid_isos]
    except Exception:
        return []


def main():
    base_dir = Path(__file__).resolve().parent.parent
    today = datetime.datetime.now(TR_OFFSET).date()
    days = [today + datetime.timedelta(days=i) for i in range(10)]
    valid_isos = {d.isoformat() for d in days}

    espn_events = collect_espn(days)
    f1_events = collect_jolpica_f1(days)
    se_events = collect_sporekrani_tr(days)
    manual_events = load_manual_overrides(base_dir, valid_isos)

    merged = []
    seen = set()
    for ev in (espn_events + f1_events + se_events + manual_events):
        key = (ev["dateIso"], ev["sport"], re.sub(r"\W+", "", ev["title"].lower()))
        if key not in seen:
            seen.add(key)
            merged.append(ev)

    merged.sort(key=lambda x: (x["dateIso"], x.get("time", "99:99")))

    sources_used = []
    if espn_events:
        sources_used.append(f"ESPN API ({len(espn_events)})")
    if f1_events:
        sources_used.append(f"Jolpica F1 ({len(f1_events)})")
    if se_events:
        sources_used.append(f"Spor Ekranı ({len(se_events)})")
    if manual_events:
        "updatedAt": datetime.datetime.now(TR_OFFSET).isoformat(timespec="seconds"),
        "windowStart": days[0].isoformat(),
        "windowEnd": days[-1].isoformat(),
        "sourcesUsed": sources_used,
        "count": len(merged),
        "events": merged,
    }

    out_path = base_dir / "data.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: {out_path} -> {len(merged)} events ({', '.join(sources_used) or 'none'})")


if __name__ == "__main__":
    main()
