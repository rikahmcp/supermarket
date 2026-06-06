import streamlit as st
import streamlit_authenticator as stauth
import pandas as pd
import plotly.express as px
import yaml
from yaml.loader import SafeLoader

st.set_page_config(
    page_title="超市銷售儀表板",
    page_icon="🛒",
    layout="wide",
)

# ── 讀取帳密設定 ──────────────────────────────────────────────────────────────
def load_config():
    if "credentials" in st.secrets:
        usernames = {}
        for uname, data in st.secrets["credentials"]["usernames"].items():
            usernames[uname] = {"name": data["name"], "password": data["password"]}
        return {
            "credentials": {"usernames": usernames},
            "cookie": {
                "expiry_days": st.secrets["cookie"]["expiry_days"],
                "key": st.secrets["cookie"]["key"],
                "name": st.secrets["cookie"]["name"],
            },
        }
    with open("config.yaml") as f:
        return yaml.load(f, Loader=SafeLoader)


config = load_config()

authenticator = stauth.Authenticate(
    config["credentials"],
    config["cookie"]["name"],
    config["cookie"]["key"],
    config["cookie"]["expiry_days"],
)

# ── 登入畫面 ──────────────────────────────────────────────────────────────────
try:
    authenticator.login()
except Exception as e:
    st.error(e)

status = st.session_state.get("authentication_status")

if status is False:
    st.error("❌ 帳號或密碼錯誤，請重試")
    st.stop()
elif status is None:
    st.info("請輸入帳號與密碼以繼續")
    st.stop()

# ── 登入後：側邊欄 ────────────────────────────────────────────────────────────
with st.sidebar:
    st.write(f"👤 **{st.session_state['name']}**")
    authenticator.logout("登出")
    st.divider()
    st.header("篩選條件")


# ── 載入資料 ──────────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv("supermarket_sales.csv")
    df["Date"] = pd.to_datetime(df["Date"])
    return df


df = load_data()

# ── 側邊欄篩選器 ──────────────────────────────────────────────────────────────
with st.sidebar:
    branch_opts = sorted(df["Branch"].unique())
    selected_branch = st.multiselect("分店", options=branch_opts, default=branch_opts)

    product_opts = sorted(df["Product line"].unique())
    selected_product = st.multiselect("商品類別", options=product_opts, default=product_opts)

    min_date = df["Date"].min().date()
    max_date = df["Date"].max().date()
    date_range = st.date_input("日期範圍", value=[min_date, max_date])

# date_input 可能回傳單一值（使用者只選一天），需防守
if len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date = end_date = date_range[0]

# ── 套用篩選 ──────────────────────────────────────────────────────────────────
filtered = df[
    df["Branch"].isin(selected_branch)
    & df["Product line"].isin(selected_product)
    & (df["Date"].dt.date >= start_date)
    & (df["Date"].dt.date <= end_date)
]

# ── 標題 ──────────────────────────────────────────────────────────────────────
st.title("🛒 超市銷售儀表板")
st.caption(f"資料範圍：{min_date} ～ {max_date}　｜　目前篩選：**{len(filtered):,}** 筆訂單")
st.divider()

if filtered.empty:
    st.warning("目前篩選條件下沒有資料，請調整篩選範圍。")
    st.stop()

# ── KPI 卡片 ──────────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
k1.metric("💰 總銷售額", f"${filtered['Total'].sum():,.0f}")
k2.metric("📦 總訂單數", f"{len(filtered):,}")
k3.metric("⭐ 平均評分", f"{filtered['Rating'].mean():.2f}")
k4.metric("📈 總毛利", f"${filtered['gross income'].sum():,.0f}")

st.divider()

# ── 第一排圖表 ────────────────────────────────────────────────────────────────
c1, c2 = st.columns(2)

with c1:
    st.subheader("各分店銷售額")
    branch_sales = filtered.groupby("Branch")["Total"].sum().reset_index()
    fig = px.bar(
        branch_sales, x="Branch", y="Total", color="Branch",
        labels={"Total": "銷售額 ($)", "Branch": "分店"},
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

with c2:
    st.subheader("商品類別銷售分布")
    product_sales = filtered.groupby("Product line")["Total"].sum().reset_index()
    fig = px.pie(
        product_sales, names="Product line", values="Total",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(fig, use_container_width=True)

# ── 每日趨勢（全寬） ──────────────────────────────────────────────────────────
st.subheader("每日銷售趨勢")
daily = filtered.groupby("Date")["Total"].sum().reset_index()
fig = px.line(
    daily, x="Date", y="Total",
    labels={"Total": "銷售額 ($)", "Date": "日期"},
    color_discrete_sequence=["#636EFA"],
)
fig.update_traces(mode="lines+markers", marker_size=5)
fig.update_layout(hovermode="x unified")
st.plotly_chart(fig, use_container_width=True)

# ── 第三排圖表 ────────────────────────────────────────────────────────────────
c3, c4 = st.columns(2)

with c3:
    st.subheader("支付方式分布")
    payment = filtered.groupby("Payment")["Total"].sum().reset_index()
    fig = px.pie(
        payment, names="Payment", values="Total",
        color_discrete_sequence=px.colors.qualitative.Pastel,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(fig, use_container_width=True)

with c4:
    st.subheader("會員 vs 一般客戶")
    ctype = filtered.groupby("Customer type")["Total"].sum().reset_index()
    fig = px.bar(
        ctype, x="Customer type", y="Total", color="Customer type",
        labels={"Total": "銷售額 ($)", "Customer type": "客戶類型"},
        color_discrete_sequence=px.colors.qualitative.Pastel,
    )
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

# ── 評分分布（全寬） ──────────────────────────────────────────────────────────
st.subheader("客戶評分分布")
fig = px.histogram(
    filtered, x="Rating", nbins=20,
    labels={"Rating": "評分", "count": "筆數"},
    color_discrete_sequence=["#00CC96"],
)
fig.update_layout(bargap=0.1)
st.plotly_chart(fig, use_container_width=True)
