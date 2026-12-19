import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import timedelta
from openai import OpenAI

# ================= 专属云端数据库配置 =================
SUPABASE_URL = "https://lbaipxnqteebcfdiyrkp.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxiYWlweG5xdGVlYmNmZGl5cmtwIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc2NzU2ODMsImV4cCI6MjExMzI1MTY4M30.xBTOMcvM2iWN9N2YcuRX9Sd8f9jGiTTHfblBXUpKul4"
# ====================================================

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="渠道投放智能分析 & AI客服", layout="wide")
st.title("📊 渠道投放数据中心 & AI 数据分析客服")

# ----------------- 通用数据清洗入库函数 -----------------
def process_and_upload(rows_list):
    records = []
    for row in rows_list:
        if len(row) < 15:
            continue
        op_id_val = str(row[2]).strip()
        if not op_id_val or op_id_val in ["编号", "nan", "None"]:
            continue
        
        try:
            rec_date = pd.to_datetime(str(row[0]).strip()).strftime('%Y-%m-%d')
        except:
            continue

        try:
            ret_str = str(row[1]).strip()
            ret_date = pd.to_datetime(ret_str).strftime('%Y-%m-%d') if ret_str and ret_str not in ["nan", "None", ""] else rec_date
        except:
            ret_date = rec_date

        def clean_int(idx):
            if idx >= len(row): return 0
            val = str(row[idx]).strip().replace(',', '')
            if not val or val in ["nan", "None"]: return 0
            try: return int(float(val))
            except: return 0

        def clean_float(idx):
            if idx >= len(row): return 0.0
            val = str(row[idx]).strip().replace(',', '')
            if not val or val in ["nan", "None"]: return 0.0
            try: return float(val)
            except: return 0.0

        def clean_str(idx, default=""):
            if idx >= len(row): return default
            val = str(row[idx]).strip()
            return default if val in ["nan", "None", ""] else val

        records.append({
            "record_date": rec_date,
            "return_date": ret_date,
            "op_id": op_id_val,
            "op_url": clean_str(3),
            "traffic_type": clean_str(4),
            "clicks": clean_int(5),
            "visitors": clean_int(6),
            "card_key": clean_str(9),
            "channel": clean_str(10, "未知渠道"),
            "operator_name": clean_str(11, "未知打手"),
            "method": clean_str(12, "未知姿势"),
            "downloads": clean_int(14),
            "registrations": clean_int(15),
            "first_pay": clean_int(16),
            "second_pay": clean_int(17),
            "third_pay": clean_int(18),
            "fourth_pay": clean_int(19),
            "fifth_pay": clean_int(20),
            "sixth_pay": clean_int(21),
            "customer_loss": clean_float(22)
        })
        })
    # 同一批次导入多天数据时，自动按 op_id 保留最新日期（record_date最大）的那一条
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
response = supabase.table("channel_stats").select("*").execute()
df = pd.DataFrame(response.data)

if df.empty:
    st.info("👋 云端数据库连接成功！直接在左侧上传你的 Excel 表格（或粘贴明细数据），系统会自动过滤总计行并生成报表。")
else:
    df['record_date'] = pd.to_datetime(df['record_date'])
    df['return_date'] = pd.to_datetime(df['return_date'])
    latest_date = df['record_date'].max()

    period = st.radio("⏱️ 选择统计周期（基于编号投放/回流起始日期）：", ["全部历史总数据", "3天内数据", "7天内数据"], horizontal=True)
    if period == "3天内数据":
        df_filtered = df[df['return_date'] >= (latest_date - timedelta(days=3))]
    elif period == "7天内数据":
        df_filtered = df[df['return_date'] >= (latest_date - timedelta(days=7))]
    else:
        df_filtered = df

    def calc_summary(group_cols):
        agg = df_filtered.groupby(group_cols, as_index=False).agg(
            链接数=('op_id', 'count'),
            总点击=('clicks', 'sum'),
            总访客=('visitors', 'sum'),
            总下载=('downloads', 'sum'),
            总注册=('registrations', 'sum'),
            总首充=('first_pay', 'sum'),
            总二充=('second_pay', 'sum'),
            总三充=('third_pay', 'sum'),
            总客损=('customer_loss', 'sum')
        )
        agg['下载率(%)'] = (agg['总下载'] / agg['总访客'].replace(0, pd.NA) * 100).fillna(0).round(2)
        agg['注册率(%)'] = (agg['总注册'] / agg['总下载'].replace(0, pd.NA) * 100).fillna(0).round(2)
        agg['首充率(%)'] = (agg['总首充'] / agg['总注册'].replace(0, pd.NA) * 100).fillna(0).round(2)
        return agg.sort_values(by='总客损', ascending=False)

    channel_summary = calc_summary(['channel'])
    detail_summary = calc_summary(['channel', 'operator_name', 'method'])

    col_main, col_ai = st.columns([6.5, 3.5])

    with col_main:
        tab1, tab2, tab3 = st.tabs(["🏆 渠道总数据", "🎯 渠道-打手-姿势明细", "📋 原始编号底表"])
        with tab1:
            st.dataframe(channel_summary, use_container_width=True, hide_index=True)
        with tab2:
            sel_ch = st.selectbox("按渠道筛选：", ["全部渠道"] + list(df_filtered['channel'].unique()))
            show_df = detail_summary if sel_ch == "全部渠道" else detail_summary[detail_summary['channel'] == sel_ch]
            st.dataframe(show_df, use_container_width=True, hide_index=True)
        with tab3:
            st.dataframe(df_filtered.sort_values(by='record_date', ascending=False), use_container_width=True, hide_index=True)

    with col_ai:
        st.subheader("🤖 AI 数据分析客服")
        if "messages" not in st.session_state:
            st.session_state.messages = [{"role": "assistant", "content": "你好！我已经读取了当前周期的渠道、打手和姿势数据。你可以直接问我：\n- 哪个渠道的客损和首充率最好？\n- 帮我对比一下不同打手的姿势表现\n- 哪些姿势下载率太低需要淘汰？"}]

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
                    with st.spinner("正在深度分析渠道与姿势数据..."):
                        try:
                            base_url = "https://api.deepseek.com" if ai_provider == "DeepSeek" else "https://api.openai.com/v1"
                            model_name = "deepseek-chat" if ai_provider == "DeepSeek" else "gpt-4o-mini"
                            client = OpenAI(api_key=ai_api_key, base_url=base_url)

                            context_data = f"""
                            当前统计周期：{period}（最新数据日期：{latest_date.strftime('%Y-%m-%d')}）
                            【渠道总数据汇总】：
                            {channel_summary.to_markdown(index=False)}
                            
                            【渠道-打手-姿势明细数据】：
                            {detail_summary.head(60).to_markdown(index=False)}
                            """
                            sys_prompt = "你是一个专业的渠道投放与流量变现数据分析师。请严格基于提供的实时统计表格数据回答用户问题，给出精准的数据对比、异常预警和可落地的优化建议（如加量、停量、调整姿势）。"
                            
                            res = client.chat.completions.create(
                                model=model_name,
                                messages=[
                                    {"role": "system", "content": sys_prompt},
                                    {"role": "user", "content": f"实时数据如下：\n{context_data}\n\n用户问题：{prompt}"}
                                ]
                            )
                            reply = res.choices[0].message.content
                            st.write(reply)
                            st.session_state.messages.append({"role": "assistant", "content": reply})
                        except Exception as e:
                            st.error(f"AI 接口调用出错：{e}")

