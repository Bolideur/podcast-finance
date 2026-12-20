"""Panier de matières premières et indicateurs du commerce mondial, par thème."""
from datetime import date

from podcast import markets

BASKET = {
    "énergie": [("BZ=F", "Brent"), ("CL=F", "WTI"), ("TTF=F", "gaz européen TTF"), ("NG=F", "gaz américain"), ("HO=F", "fioul / diesel")],
    "refuges": [("GC=F", "or"), ("SI=F", "argent")],
    "industrie": [("HG=F", "cuivre"), ("ALI=F", "aluminium"), ("TIO=F", "minerai de fer")],
    "alimentaire": [("ZW=F", "blé"), ("ZC=F", "maïs"), ("ZS=F", "soja"), ("ZR=F", "riz"), ("SB=F", "sucre"), ("KC=F", "café"), ("CC=F", "cacao")],
    "fret_devises": [("BDRY", "fret maritime vrac (Baltic Dry)"), ("DX-Y.NYB", "dollar index"), ("EURUSD=X", "euro / dollar"), ("CNY=X", "dollar / yuan"), ("^TNX", "taux US 10 ans")],
}
RANGED = {"GC=F", "BZ=F", "HG=F", "ZW=F"}
# Kg par boisseau CBOT ; cours CBOT en cents US par boisseau.
BUSHEL_KG = {"ZW=F": 27.2155, "ZC=F": 25.4012, "ZS=F": 27.2155}
EUR_NATIVE = {"TTF=F"}  # déjà coté en euros (€/MWh)
NO_EUR = {"BDRY", "DX-Y.NYB", "EURUSD=X", "CNY=X", "^TNX"}


def cents_per_bushel_to_eur_per_tonne(cents: float, kg_per_bushel: float, eurusd: float) -> float:
    return round(cents / 100 / kg_per_bushel * 1000 / eurusd, 2)


def get_commodities(today: date) -> dict:
    fx = markets.history("EURUSD=X", period="1mo")
    eurusd = float(fx["close"].iloc[-1]) if fx is not None else None
    out = {}
    for theme, items in BASKET.items():
        out[theme] = {}
        for ticker, name in items:
            df = markets.history(ticker)
            if df is None:
                out[theme][name] = None
                continue
            s = markets.summarize(df, today, ticker in RANGED)
            if eurusd and ticker in BUSHEL_KG:
                s["eur_par_tonne"] = cents_per_bushel_to_eur_per_tonne(s["dernier"], BUSHEL_KG[ticker], eurusd)
            elif ticker in EUR_NATIVE:
                s["dernier_eur"] = s["dernier"]
            elif eurusd and ticker not in NO_EUR:
                s["dernier_eur"] = round(s["dernier"] / eurusd, 4)
            out[theme][name] = s
    return out
