from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
import streamlit as st

# 1. 設定手機版面友善的網頁標題與圖示
st.set_page_config(
    page_title="宏仔記賬本", page_icon="🌊", layout="centered"
)

# 2. 注入「陽光水藍＋溫柔細沙風」自訂 CSS 樣式（明亮不暗沉）
st.markdown(
    """
<style>
/* 整體背景：暖陽細沙白與輕浪淡藍微漸層 */
.stApp {
    background-color: #FAF8F5;
    background-image: linear-gradient(180deg, #FAF8F5 0%, #F0F6F7 100%);
    color: #3E2D23;
}

/* 隱藏預設頂部白條並融入背景 */
header[data-testid="stHeader"] {
    background-color: rgba(250, 248, 245, 0.85);
}

/* 主標題：溫潤可可深棕 */
h1 {
    text-align: center;
    color: #3E2D23 !important;
    font-weight: 800 !important;
    letter-spacing: 1.5px;
    padding-bottom: 0.5rem;
}

h2, h3, h4, p, label, .stMarkdown {
    color: #3E2D23 !important;
}

/* 頂部總覽卡片（明亮透亮水藍卡片） */
.metric-row {
    display: flex;
    gap: 12px;
    justify-content: space-between;
    margin-bottom: 14px;
}
.metric-card {
    flex: 1;
    background: linear-gradient(135deg, #D8F1F8 0%, #E8F6FA 100%);
    border: 1px solid #FFFFFF;
    border-radius: 20px;
    padding: 14px 10px;
    text-align: center;
    box-shadow: 0 4px 14px rgba(66, 179, 206, 0.12);
}
.metric-card-highlight {
    flex: 1.15;
    background: linear-gradient(135deg, #42B3CE 0%, #63C2DE 100%);
    border: 1px solid #FFFFFF;
    border-radius: 20px;
    padding: 14px 10px;
    text-align: center;
    box-shadow: 0 6px 16px rgba(66, 179, 206, 0.25);
}
.metric-label {
    font-size: 0.82rem;
    color: #3E2D23;
    margin-bottom: 4px;
    font-weight: 600;
    opacity: 0.85;
}
.metric-value {
    font-size: 1.25rem;
    font-weight: 800;
    color: #2B4C59;
}
.metric-card-highlight .metric-label {
    color: #FFFFFF;
    opacity: 0.95;
}
.metric-card-highlight .metric-value {
    color: #FFFFFF;
}

/* 折疊面板（新增紀錄 / 編輯紀錄）溫柔細沙卡片化 */
div[data-testid="stExpander"] {
    background-color: #FFFFFF;
    border: 1px solid #EADCC9 !important;
    border-radius: 22px !important;
    box-shadow: 0 4px 16px rgba(62, 45, 35, 0.04);
    overflow: hidden;
}
div[data-testid="stExpander"] summary {
    background: linear-gradient(90deg, #F5EFE6 0%, #EFE6D8 100%);
    color: #3E2D23 !important;
    font-weight: 700 !important;
    padding: 12px 18px !important;
}

/* 輸入框與下拉選單圓角細沙風格 */
div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    background-color: #FAF8F5 !important;
    border: 1px solid #E2D5C3 !important;
    border-radius: 14px !important;
    color: #3E2D23 !important;
}

/* 付款方式膠囊按鈕 */
div[role="radiogroup"] {
    gap: 8px;
    flex-wrap: wrap;
}
div[role="radiogroup"] > label {
    background-color: #F5EFE6;
    border: 1px solid #E6D8C5;
    border-radius: 20px;
    padding: 6px 14px;
    transition: all 0.2s ease;
    color: #3E2D23 !important;
}

/* 主要按鈕（微風海洋藍膠囊按鈕） */
button[kind="primary"] {
    background: linear-gradient(90deg, #42B3CE 0%, #63C2DE 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 24px !important;
    padding: 0.6rem 1.2rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.5px;
    box-shadow: 0 4px 12px rgba(66, 179, 206, 0.3) !important;
    transition: all 0.2s ease !important;
}
button[kind="primary"]:hover {
    background: linear-gradient(90deg, #359FB8 0%, #52B4D1 100%) !important;
    transform: translateY(-1px);
}

/* 次要按鈕（溫柔細沙膠囊按鈕） */
button[kind="secondary"] {
    background-color: #F5EFE6 !important;
    color: #3E2D23 !important;
    border: 1px solid #DFD1BE !important;
    border-radius: 24px !important;
    font-weight: 600 !important;
}
button[kind="secondary"]:hover {
    background-color: #EADCC9 !important;
}

/* 分頁標籤（Tabs）美化 */
button[data-baseweb="tab"] {
    background-color: transparent !important;
    color: #7A6A5E !important;
    font-weight: 600 !important;
    border-radius: 12px 12px 0 0 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #2B7A8E !important;
    font-weight: 800 !important;
    border-bottom-color: #42B3CE !important;
}

/* 分隔線 */
hr {
    border-color: #EADCC9 !important;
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
PAYMENT_METHODS = ["Line Pay", "街口支付", "iPass MONEY", "現金"]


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
        columns=[
            "試算表列號",
            "日期",
            "類型",
            "金額",
            "餘額",
            "備注",
            "付款類型",
        ]
    )
  df = pd.DataFrame(records)
  df.insert(0, "試算表列號", range(2, len(df) + 2))
  df["日期"] = df["日期"].astype(str)
  df["金額"] = pd.to_numeric(df["金額"], errors="coerce").fillna(0)
  df["備注"] = df["備注"].astype(str)
  if "付款類型" not in df.columns:
    df["付款類型"] = "現金"
  else:
    df["付款類型"] = df["付款類型"].replace("", "現金").astype(str)
  return df


df = load_data()
# 只篩選並統計支出紀錄（若有舊的收入紀錄自動忽略）
expense_df = (
    df[df["類型"] == "支出"].copy() if "類型" in df.columns else df.copy()
)

st.title("宏仔記賬本")

# 4. 總覽儀表板（純支出統計：本月總支出 & 累計總支出）
current_ym = datetime.today().strftime("%Y-%m")
this_month_expense = (
    expense_df[expense_df["日期"].str.startswith(current_ym)]["金額"].sum()
    if not expense_df.empty
    else 0.0
)
total_expense = expense_df["金額"].sum() if not expense_df.empty else 0.0

st.markdown(
    f"""
<div class="metric-row">
    <div class="metric-card-highlight">
        <div class="metric-label">本月總支出 ({current_ym})</div>
        <div class="metric-value">${this_month_expense:,.0f}</div>
    </div>
    <div class="metric-card">
        <div class="metric-label">累計總支出</div>
        <div class="metric-value">${total_expense:,.0f}</div>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# 5. 新增支出區塊（純支出模式，移除收入與餘額）
with st.expander("➕ 新增一筆支出", expanded=True):
  date = st.date_input("日期", datetime.today())
  payment_method = st.radio(
      "付款類型", PAYMENT_METHODS, horizontal=True
  )
  amount = st.number_input("支出金額", min_value=0.0, step=10.0, format="%.0f")
  note = st.text_input(
      "備注（支援中文注音、拼音輸入）", placeholder="例如：午餐便當、飲料、交通"
  )

  if st.button("儲存支出紀錄", type="primary", use_container_width=True):
    if amount <= 0:
      st.warning("請輸入大於 0 的金額！")
    else:
      sheet = get_worksheet()
      # 維持寫入 A~F 欄相容原本試算表（類型固定為「支出」、餘額補 0）
      sheet.append_row([
          str(date),
          "支出",
          float(amount),
          0.0,
          note,
          payment_method,
      ])
      st.success("已成功儲存支出紀錄！")
      st.rerun()

# 6. 三大分頁：當月明細、總明細（含編輯與刪除）、支出統計圖表
tab_month, tab_all, tab_chart = st.tabs(
    ["📅 當月明細", "📋 總明細", "📊 支出統計"]
)

# 整理畫面顯示用的乾淨欄位（不顯示多餘的「類型」與「餘額」欄）
DISPLAY_COLS = ["日期", "付款類型", "金額", "備注"]

# --- 分頁一：當月明細 ---
with tab_month:
  if not expense_df.empty:
    expense_df["月份"] = expense_df["日期"].str.slice(0, 7)
    available_months = sorted(expense_df["月份"].unique(), reverse=True)

    selected_month = st.selectbox("選擇要查看的月份", available_months)
    month_df = expense_df[expense_df["月份"] == selected_month]
    m_expense = month_df["金額"].sum()

    st.dataframe(
        month_df[DISPLAY_COLS].iloc[::-1],
        use_container_width=True,
        hide_index=True,
    )

    # 陽光水藍與細沙色提示框顯示本月總花費
    st.markdown(
        f"""
    <div style="background: linear-gradient(90deg, #E8F6FA 0%, #F5EFE6 100%); border: 1px solid #D3EBF2; border-radius: 16px; padding: 14px 18px; color: #2B4C59; font-weight: 700; margin-top: 8px; text-align: center;">
        {selected_month} 本月支出總金額：<span style="font-size: 1.15rem; color: #2B7A8E;">${m_expense:,.0f}</span>
    </div>
    """,
        unsafe_allow_html=True,
    )
  else:
    st.info("目前還沒有支出紀錄，新增第一筆後就會自動建立當月統計！")

# --- 分頁二：總明細（含編輯與刪除功能） ---
with tab_all:
  if not expense_df.empty:
    st.dataframe(
        expense_df[DISPLAY_COLS].iloc[::-1],
        use_container_width=True,
        hide_index=True,
    )

    st.divider()
    with st.expander("✏️ 編輯 / 🗑️ 刪除歷史紀錄", expanded=False):
      reversed_df = expense_df.iloc[::-1]
      row_options = {
          row[
              "試算表列號"
          ]: f"第{row['試算表列號']}列 | {row['日期']} | {row['付款類型']} | ${row['金額']:,.0f} | {row['備注']}"
          for _, row in reversed_df.iterrows()
      }

      selected_row_num = st.selectbox(
          "選擇要編輯或刪除的紀錄",
          options=list(row_options.keys()),
          format_func=lambda x: row_options[x],
      )

      target_row = expense_df[
          expense_df["試算表列號"] == selected_row_num
      ].iloc[0]

      try:
        default_date = datetime.strptime(
            target_row["日期"][:10], "%Y-%m-%d"
        ).date()
      except ValueError:
        default_date = datetime.today().date()

      edit_date = st.date_input(
          "修改日期", value=default_date, key=f"ed_date_{selected_row_num}"
      )

      current_pm = target_row["付款類型"]
      pm_index = (
          PAYMENT_METHODS.index(current_pm)
          if current_pm in PAYMENT_METHODS
          else 3
      )
      edit_payment = st.radio(
          "修改付款類型",
          PAYMENT_METHODS,
          index=pm_index,
          horizontal=True,
          key=f"ed_pm_{selected_row_num}",
      )

      edit_amount = st.number_input(
          "修改支出金額",
          min_value=0.0,
          value=float(target_row["金額"]),
          step=10.0,
          format="%.0f",
          key=f"ed_amt_{selected_row_num}",
      )

      edit_note = st.text_input(
          "修改備注",
          value=str(target_row["備注"]),
          key=f"ed_note_{selected_row_num}",
      )

      btn_col1, btn_col2 = st.columns(2)
      with btn_col1:
        if st.button(
            "💾 儲存修改",
            type="primary",
            use_container_width=True,
            key=f"save_{selected_row_num}",
        ):
          sheet = get_worksheet()
          sheet.update(
              f"A{selected_row_num}:F{selected_row_num}",
              [[
                  str(edit_date),
                  "支出",
                  float(edit_amount),
                  0.0,
                  edit_note,
                  edit_payment,
              ]],
          )
          st.success("已成功更新該筆支出紀錄！")
          st.rerun()

      with btn_col2:
        if st.button(
            "🗑️ 刪除此筆紀錄",
            use_container_width=True,
            key=f"del_{selected_row_num}",
        ):
          sheet = get_worksheet()
          sheet.delete_rows(int(selected_row_num))
          st.success("已從 Google 試算表刪除此筆紀錄！")
          st.rerun()
  else:
    st.info("目前沒有任何支出紀錄。")

# --- 分頁三：支出統計圖表 ---
with tab_chart:
  if not expense_df.empty:
    st.subheader("各付款方式支出統計")
    pm_sum = expense_df.groupby("付款類型")["金額"].sum()
    st.bar_chart(pm_sum, color="#63C2DE")

    st.subheader("每日支出趨勢")
    daily_sum = expense_df.groupby("日期")["金額"].sum()
    st.line_chart(daily_sum, color="#42B3CE")
  else:
    st.info("目前還沒有支出紀錄，新增一筆來看看統計圖表吧！") 
