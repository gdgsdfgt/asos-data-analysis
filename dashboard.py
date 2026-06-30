import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from pyhive import hive

st.set_page_config(page_title="ASOS连衣裙销售分析系统", layout="wide")

st.markdown("""
<style>
    .stTitle { color: #1a2a3a; font-size: 2rem; font-weight: 600; text-align: center; }
    [data-testid="stMetric"] { background: linear-gradient(135deg, #1e3a5f 0%, #0f2b45 100%); padding: 1rem; border-radius: 8px; }
    [data-testid="stMetric"] label { color: rgba(255,255,255,0.85) !important; }
    [data-testid="stMetric"] .stMetricValue { color: white !important; font-size: 2rem !important; }
    [data-testid="stSidebar"] { background-color: #f5f7fa; }
    [data-testid="stSidebar"] * { color: #1a2a3a !important; }
    h2, h3 { color: #1a2a3a; border-left: 4px solid #1e3a5f; padding-left: 12px; margin-top: 1.5rem; }
    .stPlotlyChart { background: white; padding: 0.8rem; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.05); margin-bottom: 1rem; }
</style>
""", unsafe_allow_html=True)

st.title("ASOS连衣裙销售数据分析系统")

# ========== 从 Hive 读取数据 ==========
@st.cache_data(ttl=600)
def load_data_from_hive():
    conn = hive.Connection(host='centos01', port=10000, username='hadoop', database='asos')
    cursor = conn.cursor()
    cursor.execute("SET hive.execution.engine=mr")
    cursor.execute("SELECT * FROM asos_products")
    columns = [desc[0].split('.')[-1] for desc in cursor.description]
    data = cursor.fetchall()
    df = pd.DataFrame(data, columns=columns)
    cursor.close()
    conn.close()
    return df

with st.spinner('正在从 Hive 加载 57,600 条数据...'):
    df = load_data_from_hive()

if df.empty:
    st.error("数据加载失败")
    st.stop()

# ========== 侧边栏筛选器 ==========
st.sidebar.header("筛选条件")
st.sidebar.write(f"**总数据量: {len(df):,} 条**")
st.sidebar.write(f"**数据来源: ASOS API (Hive)**")
st.sidebar.write(f"**采集时间: {datetime.now().strftime('%Y年%m月')}**")

if st.sidebar.button("全选类别"):
    st.session_state.category_selection = df['category'].unique().tolist()
    st.rerun()

if 'category_selection' not in st.session_state:
    st.session_state.category_selection = df['category'].unique().tolist()

categories = st.sidebar.multiselect("连衣裙类别", df['category'].unique(), default=st.session_state.category_selection)
price_range = st.sidebar.slider("价格区间 (英镑)", 0, 500, (0, 200))
discount_range = st.sidebar.slider("折扣范围 (%)", 0, 100, (0, 100))

filtered_df = df[df['category'].isin(categories) &
                 df['current_price'].between(price_range[0], price_range[1]) &
                 df['discount_percent'].between(discount_range[0], discount_range[1])]

st.sidebar.write(f"**当前筛选后: {len(filtered_df):,} 条**")

# ========== KPI指标卡 ==========
col1, col2, col3, col4 = st.columns(4)
col1.metric("总产品数", f"{len(filtered_df):,}")
col2.metric("平均价格", f"£{filtered_df['current_price'].mean():.1f}")
col3.metric("总月销量", f"{filtered_df['monthly_sales'].sum():,}")
col4.metric("平均评分", f"{filtered_df['rating'].mean():.2f}")

# 导出按钮
col_export1, col_export2, col_export3, col_export4 = st.columns([1, 1, 1, 1])
with col_export4:
    csv_export = filtered_df.to_csv(index=False).encode('utf-8-sig')
    st.download_button(label="📥 导出当前数据为 CSV", data=csv_export, file_name='asos_filtered.csv', mime='text/csv', use_container_width=True)

# ========== 类别名映射 ==========
name_map = {
    'Wedding guest dresses': 'Wedding', 'Evening dresses': 'Evening', 'Party dresses': 'Party',
    'Casual dresses': 'Casual', 'Formal dresses': 'Formal', 'Summer dresses': 'Summer',
    'Winter dresses': 'Winter', 'Work dresses': 'Work', 'Day dresses': 'Day',
    'Mini dresses': 'Mini', 'Midi dresses': 'Midi', 'Maxi dresses': 'Maxi'
}

