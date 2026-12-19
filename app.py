import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import timedelta
from openai import OpenAI

# ================= 专属云端数据库配置 =================
SUPABASE_URL = "https://" + "lbaipxnqteebcfdiyrkp" + ".supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxiYWlweG5xdGVlYmNmZGl5cmtwIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc2NzU2ODMsImV4cCI6MjExMzI1MTY4M30.xBTOMcvM2iWN9N2YcuRX9Sd8f9jGiTTHfblBXUpKul4"
# ====================================================

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="渠道投放智能分析 & AI客服", layout="wide")
st.title("📊 渠道投放数据中心 & AI 数据分析客服")

def process_and_upload(rows_list):
    col_map = {}
    for row in rows_list[:10]:
        row_strs = [str(c).strip() for c in row]
        if "编号" in row_strs and ("渠道" in row_strs or "当天日期" in row_strs):
            for idx, name in enumerate(row_strs):
                if name and name not in col_map:
                    col_map[name] = idx
            break

    def get_idx(keywords, fallback):
        for kw in keywords:
            for col_name, idx in col_map.items():
                if kw == col_name or kw in col_name:
                    return idx
        return fallback

    idx_rec = get_idx(["当天日期", "日期"], 0)
    idx_ret = get_idx(["回流日期"], 1)
    idx_id = get_idx(["编号"], 2)
    idx_url = get_idx(["OP链接", "链接"], 3)
    idx_traf = get_idx(["放量"], 4)
    idx_clk = get_idx(["点击量", "点击"], 5)
    idx_vis = get_idx(["访客"], 6)
    idx_card = get_idx(["卡密"], 9)
    idx_ch = get_idx(["渠道"], 10)
    idx_op = get_idx(["打手"], 11)
    idx_mth = get_idx(["姿势"], 12)
    idx_fans = get_idx(["进粉", "粉丝", "进粉数", "进粉量"], 13)
    idx_dl = next((i for k, i in col_map.items() if "下载" in k and "率" not in k), 14)
    idx_reg = get_idx(["注册"], 15)
    idx_p1 = get_idx(["首充"], 16)
    idx_p2 = get_idx(["二充"], 17)
    idx_p3 = get_idx(["三充"], 18)
    idx_p4 = get_idx(["四充"], 19)
    idx_p5 = get_idx(["五充"], 20)
    idx_p6 = get_idx(["六充"], 21)
    idx_loss = get_idx(["客损"], 22)

    records = []
    for row in rows_list:
        if len(row) <= max(idx_id, idx_rec):
            continue
        op_id_val = str(row[idx_id]).strip()
        if not op_id_val or op_id_val in ["编号", "nan", "None"]:
            continue
        try:
            rec_date = pd.to_datetime(str(row[idx_rec]).strip()).strftime('%Y-%m-%d')
        except:
            continue
        try:
            ret_str = str(row[idx_ret]).strip()
            ret_date = pd.to_datetime(ret_str).strftime('%Y-%m-%d') if ret_str and ret_str not in ["nan", "None", ""] else rec_date
        except:
            ret_date = rec_date

        def clean_int(idx):
            if idx >= len(row): return 0
            val = str(row[idx]).strip().replace(',', '')
            try: return int(float(val)) if val and val not in ["nan", "None"] else 0
            except: return 0

        def clean_float(idx):
            if idx >= len(row): return 0.0
            val = str(row[idx]).strip().replace(',', '')
            try: return float(val) if val and val not in ["nan", "None"] else 0.0
            except: return 0.0

        def clean_str(idx, default=""):
            if idx >= len(row): return default
            val = str(row[idx]).strip()
            return default if val in ["nan", "None", ""] else val

        records.append({
            "record_date": rec_date, "return_date": ret_date, "op_id": op_id_val,
            "op_url": clean_str(idx_url), "traffic_type": clean_str(idx_traf),
            "clicks": clean_int(idx_clk), "visitors": clean_int(idx_vis),
            "card_key": clean_str(idx_card), "channel": clean_str(idx_ch, "未知渠道"),
            "operator_name": clean_str(idx_op, "未知打手"), "method": clean_str(idx_mth, "未知姿势"),
            "downloads": clean_int(idx_dl), "registrations": clean_int(idx_reg),
            "first_pay": clean_int(idx_p1), "second_pay": clean_int(idx_p2),
            "third_pay": clean_int(idx_p3), "fourth_pay": clean_int(idx_p4),
            "fifth_pay": clean_int(idx_p5), "sixth_pay": clean_int(idx_p6),
            "customer_loss": clean_float(idx_loss)
        })

    dedup_dict = {}
    for r in sorted(records, key=lambda x: x["record_date"]):
        dedup_dict[r["op_id"]] = r
    return list(dedup_dict.values())
