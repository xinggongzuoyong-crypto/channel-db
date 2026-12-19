import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import timedelta
from openai import OpenAI
from sync import run_sync
from st_aggrid import AgGrid, GridOptionsBuilder, JsCode

SUPABASE_URL = "https://" + "lbaipxnqteebcfdiyrkp" + ".supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxiYWlweG5xdGVlYmNmZGl5cmtwIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc2NzU2ODMsImV4cCI6MjExMzI1MTY4M30.xBTOMcvM2iWN9N2YcuRX9Sd8f9jGiTTHfblBXUpKul4"
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="渠道投放智能分析 & AI客服", layout="wide")
st.title("📊 渠道投放数据中心 & AI 数据分析客服")

# 缓存云端数据，切换筛选和周期时 0.1 秒秒开，不再重复加载
@st.cache_data(ttl=300, show_spinner="正在加载最新云端数据...")
def load_all_data():
    all_data = []
    start_idx = 0
    while True:
        res = supabase.table("channel_stats").select("*").range(start_idx, start_idx + 999).execute()
        all_data.extend(res.data)
        if len(res.data) < 1000:
            break
        start_idx += 1000
    return pd.DataFrame(all_data)

with st.expander("🔗 谷歌在线表格自动同步设置（每15分钟自动更新 · 换月直接在此更换新链接）", expanded=False):
    curr_cfg = supabase.table("app_config").select("sheet_url").eq("id", 1).execute()
    saved_url = curr_cfg.data[0]["sheet_url"] if curr_cfg.data else ""
    col_u1, col_u2, col_u3 = st.columns([6.5, 1.7, 1.8])
    with col_u1:
        new_url = st.text_input("当月谷歌表格链接：", value=saved_url, label_visibility="collapsed", placeholder="在此粘贴当月谷歌表格链接（需将共享权限设为：知道链接的所有人可查看）")
    with col_u2:
        if st.button("💾 保存新链接", use_container_width=True):
            supabase.table("app_config").upsert({"id": 1, "sheet_url": new_url.strip()}).execute()
            st.success("✅ 链接已保存！云端每15分钟将自动同步此表。")
    with col_u3:
        if st.button("🔄 立即手动同步", type="primary", use_container_width=True):
            if not new_url.strip():
                st.warning("请先输入谷歌表格链接！")
            else:
                supabase.table("app_config").upsert({"id": 1, "sheet_url": new_url.strip()}).execute()
                with st.spinner("正在同步谷歌表格最新数据..."):
                    try:
                        cnt, msg = run_sync(new_url.strip())
                        if cnt > 0:
                            st.cache_data.clear()
                            st.success(f"✅ {msg}！共同步 {cnt} 条数据")
                            st.rerun()
                        else:
                            st.error(msg)
                    except Exception as e:
                        st.error(f"读取失败，请确认谷歌表格已开启【知道链接的所有人可查看】：{e}")

def process_and_upload(rows_list):
    records = []
    for row_idx, row in enumerate(rows_list):
        if len(row) < 15: continue
        try: rec_date = pd.to_datetime(str(row[0]).strip()).strftime('%Y-%m-%d')
        except: continue
        def c_int(i):
            if i >= len(row): return 0
            v = str(row[i]).strip().replace(',', '')
            try: return int(float(v)) if v and v not in ["nan", "None"] else 0
            except: return 0
        def c_flt(i):
            if i >= len(row): return 0.0
            v = str(row[i]).strip().replace(',', '')
            try: return float(v) if v and v not in ["nan", "None"] else 0.0
            except: return 0.0
        def c_str(i, d=""):
            if i >= len(row): return d
            val = str(row[i]).strip()
            return d if val in ["nan", "None", ""] else val

        records.append({
            "record_date": rec_date, "return_date": rec_date, "op_id": f"{rec_date}_manual_row_{row_idx}",
            "card_key": c_str(8), "channel": c_str(9, "未知渠道"),
            "operator_name": c_str(10, "未知打手"), "method": c_str(11, "未知姿势"),
            "fans": c_int(12), "downloads": c_int(13), "first_pay": c_int(14),
            "second_pay": c_int(15), "third_pay": c_int(17), "fourth_pay": c_int(18),
            "fifth_pay": c_int(19), "sixth_pay": c_int(20), "customer_loss": c_flt(21)
        })
    return records

