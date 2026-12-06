import csv
import html
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

def report(source, destination):
    totals = defaultdict(Decimal)
    orders = 0
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        keys = {"product", "quantity", "unit_price"}
        if not keys.issubset(reader.fieldnames or []):
            raise ValueError("Required columns: product,quantity,unit_price")
        for row in reader:
            try:
                product = row["product"].strip()
                qty = int(row["quantity"])
                price = Decimal(row["unit_price"])
                if not product or qty <= 0 or not price.is_finite() or price < 0:
                    raise ValueError()
                totals[product] += qty * price
            except (ValueError, TypeError, AttributeError, InvalidOperation) as exc:
                raise ValueError(f"Invalid sale on line {reader.line_num}") from exc
            orders += 1
    sales = sorted(totals.items(), key=lambda item: -item[1])
    rows = "".join(f"<tr><td>{html.escape(name)}</td><td>{amount:,.2f}</td></tr>" for name, amount in sales)
    page = f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Informe de ventas</title>
<style>body{{margin:4rem auto;padding:0 1.2rem;max-width:52rem;background:#f6f5ef;color:#182d28;font:1rem/1.6 system-ui}}h1{{font:clamp(2.4rem,8vw,4rem)/1 Georgia}}table{{width:100%;border-collapse:collapse;background:white}}td,th{{padding:.8rem;border-bottom:1px solid #ccd6d0;text-align:left}}td:last-child,th:last-child{{text-align:right}}</style>
<main><h1>Informe de ventas</h1><p>{orders} líneas de venta · Total {sum(totals.values()):,.2f}</p><table><thead><tr><th>Producto</th><th>Importe</th></tr></thead><tbody>{rows}</tbody></table></main></html>"""
    with destination.open("x", encoding="utf-8") as stream:
        stream.write(page)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate an offline HTML sales report from a CSV in one currency.")
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        report(args.source, args.destination)
    except (ValueError, OSError, csv.Error) as exc:
        sys.exit(str(exc))
