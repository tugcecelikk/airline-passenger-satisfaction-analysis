from pathlib import Path
import io

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Yolcu Memnuniyeti | Analiz", page_icon="✈️", layout="wide")

NAVY, BLUE, TEAL, CORAL = "#10243A", "#2864DC", "#14B8A6", "#F0785A"
MUTED, PALE = "#6B7A90", "#EAF0F6"
SAT_COLORS = {"Memnun": TEAL, "Memnun değil": BLUE}
ALIASES = {
    "satisfaction": ["satisfaction", "Satisfaction"],
    "class": ["Class", "class"], "travel": ["Type of Travel", "type_of_travel"],
    "customer": ["Customer Type", "customer_type"], "age": ["Age", "age"],
    "gender": ["Gender", "gender"], "distance": ["Flight Distance", "flight_distance"],
    "departure": ["Departure Delay in Minutes", "departure_delay_in_minutes"],
    "arrival": ["Arrival Delay in Minutes", "arrival_delay_in_minutes"],
}
SERVICE_COLUMNS = [
    "Inflight wifi service", "Ease of Online booking", "Gate location",
    "Departure/Arrival time convenient", "Food and drink", "Online boarding",
    "Seat comfort", "Inflight entertainment", "On-board service",
    "Leg room service", "Baggage handling", "Checkin service",
    "Inflight service", "Cleanliness",
]

st.markdown("""
<style>
.stApp {background:#F4F7FB;color:#10243A}
[data-testid="stSidebar"] {background:#10243A}
[data-testid="stSidebar"] * {color:#F5F8FC}
.hero {padding:1.2rem 1.6rem;border-radius:18px;color:white;
 background:linear-gradient(112deg,#10243A 0%,#174B75 62%,#2864DC 100%);margin-bottom:1rem}
.hero h1 {font-size:1.8rem;margin:0}.hero p {margin:.35rem 0 0;color:#D8E6F5}
div[data-testid="stMetric"] {background:white;padding:1rem;border:1px solid #E3EAF2;border-radius:15px}
div[data-testid="stMetricLabel"] {color:#6B7A90}
.stTabs [data-baseweb="tab-list"] {gap:10px;border-bottom:1px solid #DDE5EF}
.stTabs [data-baseweb="tab"] {height:48px;background:transparent;color:#65758B;font-weight:600}
.stTabs [aria-selected="true"] {color:#10243A;border-bottom:3px solid #14B8A6}
.panel-title {font-size:1.08rem;font-weight:700;color:#10243A;margin:.2rem 0 .5rem}
.insight-card {height:100%;padding:1rem 1.1rem;background:white;border:1px solid #E3EAF2;
 border-top:4px solid #14B8A6;border-radius:14px;min-height:132px}
.insight-card h4 {margin:.1rem 0 .6rem;color:#10243A}
.insight-card p {margin:0;color:#52637A;font-size:.92rem;line-height:1.5}
</style>
""", unsafe_allow_html=True)


def find_col(frame, key):
    return next((name for name in ALIASES[key] if name in frame.columns), None)


def percent(value):
    return f"%{value:.1f}".replace(".", ",")


def chart_layout(fig, height=330, **kwargs):
    fig.update_layout(height=height, margin=dict(t=28, b=18, l=12, r=18),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font_color=NAVY, legend_title_text="", **kwargs)
    return fig


@st.cache_data(show_spinner=False)
def uploaded_csv(file_bytes):
    return pd.read_csv(io.BytesIO(file_bytes))

st.markdown('<div class="hero"><h1>✈️ Yolcu Memnuniyeti</h1><p>Yolcu profili · temel göstergeler · aksiyon alanları</p></div>', unsafe_allow_html=True)
with st.sidebar:
    st.markdown("## Analiz filtreleri")
    upload = st.file_uploader("CSV veri seti", type=["csv"])
    if upload:
        raw = uploaded_csv(upload.getvalue())
        st.success(f"{len(raw):,} yolcu yüklendi")
    else:
        source = Path(__file__).resolve().parent.parent / "data" / "raw" / "train.csv"
        if not source.exists():
            st.info("train.csv dosyasını yükleyerek başlayın.")
            st.stop()
        raw = pd.read_csv(source)
        st.caption("Kaynak: data/raw/train.csv")

sat_col = find_col(raw, "satisfaction")
if sat_col is None:
    st.error("Memnuniyet alanı bulunamadı (satisfaction).")
    st.stop()

