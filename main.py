#!/usr/bin/env python3
"""
forex_crv_scanner – MVP
=======================
Scanned Währungspaare auf CRV (Chance/Risiko-Verhältnis)
durch Aggregation von Signalen aus Investing.com und FXStreet.

Usage:
    python main.py              # Einmaliger Scan
    python main.py --watch      # Wiederholt alle 10 Minuten
    python main.py --top 5      # Nur Top 5 anzeigen
"""

import sys
import time
import argparse

from app.runner import run, print_ranking


def main():
    parser = argparse.ArgumentParser(description="Forex CRV Scanner")
    parser.add_argument("--top", type=int, default=0, help="Nur Top N anzeigen")
    parser.add_argument("--watch", action="store_true", help="Watch-Mode: alle 10 Minuten wiederholen")
    parser.add_argument("--interval", type=int, default=600, help="Watch-Intervall in Sekunden (Default: 600)")
    args = parser.parse_args()

    if args.watch:
        print(f"📡 Watch-Mode – alle {args.interval}s. Strg+C zum Beenden.\n")
        try:
            while True:
                ranked = run(verbose=True)
                if args.top:
                    print_ranking(ranked[:args.top])
                else:
                    print_ranking(ranked)
                print(f"\n⏳ Nächster Scan in {args.interval}s ... (Strg+C = Stop)\n")
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\n  Gestoppt.")
    else:
        ranked = run(verbose=True)
        if args.top:
            print_ranking(ranked[:args.top])
        else:
            print_ranking(ranked)


if __name__ == "__main__":
    main()
