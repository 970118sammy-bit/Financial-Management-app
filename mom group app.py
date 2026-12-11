import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
import streamlit as st

# 1. 設定手機版面友善的網頁標題與圖示
st.set_page_config(
    page_title="團購統計小幫手", page_icon="🛍️", layout="centered"
)

# 2. 注入「柔和奶茶奶油風」自訂 CSS 樣式
st.markdown(
    """
<style>
.stApp {
    background-color: #FAF6F0;
    background-image: linear-gradient(180deg, #FAF6F0 0%, #F3ECE1 100%);
    color: #4A3B32;
}
header[data-testid="stHeader"] {
    background-color: rgba(250, 246, 240, 0.85);
}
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

/* 頂部總覽卡片 */
.metric-row {
    display: flex;
    gap: 12px;
    justify-content: space-between;
    margin-bottom: 14px;
}
.metric-card {
    flex: 1;
    background: linear-gradient(135deg, #EFE6D8 0%, #F6EFE4 100%);
    border: 1px solid #FFFFFF;
    border-radius: 20px;
    padding: 14px 10px;
    text-align: center;
    box-shadow: 0 4px 14px rgba(140, 109, 83, 0.10);
}
.metric-card-highlight {
    flex: 1.15;
    background: linear-gradient(135deg, #A48266 0%, #C2A385 100%);
    border: 1px solid #FFFFFF;
    border-radius: 20px;
    padding: 14px 10px;
    text-align: center;
    box-shadow: 0 6px 16px rgba(164, 130, 102, 0.25);
}
.metric-label {
    font-size: 0.82rem;
    color: #5C493E;
    margin-bottom: 4px;
    font-weight: 600;
}
.metric-value {
    font-size: 1.25rem;
    font-weight: 800;
    color: #4A3B32;
}
.metric-card-highlight .metric-label,
.metric-card-highlight .metric-value {
    color: #FFFFFF;
}

/* 自動計算總金額提示框 */
.auto-calc-box {
    background: linear-gradient(90deg, #F3EAE0 0%, #FAF4EC 100%);
    border: 1px solid #DECDB8;
    border-radius: 14px;
    padding: 10px 14px;
    margin: 6px 0 12px 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-weight: 700;
    color: #4A3B32;
}

/* 折疊面板與輸入框 */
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
div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    background-color: #FAF7F2 !important;
    border: 1px solid #DECDB8 !important;
    border-radius: 14px !important;
    color: #4A3B32 !important;
}

/* 按鈕樣式 */
button[kind="primary"] {
    background: linear-gradient(90deg, #9C7A5E 0%, #B8977A 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 24px !important;
    padding: 0.6rem 1.2rem !important;
    font-weight: 700 !important;
    box-shadow: 0 4px 12px rgba(156, 122, 94, 0.28) !important;
}
button[kind="secondary"] {
    background-color: #F3EAE0 !important;
    color: #4A3B32 !important;
    border: 1px solid #DCCBB6 !important;
    border-radius: 24px !important;
    font-weight: 600 !important;
}

/* 分頁標籤 */
button[data-baseweb="tab"] {
    background-color: transparent !important;
    color: #826E60 !important;
    font-weight: 600 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #6E5038 !important;
    font-weight: 800 !important;
    border-bottom-color: #A48266 !important;
}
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
        columns=["試算表列號", "購買人", "購買商品", "數量", "單品金額", "總金額"]
    )
  df = pd.DataFrame(records)
  df.insert(0, "試算表列號", range(2, len(df) + 2))
  df["購買人"] = df["購買人"].astype(str).str.strip()
  df["購買商品"] = df["購買商品"].astype(str).str.strip()
  df["數量"] = pd.to_numeric(df["數量"], errors="coerce").fillna(0).astype(int)
  df["單品金額"] = pd.to_numeric(df["單品金額"], errors="coerce").fillna(0)
  df["總金額"] = pd.to_numeric(df["總金額"], errors="coerce").fillna(0)
  return df


df = load_data()

st.title("🛍️ 團購統計小幫手")

# 4. 頂部總覽儀表板
total_orders_amount = df["總金額"].sum() if not df.empty else 0.0
total_items_qty = int(df["數量"].sum()) if not df.empty else 0
total_buyers = df["購買人"].nunique() if not df.empty else 0

st.markdown(
    f"""
<div class="metric-row">
    <div class="metric-card">
        <div class="metric-label">購買人數</div>
        <div class="metric-value">{total_buyers} 人</div>
    </div>
    <div class="metric-card">
        <div class="metric-label">總商品件數</div>
        <div class="metric-value">{total_items_qty} 件</div>
    </div>
    <div class="metric-card-highlight">
        <div class="metric-label">團購總金額</div>
        <div class="metric-value">${total_orders_amount:,.0f}</div>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# 5. 新增團購訂單區塊（支援從歷史品項下拉選擇，也可手動輸入新品項）
with st.expander("➕ 新增一筆團購登記", expanded=True):
  buyer = st.text_input("購買人", placeholder="例如：小美、王媽媽、宏仔")

  # 建立歷史商品與最近一次單價的對照表
  existing_products = []
  price_lookup = {}
  if not df.empty:
    valid_df = df[df["購買商品"] != ""]
    existing_products = list(dict.fromkeys(valid_df["購買商品"].tolist()))
    for _, r in valid_df.iterrows():
      price_lookup[r["購買商品"]] = float(r["單品金額"])

  NEW_ITEM_OPTION = "➕ 手動輸入新品項..."
  product_options = [NEW_ITEM_OPTION] + existing_products

  selected_option = st.selectbox(
      "購買的商品（可直接選取已登記過的品項，或選第一項手動輸入）",
      options=product_options,
  )

  if selected_option == NEW_ITEM_OPTION:
    product = st.text_input(
        "輸入新商品名稱", placeholder="例如：草莓大福、原味生乳捲"
    )
    default_price = 0.0
  else:
    product = selected_option
    default_price = price_lookup.get(selected_option, 0.0)

  col1, col2 = st.columns(2)
  with col1:
    # 綁定 key 讓切換不同舊商品時，單品金額自動帶入該商品的價格
    unit_price = st.number_input(
        "單品金額（每件價格）",
        min_value=0.0,
        value=float(default_price),
        step=10.0,
        format="%.0f",
        key=f"price_input_{selected_option}",
    )
  with col2:
    qty = st.number_input("購買數量", min_value=1, value=1, step=1)

  # 系統自動計算總金額
  auto_total = float(unit_price * qty)
  st.markdown(
      f"""
  <div class="auto-calc-box">
      <span>系統自動計算總金額（${unit_price:,.0f} × {qty} 件）</span>
      <span style="font-size: 1.15rem; color: #8C6447;">${auto_total:,.0f}</span>
  </div>
  """,
      unsafe_allow_html=True,
  )

  if st.button("儲存登記", type="primary", use_container_width=True):
    if not buyer.strip() or not product.strip():
      st.warning("請填寫「購買人」與「購買的商品」！")
    elif unit_price <= 0:
      st.warning("請輸入大於 0 的單品金額！")
    else:
      sheet = get_worksheet()
      sheet.append_row([
          buyer.strip(),
          product.strip(),
          int(qty),
          float(unit_price),
          auto_total,
      ])
      st.success(
          f"已成功登記：{buyer.strip()} 購買 {product.strip()} x {qty}（總金額 ${auto_total:,.0f}）！"
      )
      st.rerun()

# 6. 三大分頁：購買人統計、各商品統計、原始明細（含編輯與刪除）
tab_buyer, tab_product, tab_all = st.tabs(
    ["👤 購買人統計", "📦 各商品統計", "📋 原始明細"]
)

# --- 區域 1：統計購買人總共買了什麼、數量、總金額 ---
with tab_buyer:
  if not df.empty:
    bp_df = (
        df.groupby(["購買人", "購買商品"], as_index=False)["數量"].sum()
    )
    bp_df["品項明細"] = (
        bp_df["購買商品"] + " x" + bp_df["數量"].astype(str)
    )
    buyer_items_str = (
        bp_df.groupby("購買人")["品項明細"]
        .apply(lambda s: "、".join(s))
        .reset_index()
    )

    buyer_summary = df.groupby("購買人", as_index=False).agg(
        總數量=("數量", "sum"),
        總金額=("總金額", "sum"),
    )
    buyer_summary = pd.merge(
        buyer_items_str, buyer_summary, on="購買人"
    )[["購買人", "品項明細", "總數量", "總金額"]]

    st.dataframe(buyer_summary, use_container_width=True, hide_index=True)

    st.divider()
    selected_buyer = st.selectbox(
        "🔍 單人對帳明細查詢（方便截圖傳給對方）",
        options=buyer_summary["購買人"].tolist(),
    )
    person_row = buyer_summary[
        buyer_summary["購買人"] == selected_buyer
    ].iloc[0]
    st.markdown(
        f"""
    <div style="background: linear-gradient(90deg, #F3EAE0 0%, #FAF4EC 100%); border: 1px solid #E3D3BF; border-radius: 16px; padding: 14px 18px; color: #4A3B32; margin-top: 6px;">
        <div style="font-weight: 800; font-size: 1.05rem; margin-bottom: 4px;">👤 {selected_buyer} 的購買清單</div>
        <div style="margin-bottom: 6px;">內容：{person_row['品項明細']}</div>
        <div style="font-weight: 700;">共 <span style="color: #8C6447;">{person_row['總數量']}</span> 件 ｜ 應付總金額：<span style="font-size: 1.15rem; color: #8C6447;">${person_row['總金額']:,.0f}</span></div>
    </div>
    """,
        unsafe_allow_html=True,
    )
  else:
    st.info("目前還沒有登記紀錄，新增第一筆後就會自動產生購買人統計！")

# --- 區域 2：統計各商品被購買的數量以及總金額 ---
with tab_product:
  if not df.empty:
    product_summary = (
        df.groupby("購買商品", as_index=False)
        .agg(
            被購買總數量=("數量", "sum"),
            累計總金額=("總金額", "sum"),
        )
        .sort_values(by="被購買總數量", ascending=False)
    )

    st.dataframe(product_summary, use_container_width=True, hide_index=True)

    st.subheader("各商品購買數量長條圖")
    chart_data = product_summary.set_index("購買商品")["被購買總數量"]
    st.bar_chart(chart_data, color="#A48266")
  else:
    st.info("目前還沒有登記紀錄，新增第一筆後就會自動產生商品統計！")

# --- 分頁三：原始明細（含編輯與刪除功能） ---
with tab_all:
  if not df.empty:
    display_cols = ["購買人", "購買商品", "數量", "單品金額", "總金額"]
    st.dataframe(
        df[display_cols].iloc[::-1],
        use_container_width=True,
        hide_index=True,
    )

    st.divider()
    with st.expander("✏️ 編輯 / 🗑️ 刪除登記紀錄", expanded=False):
      reversed_df = df.iloc[::-1]
      row_options = {
          row[
              "試算表列號"
          ]: f"第{row['試算表列號']}列 | {row['購買人']} | {row['購買商品']} x{row['數量']} (${row['總金額']:,.0f})"
          for _, row in reversed_df.iterrows()
      }

      selected_row_num = st.selectbox(
          "選擇要編輯或刪除的紀錄",
          options=list(row_options.keys()),
          format_func=lambda x: row_options[x],
      )

      target_row = df[df["試算表列號"] == selected_row_num].iloc[0]

      edit_buyer = st.text_input(
          "修改購買人",
          value=str(target_row["購買人"]),
          key=f"ed_buyer_{selected_row_num}",
      )
      edit_product = st.text_input(
          "修改購買商品",
          value=str(target_row["購買商品"]),
          key=f"ed_prod_{selected_row_num}",
      )
      e_col1, e_col2 = st.columns(2)
      with e_col1:
        edit_price = st.number_input(
            "修改單品金額",
            min_value=0.0,
            value=float(target_row["單品金額"]),
            step=10.0,
            format="%.0f",
            key=f"ed_price_{selected_row_num}",
        )
      with e_col2:
        edit_qty = st.number_input(
            "修改購買數量",
            min_value=1,
            value=int(target_row["數量"]),
            step=1,
            key=f"ed_qty_{selected_row_num}",
        )

      edit_total = float(edit_price * edit_qty)
      st.caption(f"修改後自動計算總金額：${edit_total:,.0f}")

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
              f"A{selected_row_num}:E{selected_row_num}",
              [[
                  edit_buyer.strip(),
                  edit_product.strip(),
                  int(edit_qty),
                  float(edit_price),
                  edit_total,
              ]],
          )
          st.success("已成功更新該筆登記！")
          st.rerun()

      with btn_col2:
        if st.button(
            "🗑️ 刪除此筆紀錄",
            use_container_width=True,
            key=f"del_{selected_row_num}",
        ):
          sheet = get_worksheet()
          sheet.delete_rows(int(selected_row_num))
          st.success("已從 Google 試算表刪除此筆登記！")
          st.rerun()
  else:
    st.info("目前沒有任何團購登記紀錄。")
