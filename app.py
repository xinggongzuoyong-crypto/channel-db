import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import timedelta
from openai import OpenAI

# ================= 已为你自动填好专属数据库密钥 =================
SUPABASE_URL = "https://lbaipxnqteebcfdiyrkp.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxiYWlweG5xdGVlYmNmZGl5cmtwIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc2NzU2ODMsImV4cCI6MjExMzI1MTY4M30.xBTOMcvM2iWN9N2YcuRX9Sd8f9jGiTTHfblBXUpKul4"
# ==========================================================

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="渠道投放智能分析 & AI客服", layout="wide")
st.title("📊 渠道投放数据中心 & AI 数据分析客服")

# ----------------- 侧边栏：数据录入与AI配置 -----------------
with st.sidebar:
    st.header("📥 1. 每日数据粘贴录入")
    st.caption("直接从表格复制明细行（不要包含顶部总计行）粘贴到下方：")
    raw_text = st.text_area("在此处 Ctrl+V 粘贴数据", height=200)
    
    if st.button("🚀 提交并自动去重更新", type="primary", use_container_width=True):
        if raw_text.strip():
            try:
                lines = [line.split('\t') for line in raw_text.strip().split('\n')]
                records = []
                for row in lines:
                    if len(row) < 15 or not row[2].strip():
                        continue
                    
                    def clean_int(idx):
                        if idx >= len(row) or not row[idx].strip(): return 0
                        try: return int(float(row[idx].strip().replace(',', '')))
                        except: return 0

                    def clean_float(idx):
                        if idx >= len(row) or not row[idx].strip(): return 0.0
                        try: return float(row[idx].strip().replace(',', ''))
                        except: return 0.0

                    rec_date = pd.to_datetime(row[0].strip()).strftime('%Y-%m-%d')
                    ret_date = pd.to_datetime(row[1].strip()).strftime('%Y-%m-%d') if row[1].strip() else rec_date
                    
                    records.append({
                        "record_date": rec_date,
                        "return_date": ret_date,
                        "op_id": row[2].strip(),
                        "op_url": row[3].strip() if len(row) > 3 else "",
                        "traffic_type": row[4].strip() if len(row) > 4 else "",
                        "clicks": clean_int(5),
                        "visitors": clean_int(6),
                        "card_key": row[9].strip() if len(row) > 9 else "",
                        "channel": row[10].strip() if len(row) > 10 else "未知渠道",
                        "operator_name": row[11].strip() if len(row) > 11 else "未知打手",
                        "method": row[12].strip() if len(row) > 12 else "未知姿势",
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
                
                if records:
                    supabase.table("channel_stats").upsert(records).execute()
                    st.success(f"✅ 成功入库并更新 {len(records)} 条编号数据！")
                    st.rerun()
            except Exception as e:
                st.error(f"❌ 解析失败，请检查粘贴的列数是否完整：{e}")

    st.divider()
    st.header("🤖 2. AI 客服接口设置")
    ai_provider = st.selectbox("选择大模型平台", ["DeepSeek", "OpenAI (ChatGPT)"])
    ai_api_key = st.text_input("输入 AI API Key", type="password", placeholder="sk-...")

# ----------------- 拉取云端数据 -----------------
response = supabase.table("channel_stats").select("*").execute()
df = pd.DataFrame(response.data)

if df.empty:
    st.info("👋 云端数据库连接成功！目前表内暂无数据，请在左侧框里粘贴表格里的明细数据，点击提交即可生成报表。")
else:
    df['record_date'] = pd.to_datetime(df['record_date'])
    df['return_date'] = pd.to_datetime(df['return_date'])
    latest_date = df['record_date'].max()

    # 时间周期筛选器
    period = st.radio("⏱️ 选择统计周期（基于编号投放/回流起始日期）：", ["全部历史总数据", "3天内数据", "7天内数据"], horizontal=True)
    if period == "3天内数据":
        df_filtered = df[df['return_date'] >= (latest_date - timedelta(days=3))]
    elif period == "7天内数据":
        df_filtered = df[df['return_date'] >= (latest_date - timedelta(days=7))]
    else:
        df_filtered = df

    # 核心汇总计算函数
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

    # 页面布局：左侧看报表，右侧聊AI客服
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

    # ----------------- 右侧：内置 AI 数据分析客服 -----------------
    with col_ai:
        st.subheader("🤖 AI 数据分析客服")
        if "messages" not in st.session_state:
            st.session_state.messages = [{"role": "assistant", "content": "你好！我已经读取了当前周期的渠道、打手和姿势数据。你可以直接问我：\n- 哪个渠道的客损和首充率最好？\n- 帮我对比一下‘七百万’不同打手的姿势表现\n- 哪些姿势下载率太低需要淘汰？"}]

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
                            base_url = "https://deepseek.com" if ai_provider == "DeepSeek" else "https://openai.com"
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
