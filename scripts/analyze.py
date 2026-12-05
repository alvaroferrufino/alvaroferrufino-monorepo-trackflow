#!/usr/bin/env python3
"""Analyze a TrackFlow incidents CSV from the command line."""

import argparse
import sys
from pathlib import Path


def main() -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from packages.incident_analyzer.exporter import export_metrics
    from packages.incident_analyzer.metrics import calculate_metrics
    from packages.incident_analyzer.parser import parse_incidents

    argument_parser = argparse.ArgumentParser(
        description="Analiza incidencias de TrackFlow")
    argument_parser.add_argument("csv", help="Ruta del CSV de incidencias")
    arguments = argument_parser.parse_args()
    try:
        metrics = calculate_metrics(parse_incidents(arguments.csv))
    except (OSError, UnicodeError, ValueError):
        print("Error al leer el CSV. Comprueba el archivo y su formato.",
              file=sys.stderr)
        return 1

    total = metrics.valid_total + metrics.invalid_total

    def pct(count): return 100 * count / \
        metrics.valid_total if metrics.valid_total else 0
    labels = {
        "invalid_tracking_number": "Invalid tracking number",
        "carrier_country_mismatch": "Carrier/country mismatch",
        "invalid_category": "Invalid or missing category",
        "invalid_email": "Invalid or missing email",
        "closed_without_score": "Closed incident, no score",
    }
    print("=" * 60)
    print("  TRACKFLOW — INCIDENT REPORT ANALYSIS")
    print(f"  Source file: {Path(arguments.csv).name}")
    print("=" * 60)
    print(f"\nTOTAL RECORDS IN FILE .......... {total}")
    print(f"  ├─ Valid records ................ {metrics.valid_total}")
    print(f"  └─ Invalid / incomplete .......... {metrics.invalid_total}")
    print("\nINVALID RECORDS BREAKDOWN")
    for key, label in labels.items():
        print(f"  ├─ {label:.<34} {metrics.errors.get(key, 0)}")
    print("\nBREAKDOWN BY CATEGORY (valid records)")
    for name, count in metrics.categories.items():
        print(f"  ├─ {name:.<28} {count:>2}  ({pct(count):.1f}%)")
    print("\nBREAKDOWN BY STATUS (valid records)")
    for name, count in metrics.statuses.items():
        print(f"  ├─ {name:.<28} {count:>2}  ({pct(count):.1f}%)")
    print("\nBREAKDOWN BY COUNTRY (valid records)")
    for name, count in metrics.countries.items():
        print(f"  ├─ {name:.<28} {count:>2}  ({pct(count):.1f}%)")
    average = metrics.closed_satisfaction_average
    scored = sum(metrics.satisfaction_scores.values())
    print("\nSATISFACTION INDEX (closed incidents)")
    print(f"  Scored incidents: {scored} of {metrics.statuses['CLOSED']}")
    print(
        f"  Average score: {f'{average:.2f}' if average is not None else 'N/A'} / 5.00")
    satisfaction_labels = {
        1: "Very dissatisfied", 2: "Dissatisfied", 3: "Neutral",
        4: "Satisfied", 5: "Very satisfied",
    }
    for score, label in satisfaction_labels.items():
        print(
            f"  ├─ Score {score} ({label}) ... {metrics.satisfaction_scores[score]}")
    print("\n" + "=" * 60)

    while True:
        try:
            answer = input(
                "Export results to CSV? [y / n]: ").strip().lower()
        except EOFError:
            print(
                "\nNo se recibió una respuesta; no se exportaron resultados.", file=sys.stderr)
            return 1
        if answer == "n":
            return 0
        if answer == "y":
            try:
                export_metrics(metrics, "results.csv")
            except OSError:
                print(
                    "Error al exportar results.csv. Comprueba los permisos y el espacio disponible.", file=sys.stderr)
                return 1
            print("Resultados exportados a results.csv")
            return 0
        print("Please answer y or n.")


if __name__ == "__main__":
    raise SystemExit(main())
