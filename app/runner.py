import sys
from app.collectors.investing import collect_investing_html
from app.collectors.fxstreet import collect_fxstreet_html
from app.collectors.actionforex import collect_actionforex_html
from app.collectors.fxssi import collect_fxssi_html
from app.collectors.litefinance import collect_litefinance_html
from app.collectors.walletinvestor import collect_walletinvestor_html
from app.collectors.roboforex import collect_roboforex_html
from app.parsers.investing_parser import parse_investing
from app.parsers.fxstreet_parser import parse_fxstreet
from app.parsers.actionforex_parser import parse_actionforex
from app.parsers.fxssi_parser import parse_fxssi
from app.parsers.litefinance_parser import parse_litefinance
from app.parsers.dailyfx_parser import parse_dailyfx
from app.parsers.forexcrunch_parser import parse_forexcrunch
from app.parsers.walletinvestor_parser import parse_walletinvestor
from app.parsers.roboforex_parser import parse_roboforex
from app.parsers.dailyforex_parser import parse_dailyforex
from app.scoring.ranking import rank_pairs
from app.storage import save_json


def run(verbose: bool = True):
    # Schritt 1: Investing.com
    if verbose:
        print("  [1/12] Collecte Investing.com Daten ... ", end="", flush=True)
    investing_html = collect_investing_html()
    if verbose:
        print("OK")

    # Schritt 2: FXStreet
    if verbose:
        print("  [2/12] Collecte FXStreet Daten ... ", end="", flush=True)
    try:
        fxstreet_html = collect_fxstreet_html()
        if verbose:
            print("OK")
    except Exception:
        fxstreet_html = ""
        if verbose:
            print("übersprungen")

    # Schritt 3: ActionForex
    if verbose:
        print("  [3/12] Collecte ActionForex Pivot Points ... ", end="", flush=True)
    try:
        af_html = collect_actionforex_html()
        if verbose:
            print("OK")
    except Exception:
        af_html = ""
        if verbose:
            print("übersprungen")

    # Schritt 4: FXSSI Sentiment
    if verbose:
        print("  [4/12] Collecte FXSSI Sentiment ... ", end="", flush=True)
    try:
        fxssi_html = collect_fxssi_html()
        if verbose:
            print("OK")
    except Exception:
        fxssi_html = ""
        if verbose:
            print("übersprungen")

    # Schritt 5: LiteFinance Live Rates
    if verbose:
        print("  [5/12] Collecte LiteFinance Live Rates ... ", end="", flush=True)
    try:
        lf_html = collect_litefinance_html()
        if verbose:
            print("OK")
    except Exception:
        lf_html = ""
        if verbose:
            print("übersprungen")

    # Schritt 6: DailyFX MACD + Trend (yfinance)
    if verbose:
        print("  [6/12] Berechne DailyFX Momentum (yfinance) ... ", end="", flush=True)
    try:
        dfx_signals = parse_dailyfx()
        if verbose:
            print(f"{len(dfx_signals)} Pairs")
    except Exception as e:
        dfx_signals = []
        if verbose:
            print(f"fehlgeschlagen: {e}")

    # Schritt 7: ForexCrunch Volatilität (yfinance)
    if verbose:
        print("  [7/12] Berechne ForexCrunch Volatilität (yfinance) ... ", end="", flush=True)
    try:
        fc_signals = parse_forexcrunch()
        if verbose:
            print(f"{len(fc_signals)} Pairs")
    except Exception as e:
        fc_signals = []
        if verbose:
            print(f"fehlgeschlagen: {e}")

    # Schritt 8: WalletInvestor AI Forecast
    if verbose:
        print("  [8/12] Collecte WalletInvestor AI Forecast ... ", end="", flush=True)
    try:
        wi_html = collect_walletinvestor_html()
        wi_signals = parse_walletinvestor(wi_html)
        if verbose:
            print(f"{len(wi_signals)} Pairs")
    except Exception as e:
        wi_signals = []
        if verbose:
            print(f"fehlgeschlagen: {e}")

    # Schritt 9: RoboForex Trade Ideas
    if verbose:
        print("  [9/12] Collecte RoboForex Trade Ideas ... ", end="", flush=True)
    try:
        rf_html = collect_roboforex_html()
        rf_signals = parse_roboforex(rf_html)
        if verbose:
            print(f"{len(rf_signals)} Pairs")
    except Exception as e:
        rf_signals = []
        if verbose:
            print(f"fehlgeschlagen: {e}")

    # Schritt 10: DailyForex RSI + Stochastic (yfinance)
    if verbose:
        print("  [10/12] Berechne DailyForex Indikatoren (yfinance) ... ", end="", flush=True)
    try:
        df_signals = parse_dailyforex()
        if verbose:
            print(f"{len(df_signals)} Pairs")
    except Exception as e:
        df_signals = []
        if verbose:
            print(f"fehlgeschlagen: {e}")

    # Schritt 11: Parsen
    if verbose:
        print("  [11/12] Parse Signale ... ", end="", flush=True)
    investing_signals = parse_investing(investing_html)
    fxstreet_signals = parse_fxstreet(fxstreet_html)
    af_signals = parse_actionforex(af_html)
    fxssi_signals = parse_fxssi(fxssi_html)
    lf_signals = parse_litefinance(lf_html)
    all_signals = (investing_signals + fxstreet_signals + af_signals + fxssi_signals
                   + lf_signals + dfx_signals + fc_signals + wi_signals + rf_signals + df_signals)
    if verbose:
        parts = [f"{len(investing_signals)} Investing", f"{len(fxstreet_signals)} FXStreet",
                 f"{len(af_signals)} ActionForex", f"{len(fxssi_signals)} FXSSI",
                 f"{len(lf_signals)} LiteFinance", f"{len(dfx_signals)} DailyFX",
                 f"{len(fc_signals)} ForexCrunch", f"{len(wi_signals)} WalletInvestor",
                 f"{len(rf_signals)} RoboForex", f"{len(df_signals)} DailyForex"]
        print(f"{len(all_signals)} Signale ({', '.join(parts)})")

    # Schritt 12: Ranking
    if verbose:
        print("  [12/12] Ranking berechnen ... ", end="", flush=True)
    ranked = rank_pairs(all_signals)
    if verbose:
        print(f"{len(ranked)} gerankte Pairs")

    save_json("data/normalized/signals.json", [s.to_dict() for s in all_signals])
    save_json("data/ranked/ranked_pairs.json", [r.to_dict() for r in ranked])

    return ranked


def print_ranking(ranked: list) -> None:
    """Gibt das Ranking tabellarisch aus."""
    print()
    print(f"{'Rang':<5} {'Pair':<10} {'Richtung':<8} {'Spot':<10} {'Target':<10} {'Stop':<10} {'CRV':<6} {'Score':<7} {'Quellen'}")
    print("-" * 75)
    for i, r in enumerate(ranked, 1):
        direc = "LONG ▲" if r.direction == "long" else "SHORT ▼"
        sources = ",".join(r.sources_used)
        print(f"{i:<5} {r.pair:<10} {direc:<8} {r.spot:<10.4f} {r.target:<10.4f} {r.stop:<10.4f} {r.crv:<6.2f} {r.final_score:<7.3f} {sources}")


if __name__ == "__main__":
    results = run(verbose=True)
    print_ranking(results)
