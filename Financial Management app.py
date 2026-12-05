from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
import streamlit as st

# 1. 設定手機版面友善的網頁標題與圖示
st.set_page_config(
    page_title="🐷🐷 記賬本", page_icon="🐷", layout="centered"
)

# 2. 注入「簡約奶茶風」自訂 CSS 樣式
st.markdown(
    """
<style>
/* 整體背景：護眼燕麥奶白 */
.stApp {
    background-color: #F9F6F0;
    color: #4A3B32;
}

/* 隱藏預設頂部白條並融入背景 */
header[data-testid="stHeader"] {
    background-color: rgba(249, 246, 240, 0.85);
}

/* 主標題置中與可可深棕字色 */
h1 {
    text-align: center;
    color: #4A3B32 !important;
    font-weight: 800 !important;
    letter-spacing: 1px;
    padding-bottom: 0.5rem;
}

h2, h3, h4, p, label, .stMarkdown {
    color: #4A3B32 !important;
}

/* 頂部三張金融總覽卡片（手機版並排不折行） */
.metric-row {
    display: flex;
    gap: 10px;
    justify-content: space-between;
    margin-bottom: 12px;
}
.metric-card {
    flex: 1;
    background-color: #EFE8DC;
    border: 1px solid #E2D7C5;
    border-radius: 16px;
    padding: 12px 8px;
    text-align: center;
    box-shadow: 0 3px 10px rgba(74, 59, 50, 0.05);
}
.metric-card-highlight {
    flex: 1.1;
    background-color: #8C6D53;
    border: 1px solid #7A5D45;
    border-radius: 16px;
    padding: 12px 8px;
    text-align: center;
    box-shadow: 0 4px 12px rgba(140, 109, 83, 0.2);
}
.metric-label {
    font-size: 0.78rem;
    color: #6E5849;
    margin-bottom: 4px;
    font-weight: 600;
}
.metric-value {
    font-size: 1.1rem;
    font-weight: 800;
    color: #4A3B32;
}
.metric-card-highlight .metric-label {
    color: #F5EFE6;
}
.metric-card-highlight .metric-value {
    color: #FFFFFF;
}

/* 折疊面板（新增紀錄 / 編輯紀錄）卡片化 */
div[data-testid="stExpander"] {
    background-color: #FFFDF9;
    border: 1px solid #E2D7C5 !important;
    border-radius: 18px !important;
    box-shadow: 0 4px 14px rgba(74, 59, 50, 0.04);
    overflow: hidden;
}
div[data-testid="stExpander"] summary {
    background-color: #F3ECE0;
    color: #4A3B32 !important;
    font-weight: 700 !important;
    padding: 12px 16px !important;
}

/* 輸入框與下拉選單圓角奶油風格 */
div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    background-color: #FAF7F2 !important;
    border: 1px solid #D9CCB8 !important;
    border-radius: 12px !important;
    color: #4A3B32 !important;
}

/* 類型單選按鈕（膠囊卡片化） */
div[role="radiogroup"] {
    gap: 10px;
}
div[role="radiogroup"] > label {
    background-color: #EFE8DC;
    border: 1px solid #DFD3C0;
    border-radius: 20px;
    padding: 6px 16px;
    transition: all 0.2s ease;
}

/* 主要按鈕（烤茶棕膠囊按鈕） */
button[kind="primary"] {
    background-color: #8C6D53 !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 24px !important;
    padding: 0.55rem 1.2rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.5px;
    box-shadow: 0 4px 10px rgba(140, 109, 83, 0.25) !important;
    transition: all 0.2s ease !important;
}
button[kind="primary"]:hover {
    background-color: #755841 !important;
    transform: translateY(-1px);
}

/* 次要按鈕（燕麥拿鐵膠囊按鈕） */
button[kind="secondary"] {
    background-color: #EFE8DC !important;
    color: #4A3B32 !important;
    border: 1px solid #D4C5B0 !important;
    border-radius: 24px !important;
    font-weight: 600 !important;
}
button[kind="secondary"]:hover {
    background-color: #E4D9C7 !important;
}

/* 分頁標籤（Tabs）美化 */
button[data-baseweb="tab"] {
    background-color: transparent !important;
    color: #7A6455 !important;
    font-weight: 600 !important;
    border-radius: 12px 12px 0 0 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #4A3B32 !important;
    font-weight: 800 !important;
    border-bottom-color: #8C6D53 !important;
}

/* 分隔線淡化 */
hr {
    border-color: #E6DCCB !important;
}
</style>
""",
    unsafe_allow_html=True,
)

# 3. 連接 Google Sheets
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


@st.cache_resource
def get_worksheet():
  creds_dict = dict(st.secrets["gcp_service_account"])
  creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
  client = gspread.authorize(creds)
  sheet = client.open_by_url(st.secrets["sheet_url"]).sheet1
  return sheet


def load_data():
  sheet = get_worksheet()
  records = sheet.get_all_records()
  if not records:
    return pd.DataFrame(
        columns=["試算表列號", "日期", "類型", "金額", "餘額", "備注"]
    )
  df = pd.DataFrame(records)
  df.insert(0, "試算表列號", range(2, len(df) + 2))
  df["日期"] = df["日期"].astype(str)
  df["金額"] = pd.to_numeric(df["金額"], errors="coerce").fillna(0)
  df["餘額"] = pd.to_numeric(df["餘額"], errors="coerce").fillna(0)
  df["備注"] = df["備注"].astype(str)
  return df


df = load_data()

st.title("🐷🐷 記賬本")

# 4. 總覽儀表板（奶茶風三卡片：所有時間累計）
total_income = df[df["類型"] == "收入"]["金額"].sum()
total_expense = df[df["類型"] == "支出"]["金額"].sum()
current_balance = float(df["餘額"].iloc[-1]) if not df.empty else 0.0

st.markdown(
    f"""
<div class="metric-row">
    <div class="metric-card">
        <div class="metric-label">累計總收入 (+)</div>
        <div class="metric-value" style="color: #5C8069;">${total_income:,.0f}</div>
    </div>
    <div class="metric-card">
        <div class="metric-label">累計總支出 (-)</div>
        <div class="metric-value" style="color: #B85D52;">${total_expense:,.0f}</div>
    </div>
    <div class="metric-card-highlight">
        <div class="metric-label">目前總餘額</div>
        <div class="metric-value">${current_balance:,.0f}</div>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# 5. 新增收支區塊（即時自動計算餘額 + 支援中文注音/拼音輸入）
with st.expander("➕ 新增一筆紀錄", expanded=True):
  date = st.date_input("日期", datetime.today())
  trans_type = st.radio(
      "類型", ["支出 (-)", "收入 (+)"], horizontal=True
  )

  amount = st.number_input("金額", min_value=0.0, step=10.0, format="%.0f")

  if trans_type == "收入 (+)":
    auto_balance = current_balance + amount
    clean_type = "收入"
  else:
    auto_balance = current_balance - amount
    clean_type = "支出"

  final_balance = st.number_input(
      "結算後總餘額（系統已自動計算，可直接手動修改）",
      value=float(auto_balance),
      step=10.0,
      format="%.0f",
  )

  note = st.text_input(
      "備注（支援中文注音、拼音輸入）", placeholder="例如：午餐便當、薪資入帳"
  )

  if st.button("儲存紀錄", type="primary", use_container_width=True):
    if amount <= 0:
      st.warning("請輸入大於 0 的金額！")
    else:
      sheet = get_worksheet()