with st.sidebar:
    st.header("📥 1. 本地表格补充导入")
    upload_mode = st.radio("选择录入方式：", ["📁 上传 Excel / CSV", "📋 粘贴文本行"], horizontal=True)
    if upload_mode == "📁 上传 Excel / CSV":
        uploaded_file = st.file_uploader("拖入统计表 (.xlsx / .csv)", type=["xlsx", "xls", "csv"])
        if uploaded_file is not None:
            if st.button("🚀 一键导入并累加数据", type="primary", use_container_width=True):
                try:
                    raw_df = pd.read_csv(uploaded_file, header=None) if uploaded_file.name.endswith('.csv') else pd.read_excel(uploaded_file, header=None)
                    records = process_and_upload(raw_df.values.tolist())
                    if records:
                        for i in range(0, len(records), 500):
                            supabase.table("channel_stats").upsert(records[i:i+500]).execute()
                        st.cache_data.clear()
                        st.success(f"✅ 成功导入 {len(records)} 条明细数据！")
                        st.rerun()
                except Exception as e:
                    st.error(f"❌ 表格读取失败：{e}")
    else:
        raw_text = st.text_area("直接复制明细行粘贴到下方：", height=150)
        if st.button("🚀 提交并累加数据", type="primary", use_container_width=True):
            if raw_text.strip():
                try:
                    rows_list = [line.split('\t') for line in raw_text.strip().split('\n')]
                    records = process_and_upload(rows_list)
                    if records:
                        for i in range(0, len(records), 500):
                            supabase.table("channel_stats").upsert(records[i:i+500]).execute()
                        st.cache_data.clear()
                        st.success(f"✅ 成功导入 {len(records)} 条数据！")
                        st.rerun()
                except Exception as e:
                    st.error(f"❌ 解析失败：{e}")

    st.divider()
    st.header("🤖 2. AI 客服接口设置")
    ai_provider = st.selectbox("选择大模型平台", ["DeepSeek", "OpenAI (ChatGPT)"])
    ai_api_key = st.text_input("输入 AI API Key", type="password", placeholder="sk-...")

    st.divider()
    st.header("🗑️ 3. 数据清理")
    if "confirm_clear_mode" not in st.session_state:
        st.session_state.confirm_clear_mode = False
    if not st.session_state.confirm_clear_mode:
        if st.button("🗑️ 清空所有数据", use_container_width=True):
            st.session_state.confirm_clear_mode = True
            st.rerun()
    else:
        st.error("⚠️ 确认是否全部清除？此操作清空所有历史记录且【无法恢复】！")
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            if st.button("✅ 确认清除", type="primary", use_container_width=True):
                supabase.table("channel_stats").delete().neq("op_id", "").execute()
                st.cache_data.clear()
                st.session_state.confirm_clear_mode = False
                st.success("已全部清空！")
                st.rerun()
        with col_c2:
            if st.button("❌ 取消", use_container_width=True):
                st.session_state.confirm_clear_mode = False
                st.rerun()
                df = load_all_data()

