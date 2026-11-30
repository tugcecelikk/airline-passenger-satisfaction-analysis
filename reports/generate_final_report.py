"""Generate the visual final report from data/raw/train.csv."""
from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw" / "train.csv"
OUTPUT = ROOT / "reports" / "Final_Report.pdf"
FONT = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
FONT_BOLD = Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
pdfmetrics.registerFont(TTFont("Arial", str(FONT)))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONT_BOLD)))

NAVY = colors.HexColor("#10243A")
BLUE = colors.HexColor("#2864DC")
TEAL = colors.HexColor("#14B8A6")
PALE = colors.HexColor("#F1F5FA")
GREY = colors.HexColor("#65758B")
INK = colors.HexColor("#1A2C42")
WHITE = colors.white
W, H = A4


def txt(c, x, y, value, size=10, color=INK, font="Arial"):
    c.setFillColor(color)
    c.setFont(font, size)
    c.drawString(x, y, str(value))


def wrap(c, text, x, y, width, size=10, leading=15, color=INK, font="Arial"):
    words, line = text.split(), ""
    c.setFillColor(color)
    c.setFont(font, size)
    for word in words:
        candidate = (line + " " + word).strip()
        if pdfmetrics.stringWidth(candidate, font, size) > width and line:
            c.drawString(x, y, line)
            y -= leading
            line = word
        else:
            line = candidate
    if line:
        c.drawString(x, y, line)
        y -= leading
    return y


def rounded(c, x, y, width, height, fill, radius=12, stroke=None):
    c.setFillColor(fill)
    c.setStrokeColor(stroke or fill)
    c.roundRect(x, y, width, height, radius, fill=1, stroke=bool(stroke))


def header(c, eyebrow, title, subtitle, page):
    c.setFillColor(NAVY)
    c.rect(0, H - 142, W, 142, fill=1, stroke=0)
    txt(c, 42, H - 42, eyebrow.upper(), 8, colors.HexColor("#9CC5FF"), "Arial-Bold")
    txt(c, 42, H - 75, title, 23, WHITE, "Arial-Bold")
    wrap(c, subtitle, 42, H - 99, W - 84, 9, 13, colors.HexColor("#D8E5F5"))
    c.setStrokeColor(colors.HexColor("#DDE5EF"))
    c.line(42, 36, W - 42, 36)
    txt(c, 42, 22, "Airline Passenger Satisfaction Analysis  •  train.csv", 7, GREY)
    c.setFont("Arial", 7)
    c.setFillColor(GREY)
    c.drawRightString(W - 42, 22, f"{page} / 2")


def bar_chart(c, x, y, width, height, title, values, color=BLUE, max_value=100, suffix="%"):
    txt(c, x, y + height - 16, title, 11, NAVY, "Arial-Bold")
    top, row_h = y + height - 42, 28
    label_w, right_pad = 112, 38
    chart_w = width - label_w - right_pad
    for label, value in values:
        yy = top
        txt(c, x, yy + 4, label, 8, GREY)
        rounded(c, x + label_w, yy, chart_w, 12, PALE, 6)
        rounded(c, x + label_w, yy, chart_w * min(max(value, 0) / max_value, 1), 12, color, 6)
        c.setFont("Arial-Bold", 8)
        c.setFillColor(NAVY)
        c.drawRightString(x + width, yy + 2, f"{value:.1f}{suffix}")
        top -= row_h


