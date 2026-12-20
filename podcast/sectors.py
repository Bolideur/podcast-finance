"""Marchés porteurs : secteurs, thèmes et zones classés par performance relative."""
import pandas as pd

# ticker -> (famille, nom parlé, région de l'indice de référence)
UNIVERSE = {
    # Secteurs US
    "XLK": ("secteur", "tech US", "US"), "XLV": ("secteur", "santé US", "US"), "XLI": ("secteur", "industrie US", "US"),
    "XLE": ("secteur", "énergie US", "US"), "XLF": ("secteur", "finance US", "US"), "XLY": ("secteur", "consommation cyclique US", "US"),
    "XLP": ("secteur", "consommation de base US", "US"), "XLB": ("secteur", "matériaux US", "US"), "XLRE": ("secteur", "immobilier US", "US"),
    "XLU": ("secteur", "services publics US", "US"), "XLC": ("secteur", "communication US", "US"),
    # Secteurs Europe (iShares Stoxx Europe 600, Xetra) — tickers à confirmer au premier lancement réel
    "EXV1.DE": ("secteur", "banques européennes", "EU"), "EXV3.DE": ("secteur", "tech européenne", "EU"),
    "EXV4.DE": ("secteur", "santé européenne", "EU"), "EXV5.DE": ("secteur", "automobile européenne", "EU"),
    "EXV6.DE": ("secteur", "ressources de base européennes", "EU"), "EXH1.DE": ("secteur", "pétrole et gaz européens", "EU"),
    "EXH4.DE": ("secteur", "industrie européenne", "EU"), "EXH9.DE": ("secteur", "services publics européens", "EU"),
    # Thèmes
    "SMH": ("thème", "semi-conducteurs", "US"), "AIQ": ("thème", "intelligence artificielle", "US"), "SKYY": ("thème", "cloud et data centers", "US"),
    "CIBR": ("thème", "cybersécurité", "US"), "BOTZ": ("thème", "robotique", "US"), "UFO": ("thème", "spatial", "US"),
    "ITA": ("thème", "défense US", "US"), "URA": ("thème", "nucléaire et uranium", "US"), "ICLN": ("thème", "énergies propres", "US"),
    "TAN": ("thème", "solaire", "US"), "LIT": ("thème", "batteries et lithium", "US"), "REMX": ("thème", "terres rares", "US"),
    "GDX": ("thème", "mines d'or", "US"), "COPX": ("thème", "mines de cuivre", "US"), "PAVE": ("thème", "infrastructures US", "US"),
    "PHO": ("thème", "eau", "US"), "XBI": ("thème", "biotech", "US"), "IHI": ("thème", "medtech", "US"), "MOO": ("thème", "agro-industrie", "US"),
    "BOAT": ("thème", "transport maritime", "US"), "JETS": ("thème", "compagnies aériennes", "US"), "XHB": ("thème", "construction résidentielle US", "US"),
    "KRE": ("thème", "banques régionales US", "US"), "FINX": ("thème", "fintech", "US"), "WGMI": ("thème", "mineurs de bitcoin", "US"),
    "DFEN.DE": ("thème", "défense européenne", "EU"), "GLUX.PA": ("thème", "luxe", "EU"),
    # Zones
    "KWEB": ("zone", "tech chinoise", "US"), "INDA": ("zone", "Inde", "US"), "EWJ": ("zone", "Japon", "US"),
    "EEM": ("zone", "pays émergents", "US"), "IWM": ("zone", "petites capitalisations US", "US"),
}
BENCHMARKS = {"US": "^GSPC", "EU": "^STOXX50E"}
HORIZONS = {"1s": 5, "1m": 21, "3m": 63}


def _perf(close: pd.Series, n: int) -> float | None:
    close = close.dropna()
    return float(close.iloc[-1] / close.iloc[-1 - n] - 1) if len(close) > n else None


def rank_sectors(data: dict[str, pd.DataFrame], benchmarks: dict[str, pd.Series]) -> list[dict]:
    """Score = moyenne des surperformances (points de %) sur 1 semaine, 1 mois, 3 mois face à l'indice de la région."""
    rows = []
    for ticker, df in data.items():
        if df is None or ticker not in UNIVERSE:
            continue
        family, name, region = UNIVERSE[ticker]
        bench = benchmarks.get(region)
        if bench is None:
            continue
        rel = {}
        for label, n in HORIZONS.items():
            p, b = _perf(df["close"], n), _perf(bench, n)
            rel[label] = round((p - b) * 100, 2) if p is not None and b is not None else None
        vals = [v for v in rel.values() if v is not None]
        if not vals:
            continue
        row = {"ticker": ticker, "nom": name, "famille": family, "relatif_pct": rel, "score": round(sum(vals) / len(vals), 2)}
        if "volume" in df and len(df) > 63 and df["volume"].tail(63).mean() > 0:
            row["volume_relatif"] = round(float(df["volume"].tail(5).mean() / df["volume"].tail(63).mean()), 2)
        rows.append(row)
    return sorted(rows, key=lambda r: r["score"], reverse=True)


def rotation(today: list[dict], yesterday: list[dict] | None, top: int = 5) -> list[str]:
    if not yesterday:
        return []
    now = [r["nom"] for r in today[:top]]
    before = [r["nom"] for r in yesterday[:top]]
    return [f"{n} entre dans le top {top}" for n in now if n not in before] + [f"{n} sort du top {top}" for n in before if n not in now]