df = raw.copy()
df["_sat"] = df[sat_col].astype(str).str.strip().str.lower().isin(["satisfied", "1", "true", "yes"])
df["_memnuniyet"] = df["_sat"].map({True: "Memnun", False: "Memnun değil"})
with st.sidebar:
    for key, label in [("class", "Uçuş sınıfı"), ("travel", "Seyahat amacı"), ("customer", "Müşteri tipi"), ("gender", "Cinsiyet")]:
        col = find_col(df, key)
        if col:
            options = sorted(df[col].dropna().astype(str).unique())
            selected = st.multiselect(label, options, default=options, key=f"filter_{key}")
            df = df[df[col].astype(str).isin(selected)]
    age_col = find_col(df, "age")
    if age_col and not df.empty and pd.api.types.is_numeric_dtype(df[age_col]):
        lo, hi = int(df[age_col].min()), int(df[age_col].max())
        ages = st.slider("Yaş aralığı", lo, hi, (lo, hi))
        df = df[df[age_col].between(*ages)]

if df.empty:
    st.warning("Seçili filtrelerle eşleşen yolcu yok.")
    st.stop()

n = len(df)
sat_rate = df["_sat"].mean() * 100
dissat_rate = 100 - sat_rate
arrival_col, departure_col = find_col(df, "arrival"), find_col(df, "departure")
distance_col = find_col(df, "distance")
avg_arrival = pd.to_numeric(df[arrival_col], errors="coerce").mean() if arrival_col else None
avg_departure = pd.to_numeric(df[departure_col], errors="coerce").mean() if departure_col else None
avg_distance = pd.to_numeric(df[distance_col], errors="coerce").mean() if distance_col else None
service_cols = [c for c in SERVICE_COLUMNS if c in df.columns]

# Three dashboard views follow the reference flow: passenger profile, KPI detail, executive overview.
tab_passengers, tab_metrics, tab_overview = st.tabs(["👥  Yolcu Profili", "📊  Temel KPI'lar", "💡  Genel Bakış"])

with tab_passengers:
    k = st.columns(4)
    k[0].metric("Toplam yolcu", f"{n:,}")
    k[1].metric("Memnuniyet oranı", percent(sat_rate))
    customer_col, travel_col = find_col(df, "customer"), find_col(df, "travel")
    loyal_share = (df[customer_col].astype(str).str.strip().str.lower().eq("loyal customer").mean() * 100) if customer_col else None
    business_share = (df[travel_col].astype(str).str.lower().str.contains("business").mean() * 100) if travel_col else None
    k[2].metric("Sadık müşteri", percent(loyal_share) if loyal_share is not None else "—")
    k[3].metric("İş seyahati", percent(business_share) if business_share is not None else "—")

    left, right = st.columns([1, 1.25])
    with left:
        st.markdown('<div class="panel-title">Memnuniyet dağılımı</div>', unsafe_allow_html=True)
        counts = df["_memnuniyet"].value_counts().rename_axis("Memnuniyet").reset_index(name="Yolcu")
        pie = px.pie(counts, names="Memnuniyet", values="Yolcu", hole=.68, color="Memnuniyet", color_discrete_map=SAT_COLORS)
        pie.update_traces(textinfo="percent", textfont_size=14)
        st.plotly_chart(chart_layout(pie, 310), use_container_width=True)
    with right:
        class_col = find_col(df, "class")
        st.markdown('<div class="panel-title">Uçuş sınıfına göre memnuniyet</div>', unsafe_allow_html=True)
        if class_col:
            class_mix = df.groupby([class_col, "_memnuniyet"]).size().reset_index(name="Yolcu")
            class_mix["Pay"] = class_mix["Yolcu"] / class_mix.groupby(class_col)["Yolcu"].transform("sum") * 100
            class_fig = px.bar(class_mix, x="Pay", y=class_col, color="_memnuniyet", orientation="h", barmode="stack",
                               color_discrete_map=SAT_COLORS, labels={"Pay": "Yolcuların payı (%)", class_col: "", "_memnuniyet": "Memnuniyet"})
            st.plotly_chart(chart_layout(class_fig, 310), use_container_width=True)
        else:
            st.info("Uçuş sınıfı alanı bulunamadı.")

    a, b = st.columns(2)
    with a:
        if travel_col:
            travel_counts = df[travel_col].value_counts().rename_axis("Seyahat amacı").reset_index(name="Yolcu")
            fig = px.bar(travel_counts, x="Yolcu", y="Seyahat amacı", orientation="h", color="Yolcu",
                         color_continuous_scale=["#B9D1F2", BLUE], labels={"Yolcu": "Yolcu sayısı"})
            fig.update_layout(coloraxis_showscale=False)
            st.markdown('<div class="panel-title">Seyahat amacına göre yolcular</div>', unsafe_allow_html=True)
            st.plotly_chart(chart_layout(fig, 280), use_container_width=True)
    with b:
        age_col = find_col(df, "age")
        if age_col and pd.api.types.is_numeric_dtype(df[age_col]):
            age_df = df.copy()
            bins = [0, 18, 25, 35, 45, 55, 65, 120]
            labels = ["<18", "18–24", "25–34", "35–44", "45–54", "55–64", "65+"]
            age_df["Yaş grubu"] = pd.cut(age_df[age_col], bins=bins, labels=labels, right=False)
            age_rate = age_df.groupby("Yaş grubu", observed=False)["_sat"].mean().mul(100).reset_index(name="Memnuniyet")
            fig = px.bar(age_rate, x="Yaş grubu", y="Memnuniyet", color="Memnuniyet", color_continuous_scale=["#B9D1F2", TEAL], labels={"Memnuniyet": "Memnuniyet oranı (%)"})
            fig.update_layout(coloraxis_showscale=False)
            st.markdown('<div class="panel-title">Yaş grubuna göre memnuniyet</div>', unsafe_allow_html=True)
            st.plotly_chart(chart_layout(fig, 280), use_container_width=True)

