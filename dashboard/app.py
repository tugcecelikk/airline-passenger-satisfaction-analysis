from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Airline Satisfaction", page_icon="✈️", layout="wide")

NAVY = "#10243A"
BLUE = "#2864DC"
TEAL = "#14B8A6"
MUTED = "#6B7A90"

st.markdown(
    """
    <style>
      .stApp { background: #F4F7FB; color: #10243A; }
      [data-testid="stSidebar"] { background: #10243A; }
      [data-testid="stSidebar"] * { color: #F4F7FB; }
      .hero { padding: 1.5rem 1.8rem; border-radius: 20px; color: white;
        background: linear-gradient(115deg,#10243A,#174B75 62%,#2864DC);
        margin-bottom: 1.2rem; }
      .hero h1 { margin: 0; font-size: 2rem; }
      .hero p { margin: .45rem 0 0; color: #D9E8FA; }
      div[data-testid="stMetric"] { background:#FFFFFF; padding:1rem 1.1rem;
        border:1px solid #E4EAF2; border-radius:16px; }
      div[data-testid="stMetricLabel"] { color:#6B7A90; }
      .section-title { font-size:1.15rem; font-weight:700; color:#10243A; margin:.5rem 0; }
    </style>
    """,
    unsafe_allow_html=True,
)

ALIASES = {
    "satisfaction": ["satisfaction", "Satisfaction"],
    "class": ["Class", "class"],
    "travel": ["Type of Travel", "type_of_travel", "Type_of_Travel"],
    "customer": ["Customer Type", "customer_type", "Customer_Type"],
    "age": ["Age", "age"],
    "distance": ["Flight Distance", "flight_distance", "Flight_Distance"],
    "departure_delay": ["Departure Delay in Minutes", "departure_delay_in_minutes"],
    "arrival_delay": ["Arrival Delay in Minutes", "arrival_delay_in_minutes"],
    "gender": ["Gender", "gender"],
}
SERVICE_COLUMNS = [
    "Inflight wifi service", "Departure/Arrival time convenient", "Ease of Online booking",
    "Gate location", "Food and drink", "Online boarding", "Seat comfort",
    "Inflight entertainment", "On-board service", "Leg room service",
    "Baggage handling", "Checkin service", "Inflight service", "Cleanliness",
]


def find_column(frame, key):
    for name in ALIASES[key]:
        if name in frame.columns:
            return name
    return None


@st.cache_data(show_spinner=False)
def read_csv(uploaded_bytes):
    import io
    return pd.read_csv(io.BytesIO(uploaded_bytes))


def satisfaction_flag(value):
    value = str(value).strip().lower()
    return value == "satisfied" or value in {"1", "true", "yes"}


