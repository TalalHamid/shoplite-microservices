"""Print Locust results side by side: python3 scripts/show-results.py name1 name2"""
import csv
import sys

print(f"{'Test':<16}{'Requests':>10}{'Failed':>9}{'Req/s':>9}{'Average ms':>12}{'95% ms':>9}")
for name in sys.argv[1:]:
    with open(f"loadtest/results/{name}_stats.csv", newline="") as file:
        total = next(row for row in csv.DictReader(file) if row["Name"] == "Aggregated")
    print(
        f"{name:<16}{total['Request Count']:>10}{total['Failure Count']:>9}"
        f"{float(total['Requests/s']):>9.1f}{float(total['Average Response Time']):>12.0f}{total['95%']:>9}"
    )