# 纯前端极速表格组件（全中文汉化 + 总和置左防遮挡）
def render_fast_excel_table(target_df, key_name, auto_height=True):
    # 将英文列名统一转为中文显示
    display_df = target_df.rename(columns={
        "channel": "渠道",
        "operator_name": "打手",
        "method": "姿势"
    })
    gb = GridOptionsBuilder.from_dataframe(display_df)
    gb.configure_default_column(resizable=True, sortable=True, filter=True)
    gb.configure_grid_options(
        enableRangeSelection=True,
        localeText={
            "sum": "总和",
            "avg": "平均",
            "count": "计数",
            "min": "最小",
            "max": "最大",
            "totalRows": "总行数",
            "totalAndFilteredRows": "行数",
            "more": "更多",
            "to": "至",
            "of": "共",
            "page": "页",
            "pageSizeSelectorLabel": "每页行数：",
            "filterOoo": "筛选...",
            "equals": "等于",
            "notEqual": "不等于",
            "contains": "包含",
            "notContains": "不包含",
            "startsWith": "开头是",
            "endsWith": "结尾是",
            "applyFilter": "确定",
            "resetFilter": "重置",
            "clearFilter": "清除"
        },
        statusBar={
            "statusPanels": [
                {
                    "statusPanel": "agAggregationComponent",
                    "align": "left",
                    "statusPanelParams": {
                        "aggFuncs": ["sum", "avg", "count"]
                    }
                },
                {"statusPanel": "agTotalAndFilteredRowCountComponent", "align": "right"}
            ]
        }
    )
    if auto_height and len(display_df) <= 150:
        gb.configure_grid_options(domLayout='autoHeight')
        grid_height = None
    else:
        grid_height = 750

    AgGrid(
        display_df,
        gridOptions=gb.build(),
        height=grid_height,
        fit_columns_on_grid_load=True,
        update_on=[],
        enable_enterprise_modules=True,
        key=key_name
    )

if df.empty:
    st.info("👋 云端数据库连接成功！请在上方输入当月谷歌表格链接并点击【立即手动同步】，或在左侧上传本地 Excel 表格。")