st.markdown(
    '<div class="hero"><h1>✈️ Yolcu Memnuniyeti</h1>'
    '<p>Hizmet deneyimini, yolcu segmentlerini ve operasyonel performansı keşfedin.</p></div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("## ✈️ Kontrol Paneli")
    st.caption("Analiz etmek istediğiniz veri setini seçin.")
    upload = st.file_uploader("CSV dosyası yükle", type=["csv"])
    if upload:
        raw = read_csv(upload.getvalue())
        st.success(f"{len(raw):,} satır yüklendi")
    else:
        default_path = Path(__file__).resolve().parent.parent / "data" / "raw" / "train.csv"
        if default_path.exists():
            raw = pd.read_csv(default_path)
            st.caption("Varsayılan: data/raw/train.csv")
        else:
            st.info("Başlamak için train.csv dosyasını yükleyin.")
            st.markdown("CSV, Kaggle Airline Passenger Satisfaction veri setiyle aynı sütunları içermelidir.")
            st.stop()

satisfaction_col = find_column(raw, "satisfaction")
if satisfaction_col is None:
    st.error("Memnuniyet sütunu bulunamadı. 'satisfaction' veya 'Satisfaction' sütunu gerekli.")
    st.stop()

df = raw.copy()
df["_satisfied"] = df[satisfaction_col].map(satisfaction_flag)
df["_satisfaction_label"] = df["_satisfied"].map({True: "Memnun", False: "Memnun değil"})

with st.sidebar:
    st.markdown("---")
    filter_fields = [("class", "Uçuş sınıfı"), ("travel", "Seyahat amacı"),
                     ("customer", "Müşteri tipi"), ("gender", "Cinsiyet")]
    for key, label in filter_fields:
        col = find_column(df, key)
        if col:
            values = sorted(df[col].dropna().astype(str).unique())
            chosen = st.multiselect(label, values, default=values, key=f"filter_{key}")
            df = df[df[col].astype(str).isin(chosen)]
    age_col = find_column(df, "age")
    if age_col and not df.empty and pd.api.types.is_numeric_dtype(df[age_col]):
        low, high = int(df[age_col].min()), int(df[age_col].max())
        age_range = st.slider("Yaş aralığı", low, high, (low, high))
        df = df[df[age_col].between(*age_range)]

if df.empty:
    st.warning("Bu filtrelerle eşleşen yolcu bulunamadı.")
    st.stop()

satisfaction_rate = df["_satisfied"].mean() * 100
avg_delay_col = find_column(df, "arrival_delay")
if avg_delay_col:
    delay = pd.to_numeric(df[avg_delay_col], errors="coerce")
    avg_delay = delay.mean()
else:
    avg_delay = None
distance_col = find_column(df, "distance")
avg_distance = pd.to_numeric(df[distance_col], errors="coerce").mean() if distance_col else None

m1, m2, m3, m4 = st.columns(4)
m1.metric("Yolcu sayısı", f"{len(df):,}")
m2.metric("Memnuniyet oranı", f"%{satisfaction_rate:.1f}")
m3.metric("Ort. varış gecikmesi", f"{avg_delay:.1f} dk" if pd.notna(avg_delay) else "—")
m4.metric("Ort. uçuş mesafesi", f"{avg_distance:,.0f} mil" if pd.notna(avg_distance) else "—")

st.markdown("")
left, right = st.columns([1.08, 1])
with left:
    st.markdown('<div class="section-title">Memnuniyet dağılımı</div>', unsafe_allow_html=True)
    counts = df["_satisfaction_label"].value_counts().rename_axis("Memnuniyet").reset_index(name="Yolcu")
    fig = px.pie(counts, names="Memnuniyet", values="Yolcu", hole=.68,
                 color="Memnuniyet", color_discrete_map={"Memnun": TEAL, "Memnun değil": BLUE})
    fig.update_traces(textinfo="percent", textfont_size=14)
    fig.update_layout(margin=dict(t=10,b=10,l=10,r=10), legend_title_text="", height=330,
                      paper_bgcolor="rgba(0,0,0,0)", font_color=NAVY)
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.markdown('<div class="section-title">Segmentlere göre memnuniyet</div>', unsafe_allow_html=True)
    segment_key = st.selectbox("Segment", ["Uçuş sınıfı", "Seyahat amacı", "Müşteri tipi"])
    key_map = {"Uçuş sınıfı": "class", "Seyahat amacı": "travel", "Müşteri tipi": "customer"}
    segment_col = find_column(df, key_map[segment_key])
    if segment_col:
        by_segment = (df.groupby(segment_col, dropna=False)["_satisfied"].mean()
                      .mul(100).reset_index(name="Memnuniyet oranı")
                      .sort_values("Memnuniyet oranı"))
        fig = px.bar(by_segment, x="Memnuniyet oranı", y=segment_col, orientation="h",
                     text=by_segment["Memnuniyet oranı"].map(lambda n: f"%{n:.1f}"),
                     color="Memnuniyet oranı", color_continuous_scale=["#A8C5F0", BLUE])
        fig.update_layout(margin=dict(t=10,b=10,l=10,r=10), height=330,
                          coloraxis_showscale=False, xaxis_title="Memnuniyet oranı (%)",
                          yaxis_title="", paper_bgcolor="rgba(0,0,0,0)", font_color=NAVY)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info(f"'{segment_key}' alanı veri setinde bulunamadı.")

st.markdown('<div class="section-title">Gecikme ve memnuniyet ilişkisi</div>', unsafe_allow_html=True)
delay_cols = [c for c in [find_column(df, "departure_delay"), find_column(df, "arrival_delay")] if c]
if delay_cols:
    delay_data = df[["_satisfaction_label"] + delay_cols].melt(
        id_vars="_satisfaction_label", var_name="Gecikme türü", value_name="Dakika"
    )
    delay_data["Dakika"] = pd.to_numeric(delay_data["Dakika"], errors="coerce")
    delay_data = delay_data.dropna(subset=["Dakika"])
    if len(delay_data) > 12000:
        delay_data = delay_data.sample(12000, random_state=42)
    delay_data["Gecikme türü"] = delay_data["Gecikme türü"].replace({
        find_column(df, "departure_delay"): "Kalkış", find_column(df, "arrival_delay"): "Varış"
    })
    fig = px.box(delay_data, x="Gecikme türü", y="Dakika", color="_satisfaction_label",
                 color_discrete_map={"Memnun": TEAL, "Memnun değil": BLUE},
                 labels={"_satisfaction_label": "Memnuniyet"})
    fig.update_layout(margin=dict(t=10,b=10,l=10,r=10), height=350,
                      paper_bgcolor="rgba(0,0,0,0)", font_color=NAVY, legend_title_text="")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Gecikme sütunları bulunamadı.")

available_services = [column for column in SERVICE_COLUMNS if column in df.columns]
if available_services:
    st.markdown('<div class="section-title">Hizmet puanları</div>', unsafe_allow_html=True)
    service_means = df.groupby("_satisfaction_label")[available_services].mean().T.reset_index()
    service_means = service_means.rename(columns={"index": "Hizmet"})
    service_means["Hizmet"] = service_means["Hizmet"].str.replace(r"([a-z])([A-Z])", r"\1 \2", regex=True)
    melted = service_means.melt(id_vars="Hizmet", var_name="Memnuniyet", value_name="Ortalama puan")
    fig = px.bar(melted, x="Ortalama puan", y="Hizmet", color="Memnuniyet",
                 barmode="group", orientation="h",
                 color_discrete_map={"Memnun": TEAL, "Memnun değil": BLUE})
    fig.update_layout(margin=dict(t=10,b=10,l=10,r=10), height=500,
                      xaxis=dict(range=[0,5]), paper_bgcolor="rgba(0,0,0,0)",
                      font_color=NAVY, legend_title_text="")
    st.plotly_chart(fig, use_container_width=True)

with st.expander("Filtrelenmiş veriyi görüntüle"):
    st.dataframe(df.drop(columns=["_satisfied", "_satisfaction_label"]), use_container_width=True, height=300)

st.caption("Kaynak veri: Airline Passenger Satisfaction anket verisi. Sonuçlar seçili filtrelere göre anlık hesaplanır.")