# ----------------- 侧边栏：文件导入 / 粘贴录入 & AI配置 -----------------
with st.sidebar:
    st.header("📥 1. 每日数据导入")
    upload_mode = st.radio("选择录入方式：", ["📁 直接上传 Excel / CSV 表格", "📋 复制粘贴文本行"], horizontal=True)

    if upload_mode == "📁 直接上传 Excel / CSV 表格":
        uploaded_file = st.file_uploader("拖入或选择每天的统计表 (.xlsx / .csv)", type=["xlsx", "xls", "csv"])
        if uploaded_file is not None:
            if st.button("🚀 一键导入并自动去重更新", type="primary", use_container_width=True):
                try:
                    if uploaded_file.name.endswith('.csv'):
                        raw_df = pd.read_csv(uploaded_file, header=None)
                    else:
                        raw_df = pd.read_excel(uploaded_file, header=None)
                    
                    rows_list = raw_df.values.tolist()
                    records = process_and_upload(rows_list)
                    if records:
                        supabase.table("channel_stats").upsert(records).execute()
                        st.success(f"✅ 成功从表格导入并更新 {len(records)} 条编号数据！")
                        st.rerun()
                    else:
                        st.warning("⚠️ 未在表格中识别到有效的编号数据，请检查表格格式。")
                except Exception as e:
                    st.error(f"❌ 表格读取失败：{e}")
    else:
        raw_text = st.text_area("直接从表格复制明细行粘贴到下方：", height=180)
        if st.button("🚀 提交并自动去重更新", type="primary", use_container_width=True):
            if raw_text.strip():
                try:
                    rows_list = [line.split('\t') for line in raw_text.strip().split('\n')]
                    records = process_and_upload(rows_list)
                    if records:
                        supabase.table("channel_stats").upsert(records).execute()
                        st.success(f"✅ 成功入库并更新 {len(records)} 条编号数据！")
                        st.rerun()
                    else:
                        st.warning("⚠️ 未识别到有效数据，请检查粘贴内容。")
                except Exception as e:
                    st.error(f"❌ 解析失败：{e}")

    st.divider()
    st.header("🤖 2. AI 客服接口设置")
    ai_provider = st.selectbox("选择大模型平台", ["DeepSeek", "OpenAI (ChatGPT)"])
    ai_api_key = st.text_input("输入 AI API Key", type="password", placeholder="sk-...")

# ----------------- 拉取云端数据 -----------------
# ----------------- 拉取云端数据 -----------------
response = supabase.table("channel_stats").select("*").execute()
df = pd.DataFrame(response.data)

if df.empty:
    st.info("👋 云端数据库连接成功！请在左侧上传你的 Excel 表格（含‘进粉’列），系统会自动计算每日、3天内、7天内及总数据。")
else:
    df['record_date'] = pd.to_datetime(df['record_date'])
    df['return_date'] = pd.to_datetime(df['return_date'])
    if 'fans' not in df.columns:
        df['fans'] = 0
    latest_date = df['record_date'].max()

    period = st.radio("⏱️ 选择统计周期（基于编号投放/回流起始日期）：", ["全部历史总数据", "3天内总数据", "7天内总数据"], horizontal=True)
    if period == "3天内总数据":
        df_filtered = df[df['return_date'] >= (latest_date - timedelta(days=3))]
    elif period == "7天内总数据":
        df_filtered = df[df['return_date'] >= (latest_date - timedelta(days=7))]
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
    df_daily['日期'] = df_daily['return_date'].dt.strftime('%Y-%m-%d')
    daily_agg = df_daily.groupby(['日期', 'channel', 'operator_name', 'method'], as_index=False).agg(
        进粉=('fans', 'sum'), 下载=('downloads', 'sum'), 首充=('first_pay', 'sum'),
        一单=('second_pay', 'sum'), 三充=('third_pay', 'sum'), 四充=('fourth_pay', 'sum'),
        五充=('fifth_pay', 'sum'), 六充=('sixth_pay', 'sum'), 客损=('customer_loss', 'sum')
    )
    daily_summary = add_ratios(daily_agg).sort_values(by=['日期', '客损'], ascending=[False, False])

    col_main, col_ai = st.columns([6.8, 3.2])

    with col_main:
        tab1, tab2, tab3 = st.tabs(["📅 每日渠道-打手-姿势数据", "🎯 周期汇总(渠道-打手-姿势)", "🏆 渠道总数据"])
        with tab1:
            sel_ch_d = st.selectbox("按渠道筛选每日数据：", ["全部渠道"] + list(daily_summary['channel'].unique()), key="d_ch")
            show_d = daily_summary if sel_ch_d == "全部渠道" else daily_summary[daily_summary['channel'] == sel_ch_d]
            st.dataframe(show_d, use_container_width=True, hide_index=True)
        with tab2:
            sel_ch = st.selectbox("按渠道筛选周期数据：", ["全部渠道"] + list(detail_summary['channel'].unique()), key="p_ch")
            show_df = detail_summary if sel_ch == "全部渠道" else detail_summary[detail_summary['channel'] == sel_ch]
            st.dataframe(show_df, use_container_width=True, hide_index=True)
        with tab3:
            st.dataframe(channel_summary, use_container_width=True, hide_index=True)

    with col_ai:
        st.subheader("🤖 AI 数据分析客服")
        if "messages" not in st.session_state:
            st.session_state.messages = [{"role": "assistant", "content": "你好！我已同步最新的每日及周期数据（含下载率、首充率、三单客损及首充至六充）。随时向我提问！"}]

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
                            ctx = f"周期：{period}\n【渠道总数据】：\n{channel_summary.to_markdown(index=False)}\n【渠道-打手-姿势明细】：\n{detail_summary.head(50).to_markdown(index=False)}\n【最近每日明细】：\n{daily_summary.head(40).to_markdown(index=False)}"
                            res = client.chat.completions.create(
                                model=m_name,
                                messages=[
                                    {"role": "system", "content": "你是专业渠道投放数据分析师。指标定义：下载率=下载/进粉，首充率=首充/下载，三单客损=客损/三充(取整)。请基于提供的每日、3天、7天及总数据回答问题并给出优化建议。"},
                                    {"role": "user", "content": f"数据：\n{ctx}\n\n问题：{prompt}"}
                                ]
                            )
                            reply = res.choices[0].message.content
                            st.write(reply)
                            st.session_state.messages.append({"role": "assistant", "content": reply})
                        except Exception as e:
                            st.error(f"AI 调用出错：{e}")