with tab_metrics:
    k = st.columns(4)
    k[0].metric("Memnuniyet", percent(sat_rate))
    k[1].metric("Ort. varış gecikmesi", f"{avg_arrival:.1f} dk" if pd.notna(avg_arrival) else "—")
    k[2].metric("Ort. kalkış gecikmesi", f"{avg_departure:.1f} dk" if pd.notna(avg_departure) else "—")
    k[3].metric("Ort. uçuş mesafesi", f"{avg_distance:,.0f} mil" if pd.notna(avg_distance) else "—")

    left, right = st.columns([1, 1.35])
    with left:
        delay_col = departure_col or arrival_col
        if delay_col:
            delay_df = df[["_memnuniyet", delay_col]].copy()
            delay_df["Dakika"] = pd.to_numeric(delay_df[delay_col], errors="coerce")
            delay_df = delay_df.dropna(subset=["Dakika"])
            delay_df["Gecikme aralığı"] = pd.cut(delay_df["Dakika"], [-1, 0, 30, 60, float("inf")], labels=["Yok", "1–30 dk", "31–60 dk", "60+ dk"])
            grouped = delay_df.groupby(["Gecikme aralığı", "_memnuniyet"], observed=False).size().reset_index(name="Yolcu")
            grouped["Pay"] = grouped["Yolcu"] / grouped.groupby("Gecikme aralığı")["Yolcu"].transform("sum") * 100
            fig = px.bar(grouped, x="Gecikme aralığı", y="Pay", color="_memnuniyet", barmode="stack", color_discrete_map=SAT_COLORS,
                         labels={"Pay": "Yolcuların payı (%)", "_memnuniyet": "Memnuniyet"})
            st.markdown('<div class="panel-title">Kalkış gecikmesine göre memnuniyet</div>', unsafe_allow_html=True)
            st.plotly_chart(chart_layout(fig, 420), use_container_width=True)
    with right:
        if service_cols:
            labels = {"Inflight wifi service": "Wi-Fi", "Ease of Online booking": "Online rezervasyon", "Departure/Arrival time convenient": "Saat uygunluğu", "Food and drink": "Yiyecek ve içecek", "Online boarding": "Online biniş", "Seat comfort": "Koltuk konforu", "Inflight entertainment": "Uçuş içi eğlence", "On-board service": "Kabin hizmeti", "Leg room service": "Bacak mesafesi", "Baggage handling": "Bagaj", "Checkin service": "Check-in", "Inflight service": "Uçuş içi hizmet", "Gate location": "Kapı konumu", "Cleanliness": "Temizlik"}
            ratings = df[service_cols].mean().sort_values().rename(index=labels).reset_index()
            ratings.columns = ["Hizmet", "Ortalama puan"]
            fig = px.bar(ratings, x="Ortalama puan", y="Hizmet", orientation="h", text=ratings["Ortalama puan"].map(lambda x: f"{x:.2f}"),
                         color="Ortalama puan", color_continuous_scale=[CORAL, "#F3B56C", TEAL], labels={"Ortalama puan": "Ortalama puan (1–5)"})
            fig.update_layout(coloraxis_showscale=False, yaxis={"categoryorder": "array", "categoryarray": ratings["Hizmet"].tolist()})
            fig.update_xaxes(range=[0, 5])
            st.markdown('<div class="panel-title">Ortalama hizmet puanları</div>', unsafe_allow_html=True)
            st.plotly_chart(chart_layout(fig, 520), use_container_width=True)

