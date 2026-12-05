from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
import streamlit as st

# 1. 設定手機版面友善的網頁標題與寬度
st.set_page_config(
    page_title="我的隨身理財本", page_icon="💰", layout="centered"
)

# 2. 連接 Google Sheets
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
    return pd.DataFrame(columns=["日期", "類型", "金額", "餘額", "備注"])
  df = pd.DataFrame(records)
  df["金額"] = pd.to_numeric(df["金額"], errors="coerce").fillna(0)
  df["餘額"] = pd.to_numeric(df["餘額"], errors="coerce").fillna(0)
  return df


df = load_data()

st.title("💰 隨身理財記帳本")

# 3. 計算總收入、總支出，並以「最後一筆紀錄的餘額」作為目前總餘額（保留手動修改的結果）
total_income = df[df["類型"] == "收入"]["金額"].sum()
total_expense = df[df["類型"] == "支出"]["金額"].sum()
current_balance = float(df["餘額"].iloc[-1]) if not df.empty else 0.0

col1, col2, col3 = st.columns(3)
col1.metric("總收入 (+)", f"${total_income:,.0f}")
col2.metric("總支出 (-)", f"${total_expense:,.0f}")
col3.metric("目前總餘額", f"${current_balance:,.0f}")

st.divider()

# 4. 新增收支區塊（不使用 st.form，確保即時自動計算餘額，且手機注音/拼音選字按 Enter 不會誤觸送出）
with st.expander("➕ 新增一筆紀錄", expanded=True):
  date = st.date_input("日期", datetime.today())
  trans_type = st.radio(
      "類型", ["支出 (-)", "收入 (+)"], horizontal=True
  )

  # 輸入金額
  amount = st.number_input("金額", min_value=0.0, step=10.0, format="%.0f")

  # 自動計算預期總餘額
  if trans_type == "收入 (+)":
    auto_balance = current_balance + amount
    clean_type = "收入"
  else:
    auto_balance = current_balance - amount
    clean_type = "支出"

  # 總餘額欄位：預設填入系統自動計算的結果，但使用者隨時可以直接點擊手動修改
  final_balance = st.number_input(
      "結算後總餘額（系統已自動計算，可直接手動修改）",
      value=float(auto_balance),
      step=10.0,
      format="%.0f",
  )

  # 支援完整中文（注音、拼音）輸入，按 Enter 選字不會誤送出表單
  note = st.text_input(
      "備注（支援中文注音、拼音輸入）", placeholder="例如：午餐便當、薪資入帳"
  )

  if st.button("儲存紀錄", type="primary", use_container_width=True):
    if amount <= 0:
      st.warning("請輸入大於 0 的金額！")
    else:
      sheet = get_worksheet()
      # 依照 A1~E1 順序寫入：日期、類型、金額、餘額、備注
      sheet.append_row(
          [str(date), clean_type, float(amount), float(final_balance), note]
      )
      st.success("已成功寫入 Google 試算表！")
      st.rerun()

# 5. 視覺化與明細切換分頁
tab1, tab2 = st.tabs(["📈 餘額與收支趨勢", "📝 歷史明細"])

with tab1:
  if not df.empty:
    st.subheader("總餘額變化走勢")
    st.line_chart(df["餘額"])

    st.subheader("總收入 vs 總支出")
    type_sum = df.groupby("類型")["金額"].sum()
    st.bar_chart(type_sum)
  else:
    st.info("目前還沒有紀錄，新增一筆來看看走勢圖吧！")

with tab2:
  if not df.empty:
    st.dataframe(df.iloc[::-1], use_container_width=True, hide_index=True)
  else:
    st.info("目前沒有任何紀錄。")