def main():
    df = pd.read_csv(DATA)
    sat = df["satisfaction"].astype(str).str.strip().str.lower().eq("satisfied")
    n = len(df)
    rate = sat.mean() * 100
    dissatisfied = 100 - rate
    class_rates = (df.assign(_sat=sat).groupby("Class")["_sat"].mean() * 100).to_dict()
    travel_rates = (df.assign(_sat=sat).groupby("Type of Travel")["_sat"].mean() * 100).to_dict()
    customer_rates = (df.assign(_sat=sat).groupby("Customer Type")["_sat"].mean() * 100).to_dict()
    avg_delay = pd.to_numeric(df["Arrival Delay in Minutes"], errors="coerce").mean()
    delay_group = df.assign(_sat=sat).groupby("_sat")["Arrival Delay in Minutes"].mean()
    service_cols = ["Inflight wifi service", "Online boarding", "Seat comfort", "Inflight entertainment", "On-board service", "Leg room service", "Food and drink", "Cleanliness"]
    service = df[service_cols].groupby(sat).mean()
    service_unsat = service.loc[False]
    service_sat = service.loc[True]
    low_services = sorted(service_unsat.items(), key=lambda item: item[1])[:4]

    c = canvas.Canvas(str(OUTPUT), pagesize=A4)
    c.setTitle("Airline Passenger Satisfaction - Visual Final Report")
    c.setAuthor("Tugce Celik")
    margin = 42
    header(c, "Passenger experience · 2026", "Passenger Satisfaction at a Glance", "Insights from more than 103,000 survey responses reveal the passenger segments and service factors most associated with satisfaction.", 1)

    card_y, card_h, gap = H - 212, 54, 10
    card_w = (W - 2 * margin - 3 * gap) / 4
    metrics = [(f"{n:,}", "survey responses"), (f"{rate:.1f}%", "satisfied"), (f"{dissatisfied:.1f}%", "dissatisfied"), (f"{avg_delay:.1f} min", "avg. arrival delay")]
    for i, (value, label) in enumerate(metrics):
        x = margin + i * (card_w + gap)
        rounded(c, x, card_y, card_w, card_h, WHITE, 11, colors.HexColor("#E1E8F0"))
        txt(c, x + 10, card_y + 31, value, 16, NAVY, "Arial-Bold")
        txt(c, x + 10, card_y + 13, label, 7.5, GREY)

    by_class = [("Business", class_rates.get("Business", 0)), ("Economy Plus", class_rates.get("Eco Plus", 0)), ("Economy", class_rates.get("Eco", 0))]
    by_travel = [("Business travel", travel_rates.get("Business travel", 0)), ("Personal travel", travel_rates.get("Personal Travel", 0))]
    by_customer = [("Loyal customer", customer_rates.get("Loyal Customer", 0)), ("Disloyal customer", customer_rates.get("disloyal Customer", 0))]
    chart_y = H - 400
    chart_h = 142
    bar_chart(c, margin, chart_y, W / 2 - 55, chart_h, "Satisfaction by travel class", by_class)
    bar_chart(c, W / 2 + 12, chart_y, W / 2 - 54, chart_h, "Satisfaction by travel purpose", by_travel)
    bar_chart(c, margin, chart_y - 157, W - 2 * margin, chart_h, "Satisfaction by customer type", by_customer)

    insight_y = chart_y - 190
    rounded(c, margin, insight_y - 82, W - 2 * margin, 82, PALE, 12)
    txt(c, margin + 14, insight_y - 20, "Key finding", 10, NAVY, "Arial-Bold")
    text = (f"Satisfaction varies by travel class and purpose. Rates are {class_rates.get('Business', 0):.1f}% in Business and {class_rates.get('Eco', 0):.1f}% in Economy. "
            f"The rate is {travel_rates.get('Business travel', 0):.1f}% for business travel and {travel_rates.get('Personal Travel', 0):.1f}% for personal travel. "
            "These gaps make segment-specific service experience a priority for further investigation.")
    wrap(c, text, margin + 14, insight_y - 40, W - 2 * margin - 28, 8.5, 12, INK)
    c.showPage()

    header(c, "Service quality · operations", "Areas for Improvement", "Service ratings and operational delay measures were compared between satisfied and dissatisfied passengers.", 2)
    chart2_y = H - 270
    # Paired horizontal bars on a common 0-5 scale.
    txt(c, margin, chart2_y + 20, "Service ratings (1–5)", 12, NAVY, "Arial-Bold")
    chart_items = [("Wi-Fi", "Inflight wifi service"), ("Online boarding", "Online boarding"), ("Seat comfort", "Seat comfort"), ("Entertainment", "Inflight entertainment"), ("On-board service", "On-board service"), ("Legroom", "Leg room service"), ("Food and drink", "Food and drink"), ("Cleanliness", "Cleanliness")]
    start_y = chart2_y - 14
    label_w = 100
    bar_w = 205
    for label, col in chart_items:
        yy = start_y
        txt(c, margin, yy + 8, label, 8, GREY)
        for offset, val, color in [(0, service_unsat[col], BLUE), (11, service_sat[col], TEAL)]:
            rounded(c, margin + label_w, yy + offset, bar_w, 7, PALE, 3)
            rounded(c, margin + label_w, yy + offset, bar_w * val / 5, 7, color, 3)
        txt(c, margin + label_w + bar_w + 8, yy + 10, f"{service_unsat[col]:.1f}", 7.5, BLUE, "Arial-Bold")
        txt(c, margin + label_w + bar_w + 8, yy - 1, f"{service_sat[col]:.1f}", 7.5, TEAL, "Arial-Bold")
        start_y -= 34
    # legend
    rounded(c, margin + label_w, start_y + 2, 7, 7, BLUE, 3)
    txt(c, margin + label_w + 12, start_y + 2, "Dissatisfied", 7, GREY)
    rounded(c, margin + label_w + 95, start_y + 2, 7, 7, TEAL, 3)
    txt(c, margin + label_w + 107, start_y + 2, "Satisfied", 7, GREY)

    box_y = start_y - 112
    rounded(c, margin, box_y, W - 2 * margin, 82, PALE, 12)
    txt(c, margin + 14, box_y + 61, "Operational delays", 10, NAVY, "Arial-Bold")
    unsat_delay = delay_group.get(False, float("nan"))
    sat_delay = delay_group.get(True, float("nan"))
    wrap(c, f"Average arrival delay is {avg_delay:.1f} minutes across all passengers, {unsat_delay:.1f} minutes for dissatisfied passengers, and {sat_delay:.1f} minutes for satisfied passengers. This association alone does not establish causation; delay communications and operational improvements should be monitored separately.", margin + 14, box_y + 43, W - 2 * margin - 28, 8.5, 12, INK)

    # concise actions
    action_y = box_y - 25
    txt(c, margin, action_y, "Recommended Actions", 12, NAVY, "Arial-Bold")
    actions = [
        "Track Wi-Fi, online boarding, and seat comfort ratings among Economy passengers.",
        "Monitor personal travelers separately and test service improvements that address their needs.",
        "For passengers affected by delays, measure notification timing alongside satisfaction feedback.",
    ]
    yy = action_y - 21
    for i, item in enumerate(actions, 1):
        c.setFillColor(TEAL)
        c.circle(margin + 5, yy + 3, 5, fill=1, stroke=0)
        txt(c, margin + 2, yy + 1, str(i), 6, WHITE, "Arial-Bold")
        yy = wrap(c, item, margin + 18, yy + 1, W - 2 * margin - 18, 8.5, 13, INK)
        yy -= 8

    note = f"Coverage: {n:,} observations, {df.shape[1]} columns; satisfaction is the target. The Arrival Delay in Minutes field has {df['Arrival Delay in Minutes'].isna().sum():,} missing value(s); delay averages use available values. Ratings use a 1–5 scale. Segment comparisons are descriptive."
    wrap(c, note, margin, 52, W - 2 * margin, 7.3, 10, GREY)
    c.save()
    print(f"created {OUTPUT} ({OUTPUT.stat().st_size:,} bytes)")

if __name__ == "__main__":
    main()