with tab_overview:
    left, right = st.columns([.8, 1.2])
    with left:
        st.markdown('<div class="panel-title">Genel memnuniyetsizlik</div>', unsafe_allow_html=True)
        gauge = go.Figure(go.Indicator(mode="number+gauge", value=dissat_rate, number={"suffix": "%", "font": {"size": 42, "color": NAVY}},
            gauge={"axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": MUTED}, "bar": {"color": TEAL}, "bgcolor": PALE,
                    "steps": [{"range": [0, 50], "color": "#D9F3EE"}, {"range": [50, 100], "color": "#E5EAF0"}],
                    "threshold": {"line": {"color": CORAL, "width": 4}, "thickness": .8, "value": 50}}))
        st.plotly_chart(chart_layout(gauge, 250), use_container_width=True)
        st.caption("Referans çizgisi: %50. Daha düşük memnuniyetsizlik oranı hedeflenir.")
    with right:
        if service_cols:
            means = df[service_cols].mean().sort_values().head(5).reset_index()
            means.columns = ["Hizmet", "Ortalama puan"]
            means["Hizmet"] = means["Hizmet"].replace({"Inflight wifi service": "Wi-Fi", "Ease of Online booking": "Online rezervasyon", "Gate location": "Kapı konumu", "Food and drink": "Yiyecek ve içecek", "Cleanliness": "Temizlik"})
            fig = px.bar(means, x="Ortalama puan", y="Hizmet", orientation="h", text=means["Ortalama puan"].map(lambda x: f"{x:.2f}"),
                         color="Ortalama puan", color_continuous_scale=[CORAL, "#F3B56C", TEAL], labels={"Ortalama puan": "Ortalama puan (1–5)"})
            fig.update_layout(coloraxis_showscale=False)
            fig.update_xaxes(range=[0, 5])
            st.markdown('<div class="panel-title">En düşük puanlı hizmetler</div>', unsafe_allow_html=True)
            st.plotly_chart(chart_layout(fig, 300), use_container_width=True)

    st.markdown('<div class="panel-title">Önerilen aksiyonlar</div>', unsafe_allow_html=True)
    wifi_col = next((c for c in service_cols if c == "Inflight wifi service"), None)
    wifi_rating = pd.to_numeric(df[wifi_col], errors="coerce").mean() if wifi_col else None
    recs = [
        ("01 · Dijital deneyim", f"Wi-Fi puanı {wifi_rating:.2f}/5 seviyesinde. Bağlantı kararlılığını ve online rezervasyon akışını düzenli ölçün." if pd.notna(wifi_rating) else "Wi-Fi ve online rezervasyon deneyimini yolcu geri bildirimiyle izleyin."),
        ("02 · Segment deneyimi", "Economy ve kişisel seyahat segmentlerindeki memnuniyet farklarını izleyip, koltuk konforu ve uçuş içi hizmet iyileştirmelerini bu gruplarda önceliklendirin."),
        ("03 · Operasyon", f"Varış gecikmesi ortalama {avg_arrival:.1f} dakika. Gecikme yaşandığında bilgilendirme zamanını ve sonrasındaki memnuniyet puanını birlikte takip edin." if pd.notna(avg_arrival) else "Gecikme durumlarında yolcu bilgilendirmesini ve geri bildirimi birlikte takip edin."),
    ]
    cols = st.columns(3)
    for col, (title, copy) in zip(cols, recs):
        with col:
            st.markdown(f'<div class="insight-card"><h4>{title}</h4><p>{copy}</p></div>', unsafe_allow_html=True)

st.caption("Sonuçlar seçili filtrelere göre yeniden hesaplanır. Segment karşılaştırmaları betimseldir; tek başına nedensellik göstermez.")
