import csv
import html
import math
import sys
from pathlib import Path

THRESHOLD = 58.0
BAR_BASE = 45.0
BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "sensor_log.csv"
REPORT_PATH = BASE_DIR / "report.html"


def load_records(csv_path: Path) -> list[tuple[str, float]]:
    records: list[tuple[str, float]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            time_str = row["시간"].strip()
            temp = float(row["온도"].strip())
            records.append((time_str, temp))
    return records


def build_report_html(
    records: list[tuple[str, float]],
    avg_temp: float,
    max_time: str,
    max_temp: float,
    alert_count: int,
) -> str:
    count = len(records)
    y_min = BAR_BASE
    y_max = max(62.0, float(math.ceil((max_temp + 2.0) / 2.0) * 2))

    chart_width = 860
    chart_height = 290
    pad_left = 56
    pad_right = 76
    pad_top = 28
    pad_bottom = 38
    plot_w = chart_width - pad_left - pad_right
    plot_h = chart_height - pad_top - pad_bottom

    def y_pos(val: float) -> float:
        clamped = max(y_min, val)
        ratio = (clamped - y_min) / (y_max - y_min)
        return pad_top + plot_h * (1.0 - ratio)

    grid_lines = []
    tick_values = [45, 50, 55, 60]
    if y_max > 62:
        tick_values.append(int(y_max))
    for tick in tick_values:
        if tick > y_max:
            continue
        y = y_pos(float(tick))
        grid_lines.append(
            f'<line x1="{pad_left}" y1="{y:.1f}" x2="{chart_width - pad_right}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1" />'
            f'<text x="{pad_left - 10}" y="{y + 4:.1f}" text-anchor="end" font-size="12" fill="#64748b">{tick}°C</text>'
        )

    bar_slot = plot_w / max(1, count)
    bar_w = min(56.0, bar_slot * 0.56)
    bars_svg = []
    for idx, (time_str, temp) in enumerate(records):
        cx = pad_left + bar_slot * (idx + 0.5)
        bx = cx - bar_w / 2
        by = y_pos(temp)
        bh = max(3.0, (pad_top + plot_h) - by)
        is_alert = temp > THRESHOLD
        fill = "#dc2626" if is_alert else "#2563eb"
        label_color = "#b91c1c" if is_alert else "#1e3a8a"
        bars_svg.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="6" fill="{fill}" />'
            f'<text x="{cx:.1f}" y="{by - 8:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="{label_color}">{temp:.1f}°</text>'
            f'<text x="{cx:.1f}" y="{pad_top + plot_h + 22:.1f}" text-anchor="middle" font-size="12" fill="#334155">{html.escape(time_str)}</text>'
        )

    threshold_y = y_pos(THRESHOLD)
    threshold_svg = (
        f'<line x1="{pad_left}" y1="{threshold_y:.1f}" x2="{chart_width - pad_right}" y2="{threshold_y:.1f}" '
        f'stroke="#dc2626" stroke-width="2" stroke-dasharray="6,4" />'
        f'<rect x="{chart_width - pad_right + 6}" y="{threshold_y - 11:.1f}" width="66" height="22" rx="6" fill="#fee2e2" />'
        f'<text x="{chart_width - pad_right + 39}" y="{threshold_y + 4:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#dc2626">기준 {int(THRESHOLD)}°C</text>'
    )

    rows_html = []
    for time_str, temp in records:
        is_alert = temp > THRESHOLD
        badge = (
            '<span class="badge badge-alert">경보</span>'
            if is_alert
            else '<span class="badge badge-normal">정상</span>'
        )
        row_class = "row-alert" if is_alert else ""
        rows_html.append(
            f'<tr class="{row_class}">'
            f"<td>{html.escape(time_str)}</td>"
            f"<td>{temp:.1f}도</td>"
            f"<td>{badge}</td>"
            "</tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>우리 공장 온도 관제판</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif;
      background: #f1f5f9;
      color: #0f172a;
      padding: 22px 24px;
    }}
    .container {{
      max-width: 940px;
      margin: 0 auto;
    }}
    header {{
      background: linear-gradient(135deg, #1d4ed8, #2563eb);
      color: #ffffff;
      border-radius: 16px;
      padding: 20px 26px;
      margin-bottom: 16px;
      box-shadow: 0 8px 20px rgba(37, 99, 235, 0.18);
    }}
    header h1 {{
      font-size: 25px;
      font-weight: 800;
      margin-bottom: 4px;
    }}
    header p {{
      font-size: 13px;
      opacity: 0.92;
    }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 14px;
      margin-bottom: 16px;
    }}
    .card {{
      background: #ffffff;
      border-radius: 14px;
      padding: 16px 18px;
      border: 1px solid #e2e8f0;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }}
    .card-label {{
      font-size: 13px;
      color: #64748b;
      margin-bottom: 6px;
      font-weight: 600;
    }}
    .card-value {{
      font-size: 23px;
      font-weight: 800;
      color: #1d4ed8;
    }}
    .card-sub {{
      font-size: 12px;
      color: #64748b;
      margin-top: 3px;
    }}
    .card-alert .card-value {{
      color: #dc2626;
    }}
    .panel {{
      background: #ffffff;
      border-radius: 14px;
      padding: 18px 22px;
      border: 1px solid #e2e8f0;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
      margin-bottom: 16px;
    }}
    .panel:last-child {{
      margin-bottom: 0;
    }}
    .panel-title {{
      font-size: 16px;
      font-weight: 700;
      color: #0f172a;
      margin-bottom: 10px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .legend {{
      display: flex;
      gap: 14px;
      font-size: 12px;
      color: #475569;
      font-weight: 500;
    }}
    .legend span {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}
    .dot {{
      width: 10px;
      height: 10px;
      border-radius: 3px;
      display: inline-block;
    }}
    .dash-line {{
      width: 14px;
      height: 0;
      border-top: 2px dashed #dc2626;
      display: inline-block;
    }}
    .chart-wrap {{
      width: 100%;
    }}
    svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13.5px;
    }}
    th, td {{
      padding: 8px 14px;
      text-align: left;
      border-bottom: 1px solid #e2e8f0;
    }}
    th {{
      background: #eff6ff;
      color: #1e40af;
      font-weight: 700;
    }}
    tr.row-alert {{
      background: #fef2f2;
    }}
    .badge {{
      display: inline-block;
      padding: 2px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
    }}
    .badge-normal {{
      background: #dbeafe;
      color: #1d4ed8;
    }}
    .badge-alert {{
      background: #fee2e2;
      color: #dc2626;
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>우리 공장 온도 관제판</h1>
      <p>센서 온도 기록 실시간 요약 및 {int(THRESHOLD)}도 초과 경보 현황 (기준선 45°C ~)</p>
    </header>

    <section class="cards">
      <div class="card">
        <div class="card-label">기록 수</div>
        <div class="card-value">{count}건</div>
        <div class="card-sub">sensor_log.csv</div>
      </div>
      <div class="card">
        <div class="card-label">평균 온도</div>
        <div class="card-value">{avg_temp:.1f}도</div>
        <div class="card-sub">전체 측정 평균</div>
      </div>
      <div class="card">
        <div class="card-label">최고 온도</div>
        <div class="card-value">{max_temp:.1f}도</div>
        <div class="card-sub">측정 시각 {html.escape(max_time)}</div>
      </div>
      <div class="card card-alert">
        <div class="card-label">경보 수</div>
        <div class="card-value">{alert_count}회</div>
        <div class="card-sub">{int(THRESHOLD)}도 초과 기록</div>
      </div>
    </section>

    <section class="panel">
      <div class="panel-title">
        <span>시간별 온도 막대 그래프</span>
        <div class="legend">
          <span><i class="dot" style="background:#2563eb;"></i>정상 ({int(THRESHOLD)}도 이하)</span>
          <span><i class="dot" style="background:#dc2626;"></i>경보 ({int(THRESHOLD)}도 초과)</span>
          <span><i class="dash-line"></i>기준선 ({int(THRESHOLD)}°C)</span>
        </div>
      </div>
      <div class="chart-wrap">
        <svg viewBox="0 0 {chart_width} {chart_height}" role="img" aria-label="시간별 온도 막대 그래프">
          {"".join(grid_lines)}
          <line x1="{pad_left}" y1="{pad_top + plot_h}" x2="{chart_width - pad_right}" y2="{pad_top + plot_h}" stroke="#94a3b8" stroke-width="1.5" />
          {"".join(bars_svg)}
          {threshold_svg}
        </svg>
      </div>
    </section>

    <section class="panel">
      <div class="panel-title"><span>전체 기록 표</span></div>
      <table>
        <thead>
          <tr>
            <th>시간</th>
            <th>온도</th>
            <th>상태</th>
          </tr>
        </thead>
        <tbody>
          {"".join(rows_html)}
        </tbody>
      </table>
    </section>
  </div>
</body>
</html>
"""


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

    report_html = build_report_html(records, avg_temp, max_time, max_temp, alert_count)
    REPORT_PATH.write_text(report_html, encoding="utf-8")


if __name__ == "__main__":
    main()