# ========== 模块1：类别销量 ==========
st.subheader("各类别销量对比")
if not filtered_df.empty:
    cat_sales = filtered_df.groupby('category')['monthly_sales'].sum().reset_index()
    cat_sales = cat_sales.sort_values('monthly_sales', ascending=False)
    cat_sales['category_short'] = cat_sales['category'].map(name_map)
    fig1 = px.bar(cat_sales, x='category_short', y='monthly_sales', title="各类别月销量排行",
                  color='monthly_sales', color_continuous_scale='Blues', text='monthly_sales')
    fig1.update_traces(texttemplate='%{text:.0f}', textposition='outside')
    fig1.update_layout(xaxis_tickangle=-30, height=450)
    st.plotly_chart(fig1, use_container_width=True)
    st.info(f"💡 洞察：{cat_sales.iloc[0]['category']} 销量最高，建议重点推广。")

# ========== 模块2：价格-销量散点图 ==========
st.subheader("价格与销量关系")
if len(filtered_df) > 1:
    fig2 = px.scatter(filtered_df, x='current_price', y='monthly_sales', trendline="ols",
                      title="价格-销量散点图", opacity=0.5, color='category')
    fig2.update_layout(height=450)
    st.plotly_chart(fig2, use_container_width=True)
    high_price = filtered_df.nlargest(10, 'monthly_sales')['current_price'].mean()
    st.info(f"💡 洞察：畅销品平均价格约为 £{high_price:.1f}")

# ========== 模块3：折扣效果 ==========
st.subheader("折扣效果分析")
discount_sum = filtered_df.groupby('discount_bin')['monthly_sales'].sum().reset_index()
fig3 = px.bar(discount_sum, x='discount_bin', y='monthly_sales', title="折扣区间销量贡献",
              color='monthly_sales', color_continuous_scale='Teal')
fig3.update_layout(height=400)
st.plotly_chart(fig3, use_container_width=True)
st.info("💡 洞察：无折扣产品销量最高，建议折扣控制在10%以内")

# ========== 模块4：材质销量 ==========
st.subheader("畅销材质排行")
material_sales = filtered_df.groupby('material')['monthly_sales'].sum().sort_values(ascending=False).head(10).reset_index()
fig4 = px.bar(material_sales, x='monthly_sales', y='material', orientation='h',
              title="材质销量Top10", color='monthly_sales', color_continuous_scale='Viridis')
fig4.update_layout(height=450)
st.plotly_chart(fig4, use_container_width=True)
if not material_sales.empty:
    st.info(f"💡 洞察：{material_sales.iloc[0]['material']} 材质销量最高")

# ========== 模块5：品牌表现 ==========
st.subheader("品牌表现分析")
tab1, tab2 = st.tabs(["品牌销量排行", "品牌评分排行"])
with tab1:
    brand_sales = filtered_df.groupby('brand')['monthly_sales'].sum().sort_values(ascending=False).head(15).reset_index()
    fig5a = px.bar(brand_sales, x='brand', y='monthly_sales', title="品牌销量Top15",
                   color='monthly_sales', color_continuous_scale='Reds', text='monthly_sales')
    fig5a.update_traces(texttemplate='%{text:.0f}', textposition='outside')
    fig5a.update_layout(xaxis_tickangle=-45, height=600)
    st.plotly_chart(fig5a, use_container_width=True)
with tab2:
    brand_rating = filtered_df.groupby('brand')['rating'].mean().sort_values(ascending=False).head(15).reset_index()
    fig5b = px.bar(brand_rating, x='brand', y='rating', title="品牌评分Top15",
                   color='rating', color_continuous_scale='Greens', text='rating')
    fig5b.update_traces(texttemplate='%{text:.2f}', textposition='outside')
    fig5b.update_layout(xaxis_tickangle=-45, height=550)
    st.plotly_chart(fig5b, use_container_width=True)

# ========== 模块6：畅销品列表 ==========
st.subheader("畅销品Top10")
top10 = filtered_df.nlargest(10, 'monthly_sales')[['name', 'brand', 'current_price', 'monthly_sales', 'rating']]
st.dataframe(top10, use_container_width=True, hide_index=True)

# ========== 侧边栏导出 ==========
st.sidebar.markdown("---")
st.sidebar.header("📁 数据导出")
if st.sidebar.button("📥 导出当前筛选数据", use_container_width=True):
    csv_sidebar = filtered_df.to_csv(index=False).encode('utf-8-sig')
    st.sidebar.download_button(label="✅ 点击下载 CSV", data=csv_sidebar, file_name='asos_filtered.csv', mime='text/csv', use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.caption("数据来源: ASOS API (Hive)")
st.sidebar.caption(f"数据量: {len(df):,} 条")
st.sidebar.caption(f"采集时间: {datetime.now().strftime('%Y年%m月')}")