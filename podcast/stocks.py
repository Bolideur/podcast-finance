"""Valeurs phares : les 40 du CAC 40 et les 30 plus grosses capitalisations du S&P 500."""
import logging
from datetime import date, timedelta

import yfinance as yf

from podcast import markets

log = logging.getLogger(__name__)

# shortcut: listes figées (composition fin 2026), à revoir lors des changements d'indice ; un ticker invalide est ignoré et listé.
WATCHLISTS = {
    "CAC 40": {
        "AC.PA": "Accor", "AI.PA": "Air Liquide", "AIR.PA": "Airbus", "MT.AS": "ArcelorMittal", "CS.PA": "AXA",
        "BNP.PA": "BNP Paribas", "EN.PA": "Bouygues", "BVI.PA": "Bureau Veritas", "CAP.PA": "Capgemini", "CA.PA": "Carrefour",
        "ACA.PA": "Crédit Agricole", "BN.PA": "Danone", "DSY.PA": "Dassault Systèmes", "EDEN.PA": "Edenred", "ENGI.PA": "Engie",
        "EL.PA": "EssilorLuxottica", "ERF.PA": "Eurofins", "RMS.PA": "Hermès", "KER.PA": "Kering", "OR.PA": "L'Oréal",
        "LR.PA": "Legrand", "MC.PA": "LVMH", "ML.PA": "Michelin", "ORA.PA": "Orange", "RI.PA": "Pernod Ricard",
        "PUB.PA": "Publicis", "RNO.PA": "Renault", "SAF.PA": "Safran", "SGO.PA": "Saint-Gobain", "SAN.PA": "Sanofi",
        "SU.PA": "Schneider Electric", "GLE.PA": "Société Générale", "STLAP.PA": "Stellantis", "STMPA.PA": "STMicroelectronics",
        "TEP.PA": "Teleperformance", "HO.PA": "Thales", "TTE.PA": "TotalEnergies", "URW.PA": "Unibail-Rodamco-Westfield",
        "VIE.PA": "Veolia", "DG.PA": "Vinci",
    },
    "S&P 500": {
        "AAPL": "Apple", "MSFT": "Microsoft", "NVDA": "Nvidia", "AMZN": "Amazon", "GOOGL": "Alphabet", "META": "Meta",
        "AVGO": "Broadcom", "TSLA": "Tesla", "BRK-B": "Berkshire Hathaway", "JPM": "JPMorgan", "LLY": "Eli Lilly", "V": "Visa",
        "XOM": "ExxonMobil", "UNH": "UnitedHealth", "MA": "Mastercard", "COST": "Costco", "WMT": "Walmart", "NFLX": "Netflix",
        "ORCL": "Oracle", "JNJ": "Johnson & Johnson", "PG": "Procter & Gamble", "HD": "Home Depot", "BAC": "Bank of America",
        "ABBV": "AbbVie", "PLTR": "Palantir", "AMD": "AMD", "CRM": "Salesforce", "KO": "Coca-Cola", "CVX": "Chevron", "GE": "GE Aerospace",
    },
}


def next_earnings(ticker: str) -> date | None:
    try:
        d = yf.Ticker(ticker).calendar.get("Earnings Date")
        return d[0] if d else None
    except Exception:
        return None


def get_stocks(today: date, top: int = 5, horizon_days: int = 7) -> dict:
    out = {}
    for index, names in WATCHLISTS.items():
        rows, invalid, earnings = [], [], []
        for ticker, name in names.items():
            df = markets.history(ticker, period="3mo")
            if df is None or len(df) < 2:
                invalid.append(ticker)
                continue
            s = markets.summarize(df, today)
            rows.append({"nom": name, "ticker": ticker, "dernier": s["dernier"], "date_derniere_seance": s["date_derniere_seance"],
                         "var_jour_pct": s["var_jour_pct"], "var_semaine_pct": s["var_semaine_pct"], "var_mois_pct": s["var_mois_pct"]})
            d = next_earnings(ticker)
            if d and today <= d <= today + timedelta(days=horizon_days):
                earnings.append({"nom": name, "date": d.isoformat()})
        by_day = sorted((r for r in rows if r["var_jour_pct"] is not None), key=lambda r: r["var_jour_pct"], reverse=True)
        out[index] = {
            "top_hausses": by_day[:top],
            "top_baisses": by_day[::-1][:top],
            "poids_lourds": rows[:10] if index == "S&P 500" else [r for r in rows if r["nom"] in ("LVMH", "Hermès", "TotalEnergies", "Schneider Electric", "Airbus", "Sanofi", "L'Oréal", "Safran", "BNP Paribas", "Air Liquide")],
            "resultats_a_venir": sorted(earnings, key=lambda e: e["date"]),
            "toutes": rows,
            "tickers_invalides": invalid,
        }
    return out