else:
    df['record_date'] = pd.to_datetime(df['record_date'])
    if 'fans' not in df.columns: df['fans'] = 0
    latest_date = df['record_date'].max()

    st.caption(f"📌 当前数据库已累计 **{len(df)}** 条明细记录 | 最新数据日期：**{latest_date.strftime('%Y-%m-%d')}** （💡 按住鼠标在表格格子上直接拖拽框选，表格左下角秒出【总和】与【平均】）")
    period = st.radio("⏱️ 选择统计周期（严格按【当天日期】筛选）：", ["全部历史总数据", "近3天总数据", "近7天总数据"], horizontal=True)
    if period == "近3天总数据":
        df_filtered = df[df['record_date'] >= (latest_date - timedelta(days=2))]
    elif period == "近7天总数据":
        df_filtered = df[df['record_date'] >= (latest_date - timedelta(days=6))]
    else:
        df_filtered = df

    def add_ratios(agg):
        agg['下载率(%)'] = (agg['下载'] / agg['进粉'].replace(0, pd.NA) * 100).fillna(0).round(2)
        agg['首充率(%)'] = (agg['首充'] / agg['下载'].replace(0, pd.NA) * 100).fillna(0).round(2)
        agg['三单客损'] = (agg['客损'] / agg['三充'].replace(0, pd.NA)).fillna(0).round(0).astype(int)
        return agg

    def calc_summary(group_cols):
        agg = df_filtered.groupby(group_cols, as_index=False).agg(
            进粉=('fans', 'sum'), 下载=('downloads', 'sum'), 首充=('first_pay', 'sum'),
            一单=('second_pay', 'sum'), 三充=('third_pay', 'sum'), 四充=('fourth_pay', 'sum'),
            五充=('fifth_pay', 'sum'), 六充=('sixth_pay', 'sum'), 客损=('customer_loss', 'sum')
        )
        return add_ratios(agg)

    channel_summary = calc_summary(['channel']).sort_values(by='客损', ascending=False)
    detail_summary = calc_summary(['channel', 'operator_name', 'method']).sort_values(by='客损', ascending=False)
    
    df_daily = df.copy()
    df_daily['当天日期'] = df_daily['record_date'].dt.strftime('%Y-%m-%d')
    daily_agg = df_daily.groupby(['当天日期', 'channel', 'operator_name', 'method'], as_index=False).agg(
        进粉=('fans', 'sum'), 下载=('downloads', 'sum'), 首充=('first_pay', 'sum'),
        一单=('second_pay', 'sum'), 三充=('third_pay', 'sum'), 四充=('fourth_pay', 'sum'),
        五充=('fifth_pay', 'sum'), 六充=('sixth_pay', 'sum'), 客损=('customer_loss', 'sum')
    )
    daily_summary = add_ratios(daily_agg).sort_values(by=['当天日期', '客损'], ascending=[False, False])

    tab1, tab2, tab3, tab4 = st.tabs([
        "📅 每日渠道-打手-姿势数据",
        "🎯 渠道-打手-姿势周期总数据",
        "🏆 渠道大盘总数据",
        "🤖 AI 数据分析客服"
    ])
    with tab1:
        sel_ch_d = st.selectbox("按渠道筛选每日数据：", ["全部渠道"] + list(daily_summary['channel'].unique()), key="d_ch")
        show_d = daily_summary if sel_ch_d == "全部渠道" else daily_summary[daily_summary['channel'] == sel_ch_d]
        render_fast_excel_table(show_d, "ag_daily", auto_height=False)
    with tab2:
        sel_ch = st.selectbox("按渠道筛选周期总数据：", ["全部渠道"] + list(detail_summary['channel'].unique()), key="p_ch")
        show_df = detail_summary if sel_ch == "全部渠道" else detail_summary[detail_summary['channel'] == sel_ch]
        render_fast_excel_table(show_df, "ag_detail", auto_height=True)
    with tab3:
        render_fast_excel_table(channel_summary, "ag_channel", auto_height=True)
    with tab4:
        st.subheader("🤖 AI 数据分析客服")
        if "messages" not in st.session_state:
            st.session_state.messages = [{"role": "assistant", "content": "你好！我已读取全部累计数据（支持每日、近3天、近7天及总数据，含下载率、首充率、三单客损及首充至六充）。随时向我提问！"}]

        chat_container = st.container(height=420)
        for msg in st.session_state.messages:
            chat_container.chat_message(msg["role"]).write(msg["content"])

        if prompt := st.chat_input("向 AI 提问分析数据..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            chat_container.chat_message("user").write(prompt)

            if not ai_api_key:
                reply = "⚠️ 请先在左侧边栏底部填入你的 DeepSeek 或 OpenAI API Key 才能激活我哦！"
                st.session_state.messages.append({"role": "assistant", "content": reply})
                chat_container.chat_message("assistant").write(reply)
            else:
                with chat_container.chat_message("assistant"):
                    with st.spinner("正在深度分析数据..."):
                        try:
                            b_url = ("https://api." + "deepseek.com") if ai_provider == "DeepSeek" else ("https://api." + "https://openai.com")
                            m_name = "deepseek-chat" if ai_provider == "DeepSeek" else "gpt-4o-mini"
                            client = OpenAI(api_key=ai_api_key, base_url=b_url)
                            ctx = f"周期：{period}\n【渠道大盘总数据】：\n{channel_summary.to_markdown(index=False)}\n【渠道-打手-姿势明细】：\n{detail_summary.head(50).to_markdown(index=False)}\n【最近每日明细】：\n{daily_summary.head(40).to_markdown(index=False)}"
                            res = client.chat.completions.create(
                                model=m_name,
                                messages=[
                                    {"role": "system", "content": "你是专业渠道投放数据分析师。指标：下载率=下载/进粉，首充率=首充/下载，三单客损=客损/三充(取整)。请基于每日、近3天、近7天及总数据回答问题。"},
                                    {"role": "user", "content": f"数据：\n{ctx}\n\n问题：{prompt}"}
                                ]
                            )
                            reply = res.choices[0].message.content
                            st.write(reply)
                            st.session_state.messages.append({"role": "assistant", "content": reply})
                        except Exception as e:
                            st.error(f"AI 调用出错：{e}")
