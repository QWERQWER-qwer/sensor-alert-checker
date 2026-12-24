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
    normal_count = count - alert_count
    min_temp = min(temp for _, temp in records)
    y_min = BAR_BASE
    y_max = max(62.0, float(math.ceil((max_temp + 2.0) / 2.0) * 2))

    chart_width = 880
    chart_height = 290
    pad_left = 58
    pad_right = 92
    pad_top = 30
    pad_bottom = 38
    plot_w = chart_width - pad_left - pad_right
    plot_h = chart_height - pad_top - pad_bottom

    def y_pos(val: float) -> float:
        clamped = max(y_min, val)
        ratio = (clamped - y_min) / (y_max - y_min)
        return pad_top + plot_h * (1.0 - ratio)

    threshold_y = y_pos(THRESHOLD)
    danger_h = max(0.0, threshold_y - pad_top)

    grid_lines = []
    tick_values = [45, 50, 55, 60]
    if y_max > 62:
        tick_values.append(int(y_max))
    for tick in tick_values:
        if tick > y_max:
            continue
        y = y_pos(float(tick))
        grid_lines.append(
            f'<line x1="{pad_left}" y1="{y:.1f}" x2="{chart_width - pad_right}" y2="{y:.1f}" stroke="#1e293b" stroke-width="1" />'
            f'<text x="{pad_left - 12}" y="{y + 4:.1f}" text-anchor="end" font-size="11.5" font-weight="600" fill="#94a3b8">{tick}°C</text>'
        )

    bar_slot = plot_w / max(1, count)
    bar_w = min(52.0, bar_slot * 0.52)
    bars_svg = []
    for idx, (time_str, temp) in enumerate(records):
        cx = pad_left + bar_slot * (idx + 0.5)
        bx = cx - bar_w / 2
        by = y_pos(temp)
        bh = max(4.0, (pad_top + plot_h) - by)
        is_alert = temp > THRESHOLD
        fill = "url(#alertBarGrad)" if is_alert else "url(#blueBarGrad)"
        stroke = "#fb7185" if is_alert else "#60a5fa"
        pill_bg = "#450a0a" if is_alert else "#0c2244"
        pill_text = "#fda4af" if is_alert else "#93c5fd"
        bars_svg.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1" />'
            f'<rect x="{cx - 24:.1f}" y="{by - 25:.1f}" width="48" height="19" rx="5" fill="{pill_bg}" stroke="{stroke}" stroke-width="0.8" />'
            f'<text x="{cx:.1f}" y="{by - 12:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="{pill_text}">{temp:.1f}°</text>'
            f'<text x="{cx:.1f}" y="{pad_top + plot_h + 22:.1f}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#cbd5e1">{html.escape(time_str)}</text>'
        )

    threshold_svg = (
        f'<rect x="{pad_left}" y="{pad_top:.1f}" width="{plot_w:.1f}" height="{danger_h:.1f}" fill="url(#dangerZone)" />'
        f'<line x1="{pad_left}" y1="{threshold_y:.1f}" x2="{chart_width - pad_right}" y2="{threshold_y:.1f}" '
        f'stroke="#f43f5e" stroke-width="2" stroke-dasharray="6,4" />'
        f'<rect x="{chart_width - pad_right + 8}" y="{threshold_y - 12:.1f}" width="78" height="24" rx="6" fill="#4c0519" stroke="#f43f5e" stroke-width="1" />'
        f'<text x="{chart_width - pad_right + 47}" y="{threshold_y + 4:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#fda4af">기준 {int(THRESHOLD)}.0°C</text>'
    )

    rows_html = []
    for time_str, temp in records:
        is_alert = temp > THRESHOLD
        pct = max(4.0, min(100.0, ((temp - BAR_BASE) / (y_max - BAR_BASE)) * 100.0))
        bar_cls = "mini-fill-alert" if is_alert else "mini-fill-blue"
        badge = (
            '<span class="badge badge-alert">● 경보</span>'
            if is_alert
            else '<span class="badge badge-normal">● 정상</span>'
        )
        row_cls = "row-alert" if is_alert else ""
        delta = temp - THRESHOLD
        delta_str = f"+{delta:.1f}°C" if delta > 0 else f"{delta:.1f}°C"
        delta_cls = "delta-alert" if is_alert else "delta-normal"
        rows_html.append(
            f'<tr class="{row_cls}">'
            f'<td class="mono">{html.escape(time_str)}</td>'
            f'<td class="mono strong">{temp:.1f}°C</td>'
            f'<td class="mono {delta_cls}">{delta_str}</td>'
            f'<td><div class="mini-track"><div class="mini-fill {bar_cls}" style="width:{pct:.1f}%"></div></div></td>'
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
      background-color: #070d1a;
      background-image:
        radial-gradient(circle at 15% 0%, rgba(37, 99, 235, 0.22), transparent 45%),
        radial-gradient(circle at 85% 15%, rgba(14, 165, 233, 0.14), transparent 40%),
        linear-gradient(rgba(59, 130, 246, 0.04) 1px, transparent 1px),
        linear-gradient(90deg, rgba(59, 130, 246, 0.04) 1px, transparent 1px);
      background-size: 100% 100%, 100% 100%, 28px 28px, 28px 28px;
      color: #e2e8f0;
      padding: 20px 24px;
    }}
    .shell {{
      max-width: 952px;
      margin: 0 auto;
    }}
    .topbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      background: #0d172a;
      border: 1px solid #1e3a5f;
      border-top: 3px solid #3b82f6;
      border-radius: 14px;
      padding: 18px 22px;
      margin-bottom: 16px;
      box-shadow: 0 12px 30px rgba(2, 6, 23, 0.5);
    }}
    .brand-eyebrow {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.08em;
      color: #60a5fa;
      text-transform: uppercase;
      margin-bottom: 5px;
    }}
    .pulse-dot {{
      width: 8px;
      height: 8px;
      border-radius: 999px;
      background: #38bdf8;
      box-shadow: 0 0 0 4px rgba(56, 189, 248, 0.2);
      display: inline-block;
    }}
    .topbar h1 {{
      font-size: 24px;
      font-weight: 800;
      color: #f8fafc;
      letter-spacing: -0.02em;
    }}
    .topbar-sub {{
      font-size: 12.5px;
      color: #94a3b8;
      margin-top: 3px;
    }}
    .meta-pills {{
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 6px;
    }}
    .meta-pill {{
      font-size: 12px;
      font-weight: 600;
      padding: 5px 11px;
      border-radius: 8px;
      background: #0f213d;
      border: 1px solid #1d4ed8;
      color: #bfdbfe;
      white-space: nowrap;
    }}
    .meta-pill-alert {{
      background: rgba(159, 18, 57, 0.25);
      border-color: #e11d48;
      color: #fda4af;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 12px;
      margin-bottom: 16px;
    }}
    .kpi {{
      background: #0d172a;
      border: 1px solid #1e293b;
      border-left: 4px solid #3b82f6;
      border-radius: 12px;
      padding: 15px 16px;
      box-shadow: 0 6px 18px rgba(2, 6, 23, 0.35);
    }}
    .kpi.cyan {{ border-left-color: #38bdf8; }}
    .kpi.indigo {{ border-left-color: #60a5fa; }}
    .kpi.alert {{
      border-left-color: #f43f5e;
      background: linear-gradient(135deg, #1b0f1b, #0d172a 70%);
    }}
    .kpi-label {{
      font-size: 12px;
      font-weight: 600;
      color: #94a3b8;
      margin-bottom: 6px;
    }}
    .kpi-val {{
      font-size: 25px;
      font-weight: 800;
      color: #f8fafc;
      font-variant-numeric: tabular-nums;
      line-height: 1.15;
    }}
    .kpi.alert .kpi-val {{
      color: #fb7185;
    }}
    .kpi-foot {{
      margin-top: 6px;
      font-size: 11.5px;
      color: #64748b;
    }}
    .panel {{
      background: #0d172a;
      border: 1px solid #1e3a5f;
      border-radius: 14px;
      padding: 16px 20px;
      margin-bottom: 16px;
      box-shadow: 0 10px 24px rgba(2, 6, 23, 0.4);
    }}
    .panel:last-child {{
      margin-bottom: 0;
    }}
    .panel-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
      gap: 10px;
      flex-wrap: wrap;
    }}
    .panel-title {{
      font-size: 15.5px;
      font-weight: 700;
      color: #f1f5f9;
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }}
    .title-bar {{
      width: 4px;
      height: 16px;
      border-radius: 2px;
      background: #3b82f6;
      display: inline-block;
    }}
    .legend {{
      display: flex;
      gap: 14px;
      font-size: 11.5px;
      color: #cbd5e1;
      font-weight: 600;
    }}
    .legend span {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}
    .swatch {{
      width: 10px;
      height: 10px;
      border-radius: 3px;
      display: inline-block;
    }}
    .dash-swatch {{
      width: 14px;
      border-top: 2px dashed #f43f5e;
      display: inline-block;
    }}
    .chart-frame {{
      background: #081020;
      border: 1px solid #172554;
      border-radius: 10px;
      padding: 8px 6px 4px 6px;
    }}
    svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .chart-caption {{
      display: flex;
      justify-content: space-between;
      font-size: 11px;
      color: #64748b;
      margin-top: 8px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    th {{
      text-align: left;
      padding: 9px 12px;
      font-size: 11.5px;
      font-weight: 700;
      color: #93c5fd;
      background: #0a1930;
      border-bottom: 1px solid #1e3a5f;
    }}
    td {{
      padding: 8px 12px;
      border-bottom: 1px solid #172338;
      color: #e2e8f0;
    }}
    tr:last-child td {{
      border-bottom: none;
    }}
    tr.row-alert {{
      background: rgba(136, 19, 55, 0.22);
    }}
    .mono {{
      font-variant-numeric: tabular-nums;
    }}
    .strong {{
      font-weight: 700;
      color: #f8fafc;
    }}
    .delta-normal {{ color: #60a5fa; font-size: 12px; }}
    .delta-alert {{ color: #fb7185; font-size: 12px; font-weight: 700; }}
    .mini-track {{
      width: 100%;
      max-width: 240px;
      height: 8px;
      border-radius: 999px;
      background: #172554;
      overflow: hidden;
    }}
    .mini-fill {{
      height: 100%;
      border-radius: 999px;
    }}
    .mini-fill-blue {{
      background: linear-gradient(90deg, #1d4ed8, #38bdf8);
    }}
    .mini-fill-alert {{
      background: linear-gradient(90deg, #be123c, #fb7185);
    }}
    .badge {{
      display: inline-block;
      padding: 2px 10px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 700;
    }}
    .badge-normal {{
      background: rgba(37, 99, 235, 0.2);
      border: 1px solid #2563eb;
      color: #93c5fd;
    }}
    .badge-alert {{
      background: rgba(225, 29, 72, 0.22);
      border: 1px solid #f43f5e;
      color: #fda4af;
    }}
  </style>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div>
        <div class="brand-eyebrow"><span class="pulse-dot"></span>FACTORY THERMAL TELEMETRY</div>
        <h1>우리 공장 온도 관제판</h1>
        <p class="topbar-sub">센서 로그 실시간 분석 · 정상 {normal_count}건 / 경보 {alert_count}건 · 최저 {min_temp:.1f}°C ~ 최고 {max_temp:.1f}°C</p>
      </div>
      <div class="meta-pills">
        <span class="meta-pill">데이터: sensor_log.csv</span>
        <span class="meta-pill meta-pill-alert">경보 기준: {int(THRESHOLD)}.0°C 초과</span>
      </div>
    </header>

    <section class="kpi-grid">
      <div class="kpi">
        <div class="kpi-label">기록 수</div>
        <div class="kpi-val">{count}건</div>
        <div class="kpi-foot">정상 {normal_count}건 · 경보 {alert_count}건</div>
      </div>
      <div class="kpi cyan">
        <div class="kpi-label">평균 온도</div>
        <div class="kpi-val">{avg_temp:.1f}°C</div>
        <div class="kpi-foot">전체 구간 평균치</div>
      </div>
      <div class="kpi indigo">
        <div class="kpi-label">최고 온도</div>
        <div class="kpi-val">{max_temp:.1f}°C</div>
        <div class="kpi-foot">발생 시각 {html.escape(max_time)}</div>
      </div>
      <div class="kpi alert">
        <div class="kpi-label">경보 수</div>
        <div class="kpi-val">{alert_count}회</div>
        <div class="kpi-foot">{int(THRESHOLD)}도 초과 감지</div>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div class="panel-title"><span class="title-bar"></span>시간별 온도 막대 그래프</div>
        <div class="legend">
          <span><i class="swatch" style="background:#3b82f6;"></i>정상 ({int(THRESHOLD)}°C 이하)</span>
          <span><i class="swatch" style="background:#f43f5e;"></i>경보 ({int(THRESHOLD)}°C 초과)</span>
          <span><i class="dash-swatch"></i>기준선 ({int(THRESHOLD)}.0°C)</span>
        </div>
      </div>
      <div class="chart-frame">
        <svg viewBox="0 0 {chart_width} {chart_height}" role="img" aria-label="시간별 온도 막대 그래프">
          <defs>
            <linearGradient id="blueBarGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#38bdf8" />
              <stop offset="100%" stop-color="#1d4ed8" />
            </linearGradient>
            <linearGradient id="alertBarGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#fb7185" />
              <stop offset="100%" stop-color="#be123c" />
            </linearGradient>
            <linearGradient id="dangerZone" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#f43f5e" stop-opacity="0.16" />
              <stop offset="100%" stop-color="#f43f5e" stop-opacity="0.04" />
            </linearGradient>
          </defs>
          {"".join(grid_lines)}
          <line x1="{pad_left}" y1="{pad_top + plot_h}" x2="{chart_width - pad_right}" y2="{pad_top + plot_h}" stroke="#334155" stroke-width="1.5" />
          {threshold_svg}
          {"".join(bars_svg)}
        </svg>
      </div>
      <div class="chart-caption">
        <span>Y축 기준: {int(y_min)}°C 바닥 적용 (48.5°C ~ 60.0°C 편차 강조)</span>
        <span>오프라인 단독 HTML 리포트</span>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div class="panel-title"><span class="title-bar"></span>전체 온도 기록 표</div>
      </div>
      <table>
        <thead>
          <tr>
            <th>시간</th>
            <th>측정 온도</th>
            <th>기준 대비</th>
            <th>온도 게이지 ({int(y_min)}°C~{int(y_max)}°C)</th>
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
