# forex_crv_scanner – MVP

Scanner für Forex-Währungspaare mit CRV (Chance/Risiko-Verhältnis).
Aggregiert technische Signale aus **zehn Quellen**.

## Datenquellen

| Quelle | Typ | Signale |
|---|---|---|
| **Investing.com** | Technische Indikatoren (5m/15m/1h/1d) | 48 |
| **FXStreet** | Forecast-Sentiment (weekly/monthly/quarterly) | 30 |
| **ActionForex** | Pivot Points (hourly/4h/daily/weekly/monthly) | 60 |
| **FXSSI** | Retail Sentiment (Long/Short Ratio, Contrarian) | 12 |
| **RoboForex** | Trade Ideas (Entry, Target, Stop) | 2–3 |
| **WalletInvestor** | AI Forecast (7d/3m/1y/5y Prognosen) | 12 |
| **ForexCrunch** | Bollinger Bands + ATR Volatilität (yfinance) | 12 |
| **DailyFX (IG)** | MACD + EMA Trend (yfinance) | 12 |
| **LiteFinance** | Live Forex Rates (Price, Open, High, Low, Change%) | 12 |
| **DailyForex** | RSI + Stochastic + Pivot Points via yfinance | 12 |

## Quickstart

```cmd
cd C:\Users\Admin\forex_crv_scanner
python main.py
```

## Befehle

| Befehl | Beschreibung |
|---|---|
| `python main.py` | Einmaliger Scan |
| `python main.py --top 5` | Nur Top 5 anzeigen |
| `python main.py --watch` | Watch-Mode (alle 10 Min.) |
| `python main.py --watch --interval 300` | Watch-Mode alle 5 Min. |

## Datenablage

- `data/normalized/signals.json` – Alle Rohsignale
- `data/ranked/ranked_pairs.json` – Gerankte Pairs

## Scoring

- **CRV** = Reward / Risk (Chance/Risiko)
- **Final Score** = 0.4 × Agreement + 0.35 × CRV + 0.25 × Freshness
- Stop: 0.5% vom Spot
- Target: 1.0% vom Spot
- Spot-Priorität: Investing → LiteFinance → DailyFX → FXStreet → ForexCrunch → WalletInvestor → RoboForex → DailyForex → ActionForex
