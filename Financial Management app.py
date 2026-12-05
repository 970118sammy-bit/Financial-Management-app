import os
from datetime import datetime
import pandas as pd
import streamlit as st

# 1. 設定手機版面友善的網頁標題與寬度
st.set_page_config(
    page_title="我的隨身理財本", page_icon="💰", layout="centered"
)

DATA_FILE = "finance_data.csv"


# 2. 初始化或讀取資料
def load_data():
  if os.path.exists(DATA_FILE):
    return pd.read_csv(DATA_FILE)
  return pd.DataFrame(columns=["日期", "類型", "分類", "金額", "備註"])


def save_data(df):
  df.to_csv(DATA_FILE, index=False, encoding="utf-8-sig")


df = load_data()

st.title("💰 隨身理財記帳本")

# 3. 總覽儀表板（手機上會自動並排或堆疊）
total_income = df[df["類型"] == "收入"]["金額"].sum()
total_expense = df[df["類型"] == "支出"]["金額"].sum()
balance = total_income - total_expense

col1, col2, col3 = st.columns(3)
col1.metric("總收入", f"${total_income:,.0f}")
col2.metric("總支出", f"${total_expense:,.0f}")
col3.metric("目前結餘", f"${balance:,.0f}")

st.divider()

# 4. 新增收支表單（手機觸控友善設計）
with st.expander("➕ 新增一筆紀錄", expanded=True):
  with st.form("entry_form", clear_on_submit=True):
    date = st.date_input("日期", datetime.today())
    trans_type = st.radio("類型", ["支出", "收入"], horizontal=True)

    # 根據類型提供常見分類
    categories = (
        ["餐飲", "交通", "購物", "娛樂", "居家帳單", "其他"]
        if trans_type == "支出"
        else ["薪資", "獎金", "投資收益", "其他"]
    )
    category = st.selectbox("分類", categories)

    amount = st.number_input("金額", min_value=1, step=10)
    note = st.text_input("備註（選填）", placeholder="例如：午餐便當")

    submitted = st.form_submit_button("儲存紀錄", use_container_width=True)
    if submitted:
      new_row = pd.DataFrame([{
          "日期": str(date),
          "類型": trans_type,
          "分類": category,
          "金額": amount,
          "備註": note,
      }])
      df = pd.concat([df, new_row], ignore_index=True)
      save_data(df)
      st.success("已成功儲存！")
      st.rerun()

# 5. 視覺化與明細切換分頁
tab1, tab2 = st.tabs(["📊 支出分析", "📝 歷史明細"])

with tab1:
  expense_df = df[df["類型"] == "支出"]
  if not expense_df.empty:
    category_sum = expense_df.groupby("分類")["金額"].sum()
    st.bar_chart(category_sum)
  else:
    st.info("目前還沒有支出紀錄，新增一筆來看看圖表吧！")

with tab2:
  if not df.empty:
    # 讓最新紀錄顯示在最上方
    st.dataframe(df.iloc[::-1], use_container_width=True, hide_index=True)
  else:
    st.info("目前沒有任何紀錄。")