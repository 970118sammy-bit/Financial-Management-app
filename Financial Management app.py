from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
import streamlit as st

# 1. 設定手機版面友善的網頁標題與圖示
st.set_page_config(
    page_title="🐷🐷 記賬本", page_icon="🐷", layout="centered"
)

# 2. 注入「柔和奶茶風」自訂 CSS 樣式
st.markdown(
    """
<style>
/* 整體背景：護眼燕麥奶白微漸層 */
.stApp {
    background-color: #FAF6F0;
    background-image: linear-gradient(180deg, #FAF6F0 0%, #F3ECE1 100%);
    color: #4A3B32;
}

/* 隱藏預設頂部白條並融入背景 */
header[data-testid="stHeader"] {
    background-color: rgba(250, 246, 240, 0.85);
}

/* 主標題：溫潤可可深棕 */
h1 {
    text-align: center;
    color: #4A3B32 !important;
    font-weight: 800 !important;
    letter-spacing: 1.5px;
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
    margin-bottom: 14px;
}
.metric-card {
    flex: 1;
    background: linear-gradient(135deg, #EFE6D8 0%, #F6EFE4 100%);
    border: 1px solid #FFFFFF;
    border-radius: 18px;
    padding: 12px 8px;
    text-align: center;
    box-shadow: 0 4px 12px rgba(140, 109, 83, 0.08);
}
.metric-card-highlight {
    flex: 1.15;
    background: linear-gradient(135deg, #A48266 0%, #C2A385 100%);
    border: 1px solid #FFFFFF;
    border-radius: 18px;
    padding: 12px 8px;
    text-align: center;
    box-shadow: 0 6px 16px rgba(164, 130, 102, 0.25);
}
.metric-label {
    font-size: 0.78rem;
    color: #5C493E;
    margin-bottom: 4px;
    font-weight: 600;
}
.metric-value {
    font-size: 1.15rem;
    font-weight: 800;
    color: #4A3B32;
}
.metric-card-highlight .metric-label {
    color: #FFFFFF;
    opacity: 0.95;
}
.metric-card-highlight .metric-value {
    color: #FFFFFF;
}

/* 折疊面板（新增紀錄 / 編輯紀錄）奶油卡片化 */
div[data-testid="stExpander"] {
    background-color: #FFFDF9;
    border: 1px solid #E5D7C3 !important;
    border-radius: 22px !important;
    box-shadow: 0 4px 16px rgba(74, 59, 50, 0.04);
    overflow: hidden;
}
div[data-testid="stExpander"] summary {
    background: linear-gradient(90deg, #F3EAE0 0%, #EBE0D2 100%);
    color: #4A3B32 !important;
    font-weight: 700 !important;
    padding: 12px 18px !important;
}

/* 輸入框與下拉選單圓角奶茶風格 */
div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    background-color: #FAF7F2 !important;
    border: 1px solid #DECDB8 !important;
    border-radius: 14px !important;
    color: #4A3B32 !important;
}

/* 類型與付款方式膠囊按鈕 */
div[role="radiogroup"] {
    gap: 8px;
    flex-wrap: wrap;
}
div[role="radiogroup"] > label {
    background-color: #F3EAE0;
    border: 1px solid #E3D3BF;
    border-radius: 20px;
    padding: 6px 14px;
    transition: all 0.2s ease;
    color: #4A3B32 !important;
}

/* 主要按鈕（烤茶奶茶漸層膠囊按鈕） */
button[kind="primary"] {
    background: linear-gradient(90deg, #9C7A5E 0%, #B8977A 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 24px !important;
    padding: 0.6rem 1.2rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.5px;
    box-shadow: 0 4px 12px rgba(156, 122, 94, 0.28) !important;
    transition: all 0.2s ease !important;
}
button[kind="primary"]:hover {
    background: linear-gradient(90deg, #88684E 0%, #A68568 100%) !important;
    transform: translateY(-1px);
}

/* 次要按鈕（燕麥奶膠囊按鈕） */
button[kind="secondary"] {
    background-color: #F3EAE0 !important;
    color: #4A3B32 !important;
    border: 1px solid #DCCBB6 !important;
    border-radius: 24px !important;
    font-weight: 600 !important;
}
button[kind="secondary"]:hover {
    background-color: #E7DACB !important;
}

/* 分頁標籤（Tabs）美化 */
button[data-baseweb="tab"] {
    background-color: transparent !important;
    color: #826E60 !important;
    font-weight: 600 !important;
    border-radius: 12px 12px 0 0 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #6E5038 !important;
    font-weight: 800 !important;
    border-bottom-color: #A48266 !important;
}

/* 分隔線 */
hr {
    border-color: #E5D7C3 !important;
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
PAYMENT_METHODS = [
    "Line Pay",
    "街口支付",
    "iPass MONEY",
    "Line Bank（金融卡）",
    "現金",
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
  df["餘額"] = pd.to_numeric(df["餘額"], errors="coerce").fillna(0)
  df["備注"] = df["備注"].astype(str)
  if "付款類型" not in df.columns:
    df["付款類型"] = "現金"
  else:
    df["付款類型"] = df["付款類型"].replace("", "現金").astype(str)
  return df


df = load_data()

st.title("🐷🐷 記賬本")

# 4. 總覽儀表板（柔和奶茶風三卡片：所有時間累計）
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

# 5. 新增收支區塊（含付款類型選擇與即時餘額計算）
with st.expander("➕ 新增一筆紀錄", expanded=True):
  date = st.date_input("日期", datetime.today())
  trans_type = st.radio(
      "類型", ["支出 (-)", "收入 (+)"], horizontal=True
  )
  payment_method = st.radio(
      "付款類型", PAYMENT_METHODS, horizontal=True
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
      sheet.append_row([
          str(date),
          clean_type,
          float(amount),
          float(final_balance),
          note,
          payment_method,
      ])
      st.success("已成功寫入 Google 試算表！")
      st.rerun()

# 6. 三大分頁：當月明細、總明細（含自動重算的編輯與刪除）、趨勢圖表
tab_month, tab_all, tab_chart = st.tabs(
    ["📅 當月明細", "📋 總明細", "📈 趨勢圖表"]
)

# --- 分頁一：當月明細 ---
with tab_month:
  if not df.empty:
    df["月份"] = df["日期"].str.slice(0, 7)
    available_months = sorted(df["月份"].unique(), reverse=True)

    selected_month = st.selectbox("選擇要查看的月份", available_months)
    month_df = df[df["月份"] == selected_month].drop(
        columns=["月份", "試算表列號"]
    )

    m_income = month_df[month_df["類型"] == "收入"]["金額"].sum()
    m_expense = month_df[month_df["類型"] == "支出"]["金額"].sum()
    m_net = m_income - m_expense

    st.markdown(f"#### {selected_month} 收支統計")
    st.markdown(
        f"""
    <div class="metric-row">
        <div class="metric-card">
            <div class="metric-label">當月總收入 (+)</div>
            <div class="metric-value" style="color: #5C8069;">${m_income:,.0f}</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">當月總支出 (-)</div>
            <div class="metric-value" style="color: #B85D52;">${m_expense:,.0f}</div>
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    st.dataframe(month_df.iloc[::-1], use_container_width=True, hide_index=True)

    if m_net < 0:
      st.markdown(
          f"""
      <div style="background-color:#F7E6E3; border:1px solid #E5C2BC; border-radius:14px; padding:12px 16px; color:#9E473D; font-weight:700; margin-top:8px;">
          本月總金額：-${abs(m_net):,.0f}（本月支出大於收入，淨減少 ${abs(m_net):,.0f}）
      </div>
      """,
          unsafe_allow_html=True,
      )
    elif m_net > 0:
      st.markdown(
          f"""
      <div style="background-color:#E5EFE8; border:1px solid #C2D8C9; border-radius:14px; padding:12px 16px; color:#426B51; font-weight:700; margin-top:8px;">
          本月總金額：+${m_net:,.0f}（本月收入大於支出，淨增加 ${m_net:,.0f}）
      </div>
      """,
          unsafe_allow_html=True,
      )
    else:
      st.markdown(
          """
      <div style="background-color:#EFE8DC; border:1px solid #DFD3C0; border-radius:14px; padding:12px 16px; color:#5C4A3E; font-weight:700; margin-top:8px;">
          本月總金額：$0（本月收支剛好打平）
      </div>
      """,
          unsafe_allow_html=True,
      )
  else:
    st.info("目前還沒有記帳紀錄，新增第一筆後就會自動建立當月統計！")

# --- 分頁二：總明細（含自動計算餘額的編輯與刪除功能） ---
with tab_all:
  if not df.empty:
    display_all_df = df.drop(columns=["月份", "試算表列號"], errors="ignore")
    st.dataframe(
        display_all_df.iloc[::-1], use_container_width=True, hide_index=True
    )

    st.divider()
    with st.expander("✏️ 編輯 / 🗑️ 刪除歷史紀錄", expanded=False):
      reversed_df = df.iloc[::-1]
      row_options = {
          row[
              "試算表列號"
          ]: f"第{row['試算表列號']}列 | {row['日期']} | {row['付款類型']} | {row['類型']} ${row['金額']:,.0f} | {row['備注']}"
          for _, row in reversed_df.iterrows()
      }

      selected_row_num = st.selectbox(
          "選擇要編輯或刪除的紀錄",
          options=list(row_options.keys()),
          format_func=lambda x: row_options[x],
      )

      target_idx = df.index[df["試算表列號"] == selected_row_num][0]
      target_row = df.loc[target_idx]
      prev_balance = (
          float(df.loc[target_idx - 1, "餘額"]) if target_idx > 0 else 0.0
      )

      try:
        default_date = datetime.strptime(
            target_row["日期"][:10], "%Y-%m-%d"
        ).date()
      except ValueError:
        default_date = datetime.today().date()

      edit_date = st.date_input(
          "修改日期", value=default_date, key=f"ed_date_{selected_row_num}"
      )
      edit_type = st.radio(
          "修改類型",
          ["支出", "收入"],
          index=0 if target_row["類型"] == "支出" else 1,
          horizontal=True,
          key=f"ed_type_{selected_row_num}",
      )

      current_pm = target_row["付款類型"]
      pm_index = (
          PAYMENT_METHODS.index(current_pm)
          if current_pm in PAYMENT_METHODS
          else len(PAYMENT_METHODS) - 1
      )
      edit_payment = st.radio(
          "修改付款類型",
          PAYMENT_METHODS,
          index=pm_index,
          horizontal=True,
          key=f"ed_pm_{selected_row_num}",
      )

      edit_amount = st.number_input(
          "修改金額",
          min_value=0.0,
          value=float(target_row["金額"]),
          step=10.0,
          format="%.0f",
          key=f"ed_amt_{selected_row_num}",
      )

      auto_edit_balance = (
          prev_balance + edit_amount
          if edit_type == "收入"
          else prev_balance - edit_amount
      )

      edit_balance = st.number_input(
          "修改該筆結算後餘額（已依修改金額自動重算，仍可手動調整）",
          value=float(auto_edit_balance),
          step=10.0,
          format="%.0f",
          key=f"ed_bal_{selected_row_num}_{edit_type}_{edit_amount}",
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
                  edit_type,
                  float(edit_amount),
                  float(edit_balance),
                  edit_note,
                  edit_payment,
              ]],
          )
          st.success("已成功更新該筆紀錄！")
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

      st.markdown("---")
      if st.button(
          "🔄 一鍵順延重算所有紀錄餘額（修改或刪除舊帳後點此同步）",
          use_container_width=True,
      ):
        sheet = get_worksheet()
        running_bal = 0.0
        updated_balances = []
        for _, r in df.iterrows():
          if r["類型"] == "收入":
            running_bal += float(r["金額"])
          else:
            running_bal -= float(r["金額"])
          updated_balances.append([running_bal])
        sheet.update(f"D2:D{len(df) + 1}", updated_balances)
        st.success("已從第一筆到最後一筆全部重新計算並同步餘額！")
        st.rerun()
  else:
    st.info("目前沒有任何紀錄。")

# --- 分頁三：餘額與收支趨勢 ---
with tab_chart:
  if not df.empty:
    st.subheader("總餘額變化走勢")
    st.line_chart(df["餘額"], color="#9C7A5E")

    st.subheader("各付款方式支出統計")
    expense_df = df[df["類型"] == "支出"]
    if not expense_df.empty:
      pm_sum = expense_df.groupby("付款類型")["金額"].sum()
      st.bar_chart(pm_sum, color="#C86D61")
    else:
      st.info("目前還沒有支出紀錄。")

    st.subheader("累計總收入 vs 累計總支出")
    type_sum = df.groupby("類型")["金額"].sum()
    st.bar_chart(type_sum, color="#B8977A")
  else:
    st.info("目前還沒有紀錄，新增一筆來看看走勢圖吧！")
