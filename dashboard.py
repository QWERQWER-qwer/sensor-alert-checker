import csv
import sys
from pathlib import Path

THRESHOLD = 58.0
BAR_BASE = 45.0
CSV_PATH = Path(__file__).resolve().parent / "sensor_log.csv"


def load_records(csv_path: Path) -> list[tuple[str, float]]:
    records: list[tuple[str, float]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            time_str = row["시간"].strip()
            temp = float(row["온도"].strip())
            records.append((time_str, temp))
    return records


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    records = load_records(CSV_PATH)
    count = len(records)
    avg_temp = sum(temp for _, temp in records) / count
    max_time, max_temp = max(records, key=lambda item: item[1])
    alert_count = sum(1 for _, temp in records if temp > THRESHOLD)

    print("우리 공장 온도 관제판")
    print(f"기록 {count}건")
    print(f"평균 {avg_temp:.1f}도")
    print(f"최고 {max_temp:.1f}도 ({max_time})")
    print(f"{int(THRESHOLD)}도 초과 {alert_count}회")
    print()

    for time_str, temp in records:
        bar_len = max(0, int(temp - BAR_BASE))
        bar = "■" * bar_len
        suffix = " 경보" if temp > THRESHOLD else ""
        print(f"{time_str} {temp:.1f}도 {bar}{suffix}")


if __name__ == "__main__":
    main()
