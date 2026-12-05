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
    return pd.DataFrame(
        columns=["試算表列號", "日期", "類型", "金額", "餘額", "備注"]
    )
  df = pd.DataFrame(records)
  # 紀錄每一筆在 Google 試算表中的實際列號（第1列是標題，資料從第2列開始）
  df.insert(0, "試算表列號", range(2, len(df) + 2))
  df["日期"] = df["日期"].astype(str)
  df["金額"] = pd.to_numeric(df["金額"], errors="coerce").fillna(0)
  df["餘額"] = pd.to_numeric(df["餘額"], errors="coerce").fillna(0)
  df["備注"] = df["備注"].astype(str)
  return df


df = load_data()

st.title("💰 隨身理財記帳本")

# 3. 總覽儀表板（所有時間累計）
total_income = df[df["類型"] == "收入"]["金額"].sum()
total_expense = df[df["類型"] == "支出"]["金額"].sum()
current_balance = float(df["餘額"].iloc[-1]) if not df.empty else 0.0

col1, col2, col3 = st.columns(3)
col1.metric("累計總收入 (+)", f"${total_income:,.0f}")
col2.metric("累計總支出 (-)", f"${total_expense:,.0f}")
col3.metric("目前總餘額", f"${current_balance:,.0f}")

st.divider()

# 4. 新增收支區塊（即時自動計算餘額 + 支援中文注音/拼音輸入）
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
      sheet.append_row(
          [str(date), clean_type, float(amount), float(final_balance), note]
      )
      st.success("已成功寫入 Google 試算表！")
      st.rerun()

# 5. 三大分頁：當月明細、總明細（含編輯與刪除）、餘額與收支趨勢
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
    m_col1, m_col2 = st.columns(2)
    m_col1.metric("當月總收入 (+)", f"${m_income:,.0f}")
    m_col2.metric("當月總支出 (-)", f"${m_expense:,.0f}")

    st.dataframe(month_df.iloc[::-1], use_container_width=True, hide_index=True)

    if m_net < 0:
      st.error(
          f"**本月總金額：-${abs(m_net):,.0f}**（本月支出大於收入，淨減少 ${abs(m_net):,.0f}）"
      )
    elif m_net > 0:
      st.success(
          f"**本月總金額：+${m_net:,.0f}**（本月收入大於支出，淨增加 ${m_net:,.0f}）"
      )
    else:
      st.info("**本月總金額：$0**（本月收支剛好打平）")
  else:
    st.info("目前還沒有記帳紀錄，新增第一筆後就會自動建立當月統計！")

# --- 分頁二：總明細（含編輯與刪除功能） ---
with tab_all:
  if not df.empty:
    display_all_df = df.drop(columns=["月份", "試算表列號"], errors="ignore")
    st.dataframe(
        display_all_df.iloc[::-1], use_container_width=True, hide_index=True
    )

    st.divider()
    with st.expander("✏️ 編輯 / 🗑️ 刪除歷史紀錄", expanded=False):
      # 讓最新的紀錄排在選單最上面，方便選取剛記錯的帳
      reversed_df = df.iloc[::-1]
      row_options = {
          row[
              "試算表列號"
          ]: f"第{row['試算表列號']}列 | {row['日期']} | {row['類型']} ${row['金額']:,.0f} | {row['備注']}"
          for _, row in reversed_df.iterrows()
      }

      selected_row_num = st.selectbox(
          "選擇要編輯或刪除的紀錄",
          options=list(row_options.keys()),
          format_func=lambda x: row_options[x],
      )

      # 取得該筆紀錄的原始資料作為預設值
      target_row = df[df["試算表列號"] == selected_row_num].iloc[0]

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
      edit_amount = st.number_input(
          "修改金額",
          min_value=0.0,
          value=float(target_row["金額"]),
          step=10.0,
          format="%.0f",
          key=f"ed_amt_{selected_row_num}",
      )
      edit_balance = st.number_input(
          "修改該筆結算後餘額",
          value=float(target_row["餘額"]),
          step=10.0,
          format="%.0f",
          key=f"ed_bal_{selected_row_num}",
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
          # 直接更新 Google 試算表對應列號的 A 欄到 E 欄
          sheet.update(
              f"A{selected_row_num}:E{selected_row_num}",
              [[
                  str(edit_date),
                  edit_type,
                  float(edit_amount),
                  float(edit_balance),
                  edit_note,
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
          # 直接從 Google 試算表刪除該整列
          sheet.delete_rows(int(selected_row_num))
          st.success("已從 Google 試算表刪除此筆紀錄！")
          st.rerun()
  else:
    st.info("目前沒有任何紀錄。")

# --- 分頁三：餘額與收支趨勢 ---
with tab_chart:
  if not df.empty:
    st.subheader("總餘額變化走勢")
    st.line_chart(df["餘額"])

    st.subheader("累計總收入 vs 累計總支出")
    type_sum = df.groupby("類型")["金額"].sum()
    st.bar_chart(type_sum)
  else:
    st.info("目前還沒有紀錄，新增一筆來看看走勢圖吧！")
