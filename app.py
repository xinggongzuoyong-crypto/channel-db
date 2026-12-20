import streamlit as st
import pandas as pd
import hashlib
import time
import hmac
from supabase import create_client
from datetime import timedelta, datetime
from openai import OpenAI
from sync import run_sync

SUPABASE_URL = "https://" + "lbaipxnqteebcfdiyrkp" + ".supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxiYWlweG5xdGVlYmNmZGl5cmtwIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc2NzU2ODMsImV4cCI6MjExMzI1MTY4M30.xBTOMcvM2iWN9N2YcuRX9Sd8f9jGiTTHfblBXUpKul4"
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

AUTH_SECRET = "dljt_session_2026_secret_key"
SESSION_TTL = 8 * 3600

def make_auth_token(username: str) -> str:
    exp = int(time.time()) + SESSION_TTL
    msg = f"{username}|{exp}".encode("utf-8")
    sig = hmac.new(AUTH_SECRET.encode("utf-8"), msg, hashlib.sha256).hexdigest()[:24]
    return f"{username}|{exp}|{sig}"

def verify_auth_token(token: str):
    try:
        parts = str(token).split("|")
        if len(parts) != 3:
            return None
        username, exp_s, sig = parts
        if int(time.time()) > int(exp_s):
            return None
        msg = f"{username}|{exp_s}".encode("utf-8")
        expected = hmac.new(AUTH_SECRET.encode("utf-8"), msg, hashlib.sha256).hexdigest()[:24]
        return username if hmac.compare_digest(sig, expected) else None
    except Exception:
        return None

def get_bj_now():
    return datetime.utcnow() + timedelta(hours=8)

def hash_pwd(pwd):
    return hashlib.sha256(pwd.strip().encode("utf-8")).hexdigest()

st.set_page_config(page_title="鼎力天马渠道数据汇总", page_icon="🐎", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    .block-container { padding-top: 1.0rem !important; padding-bottom: 3.5rem !important; max-width: 98% !important; }
    header[data-testid="stHeader"] { background: transparent !important; }
    [data-testid="stToolbarActions"], [data-testid="stAppDeployButton"],
    .stAppDeployButton, #MainMenu, footer,
    [data-testid="stStatusWidget"], [data-testid="manage-app-button"],
    div[class*="viewerBadge_container"] {
        display: none !important; visibility: hidden !important;
    }
    section[data-testid="stSidebar"] { width: 225px !important; min-width: 225px !important; max-width: 225px !important; }
    section[data-testid="stSidebar"] > div:first-child { padding-top: 1.0rem !important; padding-left: 0.7rem !important; padding-right: 0.7rem !important; }
    section[data-testid="stSidebar"] div[role="radiogroup"] label {
        padding: 6px 10px; border-radius: 6px; margin-bottom: 2px; transition: background 0.15s;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover { background-color: #e2e8f0; }
</style>
""", unsafe_allow_html=True)

if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

if not st.session_state.logged_in_user and "auth" in st.query_params:
    valid_user = verify_auth_token(st.query_params["auth"])
    if valid_user:
        st.session_state.logged_in_user = valid_user

if st.session_state.logged_in_user:
    st.query_params["auth"] = make_auth_token(st.session_state.logged_in_user)
if not st.session_state.logged_in_user:
    st.markdown("<div style='height: 60px;'></div>", unsafe_allow_html=True)
    _, auth_col, _ = st.columns([3.3, 3.4, 3.3])
    with auth_col:
        with st.container(border=True):
            st.markdown("<h3 style='text-align:center; margin-bottom:4px;'>🐎 鼎力天马渠道数据汇总</h3>", unsafe_allow_html=True)
            st.markdown("<p style='text-align:center; color:#64748b; font-size:13px; margin-bottom:18px;'>内部核心数据系统 · 请登录或凭专属邀请码注册</p>", unsafe_allow_html=True)
            auth_tab1, auth_tab2 = st.tabs(["🔑 账号登录", "📝 邀请码注册"])

            with auth_tab1:
                login_u = st.text_input("用户名", placeholder="请输入您的用户名", key="login_user_input")
                login_p = st.text_input("登录密码", type="password", placeholder="请输入登录密码", key="login_pwd_input")
                if st.button("🚀 立即登录", type="primary", use_container_width=True, key="btn_do_login"):
                    if not login_u.strip() or not login_p.strip():
                        st.warning("请输入用户名和密码！")
                    else:
                        u_res = supabase.table("app_users").select("username, password_hash").eq("username", login_u.strip()).execute()
                        if u_res.data and u_res.data[0]["password_hash"] == hash_pwd(login_p):
                            st.session_state.logged_in_user = login_u.strip()
                            st.query_params["auth"] = make_auth_token(login_u.strip())
                            st.rerun()
                        else:
                            st.error("❌ 用户名或密码错误！")

            with auth_tab2:
                reg_u = st.text_input("设置用户名", placeholder="例如：阿杰 / 小七", key="reg_user_input")
                reg_p = st.text_input("设置登录密码", type="password", placeholder="请设置至少 4 位密码", key="reg_pwd_input")
                reg_p2 = st.text_input("确认登录密码", type="password", placeholder="请再次输入密码", key="reg_pwd2_input")
                reg_code = st.text_input("团队专属邀请码", placeholder="请输入内部邀请码", key="reg_code_input")
                if st.button("✅ 验证邀请码并注册", type="primary", use_container_width=True, key="btn_do_reg"):
                    if reg_code.strip() != "DLJT":
                        st.error("❌ 邀请码错误！仅限持有有效邀请码的团队成员注册。")
                    elif len(reg_u.strip()) < 2:
                        st.warning("用户名至少需要 2 个字符！")
                    elif len(reg_p.strip()) < 4:
                        st.warning("密码至少需要 4 位！")
                    elif reg_p.strip() != reg_p2.strip():
                        st.error("❌ 两次输入的密码不一致！")
                    else:
                        exist = supabase.table("app_users").select("username").eq("username", reg_u.strip()).execute()
                        if exist.data:
                            st.error("⚠️ 该用户名已被注册，请更换一个用户名或直接登录！")
                        else:
                            supabase.table("app_users").insert({
                                "username": reg_u.strip(),
                                "password_hash": hash_pwd(reg_p),
                                "created_at": get_bj_now().strftime("%Y-%m-%d %H:%M:%S")
                            }).execute()
                            st.session_state.logged_in_user = reg_u.strip()
                            st.query_params["auth"] = make_auth_token(reg_u.strip())
                            st.success("🎉 注册成功，正在进入系统...")
                            st.rerun()
    st.stop()
@st.cache_data(ttl=3600, show_spinner="正在加载最新数据...")
def load_all_data(sync_ver):

    all_data = []
    start_idx = 0
    cols = "record_date,channel,operator_name,method,fans,downloads,first_pay,big_first_pay,second_pay,third_pay,big_third_pay,fourth_pay,fifth_pay,sixth_pay,customer_loss,huiguorou"
    while True:
        res = supabase.table("channel_stats").select(cols).range(start_idx, start_idx + 999).execute()
        all_data.extend(res.data)
        if len(res.data) < 1000:
            break
        start_idx += 1000
    return pd.DataFrame(all_data)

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
            "fifth_pay": c_int(19), "sixth_pay": c_int(20), "customer_loss": c_flt(21),
            "big_first_pay": 0, "big_third_pay": 0
        })
    return records

@st.cache_data(ttl=30)
def get_last_updated_cached():
    cfg_time = supabase.table("app_config").select("last_updated").eq("id", 1).execute()
    return cfg_time.data[0].get("last_updated") if (cfg_time.data and cfg_time.data[0].get("last_updated")) else "暂无记录"

@st.cache_data(ttl=300)
def get_saved_fan_price():
    res = supabase.table("app_config").select("fan_price").eq("id", 1).execute()
    val = res.data[0].get("fan_price") if res.data else 0.0
    return float(val) if val is not None else 0.0

last_up = get_last_updated_cached()
df = load_all_data(last_up)

saved_fp = get_saved_fan_price()
bj_now = get_bj_now()
bj_today_str = bj_now.strftime('%Y-%m-%d')
bj_clock_str = bj_now.strftime('%Y-%m-%d %H:%M')


with st.sidebar:
    st.markdown("### 🐎 鼎力天马渠道数据汇总")
    u_c1, u_c2 = st.columns([6.5, 3.5])
    with u_c1:
        st.markdown(f"<div style='padding-top:6px; font-size:13px; color:#0f172a;'>👤 当前账号：<b>{st.session_state.logged_in_user}</b></div>", unsafe_allow_html=True)
    with u_c2:
        if st.button("退出", key="btn_logout", use_container_width=True):
            st.session_state.logged_in_user = None
            if "auth" in st.query_params:
                del st.query_params["auth"]
            st.rerun()

    st.markdown(
        f"<div style='background:#f1f5f9; padding:8px 10px; border-radius:6px; font-size:12px; color:#475569; margin-bottom:10px; line-height:1.6;'>"
        f"🇨🇳 北京时间：<b>{bj_clock_str}</b><br>"
        f"🔄 上次同步：<b style='color:#1f77b4;'>{last_up}</b><br>"
        f"📦 累计记录：<b>{len(df)}</b> 条</div>",
        unsafe_allow_html=True
    )

    st.markdown("**📑 功能导航**")
    view_tab = st.radio(
        "功能导航",
        ["📊 每日数据统计表", "🏆 粉商汇总", "🏅 倍数排行榜", "🧮 排粉模拟器"],
        label_visibility="collapsed"
    )

    st.divider()
    st.markdown("**⚙️ 统计参数**")
    fan_price = st.number_input("💰 平均粉单价（永久保存）：", min_value=0.0, value=saved_fp, step=0.5, format="%.2f")
    if abs(fan_price - saved_fp) > 1e-6:
        supabase.table("app_config").upsert({"id": 1, "fan_price": float(fan_price)}).execute()
        get_saved_fan_price.clear()
        st.rerun()

    st.divider()
    with st.expander("🔄 谷歌表格同步设置", expanded=False):
        @st.cache_data(ttl=300)
        def get_sheet_url_cached():
            c = supabase.table("app_config").select("sheet_url").eq("id", 1).execute()
            return c.data[0]["sheet_url"] if c.data else ""
        saved_url = get_sheet_url_cached()
        new_url = st.text_input("当月谷歌表格链接：", value=saved_url, placeholder="粘贴谷歌在线表格网址...")
        c_b1, c_b2 = st.columns(2)
        with c_b1:
            if st.button("💾 保存链接", use_container_width=True):
                supabase.table("app_config").upsert({"id": 1, "sheet_url": new_url.strip()}).execute()
                get_sheet_url_cached.clear()
                st.success("已保存！")
        with c_b2:
            if st.button("🔄 立即同步", type="primary", use_container_width=True):
                if new_url.strip():
                    supabase.table("app_config").upsert({"id": 1, "sheet_url": new_url.strip()}).execute()
                    get_sheet_url_cached.clear()
                    with st.spinner("同步中..."):
                        cnt, msg = run_sync(new_url.strip())
                        if cnt > 0:
                            now_str = get_bj_now().strftime('%Y-%m-%d %H:%M:%S')
                            supabase.table("app_config").upsert({"id": 1, "last_updated": now_str}).execute()
                            st.cache_data.clear()
                            st.success(f"成功({cnt}条)")
                            st.rerun()
                        else:
                            st.error(msg)

    with st.expander("📥 本地表格补充导入", expanded=False):
        upload_mode = st.radio("录入方式：", ["📁 上传文件", "📋 粘贴文本"], horizontal=True, label_visibility="collapsed")
        if upload_mode == "📁 上传文件":
            uploaded_file = st.file_uploader("支持 .xlsx / .csv", type=["xlsx", "xls", "csv"], label_visibility="collapsed")
            if uploaded_file is not None:
                if st.button("🚀 一键导入并累加", type="primary", use_container_width=True):
                    try:
                        raw_df = pd.read_csv(uploaded_file, header=None) if uploaded_file.name.endswith('.csv') else pd.read_excel(uploaded_file, header=None)
                        records = process_and_upload(raw_df.values.tolist())
                        if records:
                            for i in range(0, len(records), 500):
                                supabase.table("channel_stats").upsert(records[i:i+500]).execute()
                            now_str = get_bj_now().strftime('%Y-%m-%d %H:%M:%S')
                            supabase.table("app_config").upsert({"id": 1, "last_updated": now_str}).execute()
                            st.cache_data.clear()
                            st.success(f"成功导入 {len(records)} 条！")
                            st.rerun()
                    except Exception as e:
                        st.error(f"读取失败：{e}")
        else:
            raw_text = st.text_area("直接粘贴明细行：", height=100)
            if st.button("🚀 提交并累加", type="primary", use_container_width=True):
                if raw_text.strip():
                    try:
                        rows_list = [line.split('\t') for line in raw_text.strip().split('\n')]
                        records = process_and_upload(rows_list)
                        if records:
                            for i in range(0, len(records), 500):
                                supabase.table("channel_stats").upsert(records[i:i+500]).execute()
                            now_str = get_bj_now().strftime('%Y-%m-%d %H:%M:%S')
                            supabase.table("app_config").upsert({"id": 1, "last_updated": now_str}).execute()
                            st.cache_data.clear()
                            st.success(f"成功导入 {len(records)} 条！")
                            st.rerun()
                    except Exception as e:
                        st.error(f"解析失败：{e}")

    with st.expander("🤖 AI 客服与高级管理", expanded=False):
        ai_provider = st.selectbox("模型平台", ["OpenRouter (DeepSeek)", "Groq (免费)", "DeepSeek"])
        default_key = "sk-or-v1-" + "3e63c24e32f29ab89a4e621462a44897437bb6a7abf354d7c73b3c951be0321e"
        ai_api_key = st.text_input("输入 API Key", value=default_key, type="password")
        st.divider()
        if "confirm_clear_mode" not in st.session_state:
            st.session_state.confirm_clear_mode = False
        if not st.session_state.confirm_clear_mode:
            if st.button("🗑️ 清空所有数据", use_container_width=True):
                st.session_state.confirm_clear_mode = True
                st.rerun()
        else:
            st.error("⚠️ 确认清除全部历史记录？此操作【无法恢复】！")
            col_c1, col_c2 = st.columns(2)
            with col_c1:
                if st.button("✅ 确认", type="primary", use_container_width=True):
                    supabase.table("channel_stats").delete().neq("op_id", "").execute()
                    st.cache_data.clear()
                    st.session_state.confirm_clear_mode = False
                    st.rerun()
            with col_c2:
                if st.button("❌ 取消", use_container_width=True):
                    st.session_state.confirm_clear_mode = False
                    st.rerun()
def add_fan_ratios(agg, f_price):
    agg = agg.copy()
    agg['下载率(%)'] = (agg['下载'] / agg['进粉'].replace(0, pd.NA) * 100).fillna(0).round(0).astype(int)
    agg['首充率(%)'] = (agg['首充'] / agg['下载'].replace(0, pd.NA) * 100).fillna(0).round(1)
    agg['大首充占比(%)'] = (agg['大首充'] / agg['首充'].replace(0, pd.NA) * 100).fillna(0).round(0).astype(int)
    agg['大三充占比(%)'] = (agg['大三充'] / agg['三充'].replace(0, pd.NA) * 100).fillna(0).round(0).astype(int)
    agg['回锅肉占比(%)'] = (agg['回锅肉'] / agg['三充'].replace(0, pd.NA) * 100).fillna(0).round(0).astype(int)
    agg['客损'] = agg['客损'].round(0).astype(int)
    agg['三单客损'] = (agg['客损'] / agg['三充'].replace(0, pd.NA)).fillna(0).round(0).astype(int)
    agg['资源费'] = (agg['进粉'] * f_price).round(0).astype(int)
    agg['预计三单成本'] = (agg['资源费'] / agg['三充'].replace(0, pd.NA)).fillna(0).round(0).astype(int)
    agg['预估资源倍数'] = (agg['客损'] / agg['资源费'].replace(0, pd.NA)).fillna(0).round(1)
    return agg.drop(columns=['回锅肉'], errors='ignore')

def group_and_calc(sub_df, g_cols, f_price):
    agg = sub_df.groupby(g_cols, as_index=False).agg(
        进粉=('fans', 'sum'), 下载=('downloads', 'sum'), 首充=('first_pay', 'sum'),
        大首充=('big_first_pay', 'sum'), 一单=('second_pay', 'sum'), 三充=('third_pay', 'sum'),
        大三充=('big_third_pay', 'sum'), 四充=('fourth_pay', 'sum'),
        五充=('fifth_pay', 'sum'), 六充=('sixth_pay', 'sum'), 客损=('customer_loss', 'sum'),
        回锅肉=('huiguorou', 'sum')
    )
    return add_fan_ratios(agg, f_price)


@st.cache_data(ttl=900)
def prepare_clean_df(_df, f_price, bj_today_str):
    _df = _df.copy()
    _df['record_date'] = pd.to_datetime(_df['record_date'])
    bj_today_dt = pd.to_datetime(bj_today_str)
    _df = _df[_df['record_date'] <= bj_today_dt].copy()
    for col in ['fans', 'big_first_pay', 'big_third_pay', 'huiguorou']:
        if col not in _df.columns:
            _df[col] = 0
    _df['huiguorou'] = _df['huiguorou'].fillna(0)

    _df['当天日期'] = _df['record_date'].dt.strftime('%Y-%m-%d')
    daily_all = group_and_calc(_df, ['当天日期', 'channel', 'operator_name', 'method'], f_price).sort_values(by=['当天日期', '客损'], ascending=[False, False])
    return _df, bj_today_dt, daily_all
def render_native_fast_table(target_df, max_rows=1000, tbl_id="main", show_summary=True):
    rename_map = {
        "channel": "渠道", "operator_name": "打手", "method": "姿势",
        "下载率(%)": "下载率", "首充率(%)": "首充率",
        "大首充占比(%)": "大首充占比", "大三充占比(%)": "大三充占比",
        "回锅肉占比(%)": "回锅肉占比", "预估资源倍数": "倍数"
    }


    display_df = target_df.rename(columns=rename_map).head(max_rows).reset_index(drop=True)

    if show_summary and not target_df.empty and ("进粉" in target_df.columns or "粉量" in target_df.columns):
        fan_col = "进粉" if "进粉" in target_df.columns else "粉量"
        loss_col = "客损" if "客损" in target_df.columns else "总客损"
        t_fans = int(target_df[fan_col].sum())
        t_dl = int(target_df["下载"].sum()) if "下载" in target_df.columns else 0
        t_p1 = int(target_df["首充"].sum()) if "首充" in target_df.columns else 0
        t_bp1 = int(target_df["大首充"].sum()) if "大首充" in target_df.columns else 0
        t_p3 = int(target_df["三充"].sum()) if "三充" in target_df.columns else 0
        t_bp3 = int(target_df["大三充"].sum()) if "大三充" in target_df.columns else 0
        t_loss = int(round(float(target_df[loss_col].sum())))
        t_cost = int(target_df["资源费"].sum()) if "资源费" in target_df.columns else int(round(t_fans * fan_price))
        t_mult = round(t_loss / t_cost, 1) if t_cost > 0 else 0.0
        bp1_pct = int(round(t_bp1 / t_p1 * 100)) if t_p1 > 0 else 0
        bp3_pct = int(round(t_bp3 / t_p3 * 100)) if t_p3 > 0 else 0

        if "进粉" in target_df.columns:
            st.info(
                f"📊 **当前筛选全部 {len(target_df)} 条总计** ｜ 进粉：**{t_fans}** ｜ 下载：**{t_dl}** ｜ "
                f"首充：**{t_p1}**（大首充 **{t_bp1}** / **{bp1_pct}%**）｜ 三充：**{t_p3}**（大三充 **{t_bp3}** / **{bp3_pct}%**）｜ 总客损：**{t_loss}** ｜ 综合倍数：**{t_mult}**"
            )
        else:
            st.info(f"📊 **当前筛选全部 {len(target_df)} 条总计** ｜ 粉量：**{t_fans}** ｜ 总客损：**{t_loss}** ｜ 综合倍数：**{t_mult}**")

    cols = list(display_df.columns)
    th_list = []
    for i, c in enumerate(cols):
        th_style = ""
        if c.startswith("3天"):
            th_style = "background-color:#e0f2fe; color:#0369a1;" + ("border-left:2px solid #7dd3fc;" if c == "3天粉量" else "")
        elif c.startswith("7天"):
            th_style = "background-color:#dcfce7; color:#15803d;" + ("border-left:2px solid #86efac;" if c == "7天粉量" else "")
        elif c.startswith("15天"):
            th_style = "background-color:#fef3c7; color:#b45309;" + ("border-left:2px solid #fcd34d;" if c == "15天粉量" else "")
        elif c.startswith("30天"):
            th_style = "background-color:#f3e8ff; color:#7e22ce;" + ("border-left:2px solid #d8b4fe;" if c == "30天粉量" else "")
        th_list.append(f"<th onclick='sortTbl({i})' style='{th_style}' title='点击排序'>{c}</th>")
    ths = "".join(th_list)
    
    rows_html = []
    for r_idx, row in display_df.iterrows():
        tds = []
        for c in cols:
            val = row[c]
            style = ""
            if c.endswith("粉量") and c != "粉量":
                style += "border-left:2px solid #cbd5e1;"
            if any(k in c for k in ["预估资源倍数", "倍数"]) and isinstance(val, (int, float)):
                if val > 3:
                    style += "background-color:#d4edda; color:#155724; font-weight:bold;"
                elif 0 < val < 2:
                    style += "background-color:#f8d7da; color:#721c24; font-weight:bold;"
            
            is_pct = any(k in c for k in ["下载率", "首充率", "大首冲", "大三充", "大三单", "回锅肉占比"])
            if isinstance(val, (int, float)):
                if "首充率" in c:
                    disp_v = f"{val:.1f}%"
                elif "倍数" in c:
                    disp_v = f"{val:.1f}"
                else:
                    iv = int(round(val))
                    disp_v = f"{iv}%" if is_pct else f"{iv}"
            else:
                disp_v = f"{val}%" if is_pct else str(val)


            
            is_num = "1" if isinstance(val, (int, float)) else "0"
            tds.append(f"<td data-num='{is_num}' style='{style}'>{disp_v}</td>")
        rows_html.append(f"<tr>{''.join(tds)}</tr>")

    exact_height = min(len(display_df) * 29 + 106, 660)
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        html, body {{ margin: 0; padding: 0; width: 100%; overflow-x: hidden; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
        .wrap {{ width: 100%; box-sizing: border-box; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; background: #fff; }}
        .tbl-scroll {{ width: 100%; max-height: {exact_height - 64}px; overflow-x: auto; overflow-y: auto; }}
        .tbl-scroll::-webkit-scrollbar {{ height: 10px; width: 10px; }}
        .tbl-scroll::-webkit-scrollbar-thumb {{ background: #94a3b8; border-radius: 5px; }}
        .tbl-scroll::-webkit-scrollbar-track {{ background: #f1f5f9; }}
        table {{ width: max-content; min-width: 100%; border-collapse: collapse; font-size: 11.5px; text-align: center; }}
        th {{ position: sticky; top: 0; background: #f8fafc; color: #334155; font-weight: 600; padding: 4px 3px; border-bottom: 1px solid #cbd5e1; border-right: 1px solid #eef2f6; cursor: pointer; white-space: nowrap; z-index: 2; text-align: center; }}
        th:first-child {{ position: sticky; left: 0; z-index: 4; border-right: 2px solid #cbd5e1; }}
        td:first-child {{ position: sticky; left: 0; background: #ffffff; z-index: 1; font-weight: 600; border-right: 2px solid #e2e8f0; }}
        th:hover {{ filter: brightness(0.95); }}
        td {{ padding: 3px 3px; border-bottom: 1px solid #f1f5f9; border-right: 1px solid #f8fafc; color: #1e293b; white-space: nowrap; cursor: cell; text-align: center; }}
        tr:hover td {{ background-color: #dbeafe !important; }}
        tr:hover td:first-child {{ background-color: #bfdbfe !important; }}
        td.sel {{ box-shadow: inset 0 0 0 999px rgba(37, 99, 235, 0.12) !important; }}
        td.sel-t {{ border-top: 2px solid #2563eb !important; }}
        td.sel-b {{ border-bottom: 2px solid #2563eb !important; }}
        td.sel-l {{ border-left: 2px solid #2563eb !important; }}
        td.sel-r {{ border-right: 2px solid #2563eb !important; }}
        .status-bar {{ height: 32px; background: #f1f5f9; border-top: 1px solid #cbd5e1; padding: 0 12px; display: flex; align-items: center; justify-content: space-between; font-size: 12.5px; color: #334155; }}
        .status-bar b {{ color: #0f172a; font-size: 13.5px; }}
        .sum-highlight {{ color: #15803d !important; font-size: 14.5px !important; }}
        .cp-btn {{ background: #2563eb; color: #fff; border: none; border-radius: 4px; padding: 3px 10px; font-size: 12px; cursor: pointer; font-weight: 500; }}
        .cp-btn:hover {{ background: #1d4ed8; }}
    </style>
    </head>
    <body>
    <div class="wrap" tabindex="0" id="wrapBox">
        <div style="height:30px; background:#f8fafc; border-bottom:1px solid #cbd5e1; padding:0 10px; display:flex; align-items:center; justify-content:space-between; font-size:12px; color:#64748b;">
            <span>📌 支持点击表头排序 · 拖拽框选自动计算</span>
            <button class="cp-btn" id="fsBtn" style="background:#0f172a; padding:2px 10px;" onclick="toggleFullScreen()">⛶ 全屏查看</button>
        </div>
        <div class="tbl-scroll">
            <table id="grid">
                <thead><tr>{ths}</tr></thead>
                <tbody>{''.join(rows_html)}</tbody>
            </table>
        </div>
        <div id="floatTip" style="display:none; position:fixed; z-index:999999; background:rgba(15,23,42,0.92); color:#fff; padding:5px 10px; border-radius:6px; font-size:12px; pointer-events:none; box-shadow:0 4px 12px rgba(0,0,0,0.25); white-space:nowrap;"></div>
        <div class="status-bar" id="sbar">
            <span>💡 鼠标拖选格子自动算<b>总和/平均/计数</b>，按 <b>Ctrl+C</b> 可直接复制到 Excel</span>
            <div>
                <button class="cp-btn" onclick="copyAllTable()">📋 复制整表</button>
                <span style="margin-left:8px;">共 {len(display_df)} 行</span>
            </div>
        </div>
    </div>
    <script>
        const tbl = document.getElementById('grid');
        const sbar = document.getElementById('sbar');
        const floatTip = document.getElementById('floatTip');
        let isDown = false, dragReady = false, startCell = null, selBounds = null;
        let lastMouseX = 0, lastMouseY = 0;

        function getCoords(td) {{ return {{ r: td.parentElement.rowIndex, c: td.cellIndex }}; }}
        function clearSel() {{
            tbl.querySelectorAll('td.sel').forEach(el => el.classList.remove('sel', 'sel-t', 'sel-b', 'sel-l', 'sel-r'));
        }}

        function posFloatTip(x, y) {{
            if (!floatTip || floatTip.style.display === 'none') return;
            const left = Math.min(x + 14, window.innerWidth - floatTip.offsetWidth - 10);
            const top = Math.min(y + 18, window.innerHeight - floatTip.offsetHeight - 10);
            floatTip.style.left = Math.max(6, left) + 'px';
            floatTip.style.top = Math.max(6, top) + 'px';
        }}

        document.addEventListener('mousemove', (e) => {{
            lastMouseX = e.clientX;
            lastMouseY = e.clientY;
            if (isDown && floatTip && floatTip.style.display !== 'none') {{
                posFloatTip(lastMouseX, lastMouseY);
            }}
        }});

        function getSelectedTSV() {{
            if (!selBounds) return "";
            let lines = [];
            for (let r = selBounds.rMin; r <= selBounds.rMax; r++) {{
                const row = tbl.rows[r];
                if (!row) continue;
                let vals = [];
                for (let c = selBounds.cMin; c <= selBounds.cMax; c++) {{
                    if (row.cells[c]) vals.push(row.cells[c].innerText.trim());
                }}
                lines.push(vals.join("\\t"));
            }}
            return lines.join("\\n");
        }}

        function execCopyText(text, tipMsg) {{
            if (!text) return;
            const ta = document.createElement("textarea");
            ta.value = text;
            document.body.appendChild(ta);
            ta.select();
            document.execCommand("copy");
            document.body.removeChild(ta);
            if (tipMsg) {{
                const old = sbar.innerHTML;
                sbar.innerHTML = `<span style="color:#15803d; font-weight:bold;">✅ ${{tipMsg}}</span>`;
                setTimeout(() => {{ sbar.innerHTML = old; }}, 1500);
            }}
        }}

        function copyAllTable() {{
            let lines = [];
            for (let r = 0; r < tbl.rows.length; r++) {{
                let vals = [];
                for (let c = 0; c < tbl.rows[r].cells.length; c++) {{
                    vals.push(tbl.rows[r].cells[c].innerText.trim());
                }}
                lines.push(vals.join("\\t"));
            }}
            execCopyText(lines.join("\\n"), "已复制整张表格（含表头），可直接粘贴到 Excel！");
        }}

        function copySelNow() {{
            const tsv = getSelectedTSV();
            if (tsv) execCopyText(tsv, "已复制选中区域，可直接粘贴到 Excel！");
        }}

        function updateSum() {{
            const sels = Array.from(tbl.querySelectorAll('td.sel'));
            let nums = [];
            sels.forEach(td => {{
                if (td.dataset.num === "1") {{
                    const v = parseFloat(td.innerText.replace(/[,%]/g, ''));
                    if (!isNaN(v)) nums.push(v);
                }}
            }});
            const btn1 = '<button class="cp-btn" onclick="copySelNow()">📋 复制选中</button>';
            const btn2 = '<button class="cp-btn" style="background:#475569;" onclick="copyAllTable()">复制整表</button>';
            const rightHtml = `<div>${{btn1}} ${{btn2}}</div>`;
            if (nums.length > 0) {{
                const sum = nums.reduce((a, b) => a + b, 0);
                const avg = sum / nums.length;
                const sumStr = Number(sum.toFixed(2));
                const avgStr = Number(avg.toFixed(2));
                sbar.innerHTML = `<span>📊 选区汇总 ｜ 计数：<b>${{nums.length}}</b> ｜ 总和：<b class="sum-highlight">${{sumStr}}</b> ｜ 平均：<b>${{avgStr}}</b></span>${{rightHtml}}`;
                if (floatTip && sels.length > 1) {{
                    floatTip.innerHTML = `计数: <b>${{nums.length}}</b> ｜ 总和: <b style="color:#4ade80; font-size:13.5px;">${{sumStr}}</b> ｜ 平均: <b>${{avgStr}}</b>`;
                    floatTip.style.display = 'block';
                    posFloatTip(lastMouseX, lastMouseY);
                }} else if (floatTip) {{
                    floatTip.style.display = 'none';
                }}
            }} else if (sels.length > 0) {{
                sbar.innerHTML = `<span>已选中 ${{sels.length}} 个单元格（按 Ctrl+C 复制）</span>${{rightHtml}}`;
                if (floatTip) floatTip.style.display = 'none';
            }}
        }}

        function selectRange(c1, c2) {{
            clearSel();
            const rMin = Math.min(c1.r, c2.r), rMax = Math.max(c1.r, c2.r);
            const cMin = Math.min(c1.c, c2.c), cMax = Math.max(c1.c, c2.c);
            selBounds = {{ rMin, rMax, cMin, cMax }};
            for (let r = rMin; r <= rMax; r++) {{
                const row = tbl.rows[r];
                if (!row) continue;
                for (let c = cMin; c <= cMax; c++) {{
                    const cell = row.cells[c];
                    if (!cell) continue;
                    cell.classList.add('sel');
                    if (r === rMin) cell.classList.add('sel-t');
                    if (r === rMax) cell.classList.add('sel-b');
                    if (c === cMin) cell.classList.add('sel-l');
                    if (c === cMax) cell.classList.add('sel-r');
                }}
            }}
            updateSum();
        }}

        const resetAll = () => {{
            if (floatTip) floatTip.style.display = 'none';
            isDown = false; dragReady = false; startCell = null; selBounds = null; clearSel();
            const btnAll = '<button class="cp-btn" onclick="copyAllTable()">📋 复制整表</button>';
            sbar.innerHTML = '<span>💡 鼠标拖选格子自动算<b>总和/平均/计数</b>，按 <b>Ctrl+C</b> 可直接复制到 Excel</span><div>' + btnAll + '</div>';
        }};

        tbl.addEventListener('mousedown', (e) => {{
            if (e.button !== 0) return;
            const td = e.target.closest('td');
            if (!td) return;
            e.preventDefault();
            document.getElementById('wrapBox').focus({{ preventScroll: true }});
            isDown = true;
            dragReady = false;
            startCell = getCoords(td);
            selectRange(startCell, startCell);
            setTimeout(() => {{ if (isDown) dragReady = true; }}, 80);
        }});

        tbl.addEventListener('mouseover', (e) => {{
            if (!isDown || !dragReady || !startCell) return;
            if (e.buttons !== 1) {{ isDown = false; dragReady = false; return; }}
            const td = e.target.closest('td');
            if (!td) return;
            selectRange(startCell, getCoords(td));
        }});

        const stopDrag = () => {{ isDown = false; dragReady = false; }};
        document.addEventListener('mouseup', stopDrag);
        window.addEventListener('mouseup', stopDrag);
        window.addEventListener('blur', resetAll);
        document.addEventListener('mousedown', (e) => {{
            if (!e.target.closest('#grid') && !e.target.closest('#sbar')) resetAll();
        }});

        document.addEventListener('keydown', (e) => {{
            if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'c') {{
                const tsv = getSelectedTSV();
                if (tsv) {{
                    e.preventDefault();
                    execCopyText(tsv, "已复制选中单元格，可直接粘贴到 Excel！");
                }}
            }}
        }});

        let sortDir = {{}};
        function sortTbl(colIdx) {{
            const tbody = tbl.tBodies[0];
            const rows = Array.from(tbody.rows);
            const asc = !sortDir[colIdx];
            sortDir[colIdx] = asc;
            rows.sort((a, b) => {{
                const va = a.cells[colIdx].innerText.replace(/%/g, '').trim();
                const vb = b.cells[colIdx].innerText.replace(/%/g, '').trim();
                const na = parseFloat(va), nb = parseFloat(vb);
                if (!isNaN(na) && !isNaN(nb)) return asc ? na - nb : nb - na;
                return asc ? va.localeCompare(vb, 'zh') : vb.localeCompare(va, 'zh');
            }});
            rows.forEach(r => tbody.appendChild(r));
        }}

        let isFull = false;
        function toggleFullScreen() {{
            const iframe = window.frameElement;
            const btn = document.getElementById('fsBtn');
            const scrollBox = document.querySelector('.tbl-scroll');
            const pDoc = window.parent.document;
            const sidebar = pDoc.querySelector('section[data-testid="stSidebar"]');
            const mainBlock = pDoc.querySelector('.block-container');
            const hdr = pDoc.querySelector('header[data-testid="stHeader"]');
            if (!iframe) return;
            isFull = !isFull;

            const oldBar = pDoc.getElementById('fs-inline-filter-css');
            if (oldBar) oldBar.remove();

            if (isFull) {{
                iframe.dataset.origH = iframe.style.height || iframe.getAttribute('height') || '';
                if (sidebar) sidebar.style.setProperty('display', 'none', 'important');
                if (hdr) hdr.style.setProperty('display', 'none', 'important');
                if (mainBlock) {{
                    mainBlock.style.setProperty('max-width', '100%', 'important');
                    mainBlock.style.setProperty('padding', '4px 10px 0 10px', 'important');
                }}
                const st = pDoc.createElement('style');
                st.id = 'fs-inline-filter-css';
                st.textContent = `
                    .block-container [data-testid="stRadio"],
                    .block-container [data-testid="stAlert"] { display: none !important; }
                    .block-container [data-testid="stHorizontalBlock"]:has([data-testid="stSelectbox"], [data-testid="stMultiSelect"]) {
                        position: fixed !important;
                        top: 6px !important;
                        left: 225px !important;
                        width: 540px !important;
                        z-index: 999999 !important;
                        gap: 6px !important;
                        background: transparent !important;
                    }
                    .block-container [data-testid="stHorizontalBlock"]:has([data-testid="stSelectbox"], [data-testid="stMultiSelect"]) label {
                        display: none !important;
                    }
                    .block-container [data-testid="stHorizontalBlock"]:has([data-testid="stSelectbox"], [data-testid="stMultiSelect"]) div[data-baseweb="select"] > div {
                        min-height: 24px !important;
                        height: 24px !important;
                        font-size: 11.5px !important;
                        padding-top: 0 !important;
                        padding-bottom: 0 !important;
                    }
                `;
                pDoc.head.appendChild(st);

                const targetH = Math.max(540, window.parent.innerHeight - 22);
                iframe.style.height = targetH + 'px';
                if (scrollBox) scrollBox.style.maxHeight = (targetH - 64) + 'px';
                if (btn) {{
                    btn.textContent = '✕ 退出 (Esc)';
                    btn.style.background = '#dc2626';
                    btn.style.padding = '1px 7px';
                    btn.style.fontSize = '11px';
                }}
            }} else {{
                if (sidebar) sidebar.style.removeProperty('display');
                if (hdr) hdr.style.removeProperty('display');
                if (mainBlock) {{
                    mainBlock.style.removeProperty('max-width');
                    mainBlock.style.removeProperty('padding');
                }}
                if (iframe.dataset.origH) {{
                    iframe.style.height = iframe.dataset.origH.includes('px') ? iframe.dataset.origH : (iframe.dataset.origH + 'px');
                }}
                if (scrollBox) scrollBox.style.maxHeight = '{exact_height - 64}px';
                if (btn) {{
                    btn.textContent = '⛶ 全屏查看';
                    btn.style.background = '#0f172a';
                    btn.style.padding = '2px 10px';
                    btn.style.fontSize = '12px';
                }}
            }}
        }}

        document.addEventListener('keydown', (e) => {{
            if (e.key === 'Escape' && isFull) toggleFullScreen();
        }});


    </script>
    </body>
    </html>
    """
    st.components.v1.html(html_code, height=exact_height + 6)

if df.empty:
    st.info("👋 暂无数据！请点击左侧边栏底部【🔄 谷歌表格同步设置】粘贴表格链接并同步，或展开【📥 本地表格补充导入】上传 Excel。")
else:
    df, bj_today_dt, daily_summary = prepare_clean_df(df, fan_price, bj_today_str)

    if view_tab == "📊 每日数据统计表":
        quick_range = st.radio(
            "⏱️ 快捷时间范围：",
            ["当天数据", "近3天", "近7天", "近15天", "近30天", "当月", "全部历史", "自选多日"],
            horizontal=True,
            key="fan_quick_range"
        )
        all_dates_list = list(daily_summary['当天日期'].unique())
        f1, f2, f3 = st.columns([3.6, 3.2, 3.2])
        with f1:
            if quick_range == "自选多日":
                default_sel = [bj_today_str] if bj_today_str in all_dates_list else (all_dates_list[:1] if all_dates_list else [])
                sel_multi_dates = st.multiselect("勾选任意多天日期（支持多选）：", all_dates_list, default=default_sel, key="d_multi_dt")
            elif quick_range == "当天数据":
                default_dt_list = [bj_today_str] + [d for d in all_dates_list if d != bj_today_str] if bj_today_str in all_dates_list else all_dates_list
                sel_single_dt = st.selectbox("选择单日日期：", default_dt_list, key="d_single_dt")
            else:
                st.markdown(f"<div style='padding-top:28px; color:#1f77b4; font-weight:600; font-size:14px;'>📅 当前统计范围：{quick_range}（截止 {bj_today_str}）</div>", unsafe_allow_html=True)
        with f2:
            sel_d_ch = st.selectbox("筛选渠道（仅自己可见）：", ["全部渠道"] + list(daily_summary['channel'].unique()), key="d_ch")
        with f3:
            op_opts = daily_summary['operator_name'].unique() if sel_d_ch == "全部渠道" else daily_summary[daily_summary['channel'] == sel_d_ch]['operator_name'].unique()
            sel_d_op = st.selectbox("筛选打手（仅自己可见）：", ["全部打手"] + list(op_opts), key="d_op")

        sub_raw = df.copy()
        if quick_range == "当天数据":
            sub_raw = sub_raw[sub_raw['当天日期'] == sel_single_dt]
        elif quick_range == "自选多日":
            sub_raw = sub_raw[sub_raw['当天日期'].isin(sel_multi_dates)]
        elif quick_range == "近3天":
            sub_raw = sub_raw[sub_raw['record_date'] >= (bj_today_dt - timedelta(days=2))]
        elif quick_range == "近7天":
            sub_raw = sub_raw[sub_raw['record_date'] >= (bj_today_dt - timedelta(days=6))]
        elif quick_range == "近15天":
            sub_raw = sub_raw[sub_raw['record_date'] >= (bj_today_dt - timedelta(days=14))]
        elif quick_range == "近30天":
            sub_raw = sub_raw[sub_raw['record_date'] >= (bj_today_dt - timedelta(days=29))]
        elif quick_range == "当月":
            sub_raw = sub_raw[sub_raw['record_date'] >= bj_today_dt.replace(day=1)]

        if sel_d_ch != "全部渠道":
            sub_raw = sub_raw[sub_raw['channel'] == sel_d_ch]
        if sel_d_op != "全部打手":
            sub_raw = sub_raw[sub_raw['operator_name'] == sel_d_op]

        if quick_range == "当天数据":
            show_d = group_and_calc(sub_raw, ['当天日期', 'channel', 'operator_name', 'method'], fan_price).sort_values(by='客损', ascending=False)
            render_native_fast_table(show_d, max_rows=2000, tbl_id="tab1_single", show_summary=True)
        else:
            st.markdown(f"#### 📊 {quick_range} · 渠道-打手-姿势周期总汇总")
            period_agg = group_and_calc(sub_raw, ['channel', 'operator_name', 'method'], fan_price).sort_values(by='客损', ascending=False)
            render_native_fast_table(period_agg, max_rows=2000, tbl_id="tab1_period_sum", show_summary=True)
            st.divider()
            st.markdown(f"#### 📅 {quick_range} · 每日带日期明细")
            daily_agg = group_and_calc(sub_raw, ['当天日期', 'channel', 'operator_name', 'method'], fan_price).sort_values(by=['当天日期', '客损'], ascending=[False, False])
            render_native_fast_table(daily_agg, max_rows=3000, tbl_id="tab1_daily_list", show_summary=False)

    elif view_tab == "🏆 粉商汇总":
        ch_range = st.radio(
            "⏱️ 粉商汇总统计周期：",
            ["全部历史", "当月", "近3天", "近7天", "近15天", "近30天"],
            horizontal=True,
            key="ch_quick_range"
        )
        sub_ch = df.copy()
        if ch_range == "当月": sub_ch = sub_ch[sub_ch['record_date'] >= bj_today_dt.replace(day=1)]
        elif ch_range == "近3天": sub_ch = sub_ch[sub_ch['record_date'] >= (bj_today_dt - timedelta(days=2))]
        elif ch_range == "近7天": sub_ch = sub_ch[sub_ch['record_date'] >= (bj_today_dt - timedelta(days=6))]
        elif ch_range == "近15天": sub_ch = sub_ch[sub_ch['record_date'] >= (bj_today_dt - timedelta(days=14))]
        elif ch_range == "近30天": sub_ch = sub_ch[sub_ch['record_date'] >= (bj_today_dt - timedelta(days=29))]

        ch_sum = group_and_calc(sub_ch, ['channel'], fan_price).sort_values(by='客损', ascending=False)
        render_native_fast_table(ch_sum, max_rows=1000, tbl_id="tab3", show_summary=True)
        if ch_range in ["近3天", "近7天", "近15天", "近30天"]:
            st.divider()
            st.markdown(f"#### 📅 {ch_range} · 渠道每日带日期明细")
            ch_daily = group_and_calc(sub_ch, ['当天日期', 'channel'], fan_price).sort_values(by=['当天日期', '客损'], ascending=[False, False])
            render_native_fast_table(ch_daily, max_rows=2000, tbl_id="tab3_daily", show_summary=False)

    elif view_tab == "🏅 倍数排行榜":
        rank_period = st.radio("📊 选择排行榜周期（严格按北京时间计算）：", ["近30天排行", "15天排行", "7天排行", "3天排行"], horizontal=True, key="rank_p")
        days_map = {"近30天排行": 29, "15天排行": 14, "7天排行": 6, "3天排行": 2}
        min_fans_map = {"近30天排行": 2000, "15天排行": 1000, "7天排行": 500, "3天排行": 1}
        min_req = min_fans_map[rank_period]
        df_rank = df[df['record_date'] >= (bj_today_dt - timedelta(days=days_map[rank_period]))]

        def build_rank_table(group_cols):
            r_agg = df_rank.groupby(group_cols, as_index=False).agg(粉量=('fans', 'sum'), 三充=('third_pay', 'sum'), 总客损=('customer_loss', 'sum'))
            r_agg = r_agg[(r_agg['总客损'] > 0) & (r_agg['粉量'] >= min_req)].copy()
            r_agg['总客损'] = r_agg['总客损'].round(0).astype(int)
            r_agg['三单客损'] = (r_agg['总客损'] / r_agg['三充'].replace(0, pd.NA)).fillna(0).round(0).astype(int)
            res_cost = r_agg['粉量'] * fan_price
            r_agg['倍数'] = (r_agg['总客损'] / res_cost.replace(0, pd.NA)).fillna(0).round(1)
            r_agg = r_agg.sort_values(by=['倍数', '总客损'], ascending=[False, False]).reset_index(drop=True)
            r_agg.insert(0, '排名', range(1, len(r_agg) + 1))
            return r_agg[['排名'] + group_cols + ['粉量', '总客损', '三单客损', '倍数']]

        st.caption(f"📌 当前【{rank_period}】（截止北京时间 {bj_today_str}）上榜门槛：**粉量 ≥ {min_req}**（0客损自动剔除）")
        st.markdown(f"#### 🏆 渠道排行榜（{rank_period}）")
        render_native_fast_table(build_rank_table(['channel']), max_rows=1000, tbl_id="tab4_ch", show_summary=False)

        st.divider()
        col_r1, col_r2 = st.columns([6, 4])
        with col_r1: st.markdown(f"#### 🎯 打手排行榜（{rank_period}）")
        with col_r2: sel_r_ch = st.selectbox("按渠道筛选打手榜（仅自己可见）：", ["全部渠道"] + list(df_rank['channel'].unique()), key="r_ch_filter")
        op_rank_df = build_rank_table(['channel', 'operator_name', 'method'])
        if sel_r_ch != "全部渠道":
            op_rank_df = op_rank_df[op_rank_df['channel'] == sel_r_ch].reset_index(drop=True)
            op_rank_df['排名'] = range(1, len(op_rank_df) + 1)
        render_native_fast_table(op_rank_df, max_rows=1000, tbl_id="tab4_op", show_summary=False)
    elif view_tab == "🧮 排粉模拟器":
        st.markdown("#### 🧮 排粉模拟器（粘贴今日排粉组合，一键透视过去 3天 / 7天 / 15天 / 30天 历史表现）")
        sel_windows = st.multiselect(
            "选择要对比的历史周期（默认 3天、7天，可按需添加 15天/30天）：",
            ["3天", "7天", "15天", "30天"],
            default=["3天", "7天"],
            key="sim_win_sel"
        )
        st.caption("🎨 表头颜色分区提示：🔵**3天** ｜ 🟢**7天** ｜ 🟡**15天** ｜ 🟣**30天**，不限粘贴条数，粘贴后点击下方蓝色按钮即可出表。")

        def clear_sim_callback():
            st.session_state["sim_paste_box"] = ""
            st.session_state["sim_active_text"] = ""

        sim_raw = st.text_area(
            "直接从表格复制【渠道  打手】两列粘贴到下方（支持 Tab 分隔或空格分隔，每行一组）：",
            height=260,
            placeholder="例如：\n懂\t叶安\n阿索洛\t小七\n七百万\t阿杰\n（支持一次性粘贴几十、几百甚至上千条组合...）",
            key="sim_paste_box"
        )

        b_col1, b_col2, b_col3 = st.columns([2.5, 1.5, 6.0])
        with b_col1:
            run_sim_btn = st.button("🔍 开始匹配搜索", type="primary", use_container_width=True, key="run_sim_search")
        with b_col2:
            st.button("🗑️ 清空重贴", use_container_width=True, key="clear_sim_box", on_click=clear_sim_callback)

        if run_sim_btn:
            st.session_state["sim_active_text"] = sim_raw

        active_text = st.session_state.get("sim_active_text", "")
        if active_text.strip() and sel_windows:
            import re
            pairs = []
            for line in active_text.strip().split('\n'):
                parts = [p.strip() for p in (line.split('\t') if '\t' in line else re.split(r'\s+', line.strip())) if p.strip()]
                if len(parts) >= 2:
                    pairs.append((parts[0], parts[1]))
            if not pairs:
                st.warning("⚠️ 未识别到有效的【渠道 打手】两列数据，请确保每行包含这两项。")
            else:
                st.success(f"✅ 已成功识别 **{len(pairs)}** 组【渠道+打手】排粉组合，对比结果如下：")
                base_sim = pd.DataFrame(pairs, columns=["渠道", "打手"])
                win_days = {"3天": 2, "7天": 6, "15天": 14, "30天": 29}
                out_df = base_sim.copy()
                tot_summaries = []

                for w_label in sel_windows:
                    sub_d = df[df['record_date'] >= (bj_today_dt - timedelta(days=win_days[w_label]))]
                    agg = sub_d.groupby(['channel', 'operator_name'], as_index=False).agg(
                        _fans=('fans', 'sum'), _dl=('downloads', 'sum'), _p1=('first_pay', 'sum'),
                        _bp1=('big_first_pay', 'sum'), _p3=('third_pay', 'sum'), _bp3=('big_third_pay', 'sum'),
                        _loss=('customer_loss', 'sum')
                    )
                    m = base_sim.merge(agg, left_on=["渠道", "打手"], right_on=["channel", "operator_name"], how="left").fillna(0)
                    cost_s = m['_fans'] * fan_price
                    out_df[f"{w_label}粉量"] = m['_fans'].astype(int)
                    out_df[f"{w_label}大首冲"] = (m['_bp1'] / m['_p1'].replace(0, pd.NA) * 100).fillna(0).round(0).astype(int)
                    out_df[f"{w_label}三单成本"] = (cost_s / m['_p3'].replace(0, pd.NA)).fillna(0).round(0).astype(int)
                    out_df[f"{w_label}总客损"] = m['_loss'].round(0).astype(int)
                    out_df[f"{w_label}大三单"] = (m['_bp3'] / m['_p3'].replace(0, pd.NA) * 100).fillna(0).round(0).astype(int)
                    out_df[f"{w_label}资源倍数"] = (m['_loss'] / cost_s.replace(0, pd.NA)).fillna(0).round(1)

                    sf = int(m['_fans'].sum())
                    sp1, sbp1 = int(m['_p1'].sum()), int(m['_bp1'].sum())
                    sp3, sbp3 = int(m['_p3'].sum()), int(m['_bp3'].sum())
                    sloss = int(round(float(m['_loss'].sum())))
                    scost = sf * fan_price
                    smult = round(sloss / scost, 1) if scost > 0 else 0.0
                    tot_summaries.append(
                        f"**【近{w_label}组合总计】** 粉量 **{sf}** ｜ 大首冲 **{int(round(sbp1/sp1*100)) if sp1>0 else 0}%** ｜ "
                        f"三单成本 **{int(round(scost/sp3)) if sp3>0 else 0}** ｜ 总客损 **{sloss}** ｜ "
                        f"大三单 **{int(round(sbp3/sp3*100)) if sp3>0 else 0}%** ｜ 资源倍数 **{smult}**"
                    )

                for line_info in tot_summaries:
                    st.info(line_info)
                render_native_fast_table(out_df, max_rows=5000, tbl_id="tab5_sim", show_summary=False)


    @st.cache_data(ttl=60)
    def get_ai_memories():
        res = supabase.table("ai_memory").select("id, rule_text").order("id", desc=False).execute()
        return res.data if res.data else []

    if "ai_win_open" not in st.session_state:
        st.session_state.ai_win_open = False
    if "ai_win_size" not in st.session_state:
        st.session_state.ai_win_size = "S"

    @st.fragment
    def render_floating_ai_widget():
        memories = get_ai_memories()
        sz_cfg = {"S": (450, 270), "M": (660, 440), "L": (900, 580)}
        cur_w, cur_chat_h = sz_cfg.get(st.session_state.ai_win_size, (450, 270))
        st.markdown(f'<div class="ai-win-anchor" data-w="{cur_w}"></div>', unsafe_allow_html=True)

        if not st.session_state.ai_win_open:
            if st.button("💬 展开 AI 客服", type="primary", key="open_ai_btn"):
                st.session_state.ai_win_open = True
                st.rerun()
        else:
            with st.container(border=True):
                st.markdown("**🤖 智能助手**")
                b_s, b_m, b_l, h2, h3 = st.columns(5)
                with b_s:
                    if st.button("小", key="ai_sz_s", use_container_width=True):
                        st.session_state.ai_win_size = "S"; st.rerun()
                with b_m:
                    if st.button("中", key="ai_sz_m", use_container_width=True):
                        st.session_state.ai_win_size = "M"; st.rerun()
                with b_l:
                    if st.button("大", key="ai_sz_l", use_container_width=True):
                        st.session_state.ai_win_size = "L"; st.rerun()
                with h2:
                    if st.button("清空", key="clear_chat_btn", use_container_width=True):
                        st.session_state.messages = [{"role": "assistant", "content": f"对话已清空！已加载 {len(memories)} 条团队经验。"}]
                        st.rerun()
                with h3:
                    if st.button("收起", key="min_ai_btn", use_container_width=True):
                        st.session_state.ai_win_open = False
                        st.rerun()


                with st.expander(f"🧠 团队经验库 ({len(memories)}条)", expanded=False):
                    new_rule = st.text_input("输入新经验让 AI 永久记住：", placeholder="例如：三单客损超4500预警停量", key="teach_ai_input")
                    if st.button("➕ 永久记住此经验", use_container_width=True):
                        if new_rule.strip():
                            supabase.table("ai_memory").insert({"rule_text": new_rule.strip()}).execute()
                            get_ai_memories.clear()
                            st.rerun()
                    if memories:
                        for m in memories:
                            mc1, mc2 = st.columns([8.5, 1.5])
                            mc1.caption(f"• {m['rule_text']}")
                            if mc2.button("×", key=f"del_mem_{m['id']}"):
                                supabase.table("ai_memory").delete().eq("id", m["id"]).execute()
                                get_ai_memories.clear()
                                st.rerun()

                if "messages" not in st.session_state:
                    st.session_state.messages = [{"role": "assistant", "content": f"你好！当前北京时间 **{bj_clock_str}**，已加载 **{len(memories)}** 条团队经验。点右上角 **小 / 中 / 大** 可原生切换窗口尺寸！"}]

                chat_box = st.container(height=cur_chat_h)
                for msg in st.session_state.messages:
                    chat_box.chat_message(msg["role"]).write(msg["content"])



                if prompt := st.chat_input("提问分析，或输入【记住：...】教我", key="float_ai_input"):
                    st.session_state.messages.append({"role": "user", "content": prompt})
                    chat_box.chat_message("user").write(prompt)

                    if prompt.strip().startswith(("记住", "学习", "规则")):
                        clean_rule = prompt.strip().lstrip("记住学习规则：: ").strip()
                        if clean_rule:
                            supabase.table("ai_memory").insert({"rule_text": clean_rule}).execute()
                            get_ai_memories.clear()
                            reply = f"✅ **已永久学习并同步给全团队！**\n经验：**“{clean_rule}”**"
                            chat_box.chat_message("assistant").write(reply)
                            st.session_state.messages.append({"role": "assistant", "content": reply})
                            st.rerun()

                    with chat_box.chat_message("assistant"):
                        with st.spinner("正在全库检索全部明细数据并分析..."):
                            try:
                                b_url = ("https://openrouter." + "ai/api/v1") if "OpenRouter" in ai_provider else (("https://api." + "groq" + ".com/openai/v1") if "Groq" in ai_provider else ("https://api." + "deepseek" + ".com"))
                                m_name = "deepseek/deepseek-chat" if "OpenRouter" in ai_provider else ("openai/gpt-oss-120b" if "Groq" in ai_provider else "deepseek-chat")
                                client = OpenAI(api_key=ai_api_key, base_url=b_url)

                                daily_tot = daily_summary.groupby('当天日期', as_index=False).agg(进粉=('进粉','sum'), 下载=('下载','sum'), 首充=('首充','sum'), 大首充=('大首充','sum'), 一单=('一单','sum'), 三充=('三充','sum'), 大三充=('大三充','sum'), 客损=('客损','sum'), 资源费=('资源费','sum')).sort_values('当天日期', ascending=False)
                                daily_tot['三单客损'] = (daily_tot['客损'] / daily_tot['三充'].replace(0, pd.NA)).fillna(0).round(0).astype(int)
                                daily_tot['倍数'] = (daily_tot['客损'] / daily_tot['资源费'].replace(0, pd.NA)).fillna(0).round(1)

                                all_ch_tot = daily_summary.groupby('channel', as_index=False).agg(进粉=('进粉','sum'), 下载=('下载','sum'), 首充=('首充','sum'), 大首充=('大首充','sum'), 三充=('三充','sum'), 大三充=('大三充','sum'), 客损=('客损','sum'), 资源费=('资源费','sum')).sort_values('客损', ascending=False)
                                all_ch_tot['倍数'] = (all_ch_tot['客损'] / all_ch_tot['资源费'].replace(0, pd.NA)).fillna(0).round(1)

                                all_op_tot = daily_summary.groupby(['channel', 'operator_name', 'method'], as_index=False).agg(进粉=('进粉','sum'), 下载=('下载','sum'), 首充=('首充','sum'), 大首充=('大首充','sum'), 三充=('三充','sum'), 大三充=('大三充','sum'), 客损=('客损','sum'), 资源费=('资源费','sum')).sort_values('客损', ascending=False)
                                all_op_tot['三单客损'] = (all_op_tot['客损'] / all_op_tot['三充'].replace(0, pd.NA)).fillna(0).round(0).astype(int)
                                all_op_tot['倍数'] = (all_op_tot['客损'] / all_op_tot['资源费'].replace(0, pd.NA)).fillna(0).round(1)

                                import re
                                day_nums = re.findall(r'(\d{1,2})[号日]', prompt)
                                matched_rows = [daily_summary[daily_summary['当天日期'].str.endswith(f"-{d.zfill(2)}")] for d in day_nums]
                                matched_rows += [daily_summary[daily_summary['channel'] == c].head(120) for c in daily_summary['channel'].unique() if str(c) in prompt]
                                matched_rows += [daily_summary[daily_summary['operator_name'] == o].head(120) for o in daily_summary['operator_name'].unique() if len(str(o)) >= 2 and str(o) in prompt]

                                drill_text = ""
                                if matched_rows:
                                    drill_df = pd.concat(matched_rows).drop_duplicates().head(250)
                                    if not drill_df.empty:
                                        drill_text = f"\n【针对提问提取的原始每日明细】：\n{drill_df[['当天日期','channel','operator_name','method','进粉','下载','首充','大首充','大首充占比(%)','三充','大三充','大三充占比(%)','客损','资源费','三单客损','预估资源倍数']].to_csv(index=False)}"

                                mem_text = "\n".join([f"{idx+1}. {m['rule_text']}" for idx, m in enumerate(memories)]) if memories else "暂无额外经验"
                                sys_instruction = f"你是拥有全库数据权限的专业渠道投放数据分析师。公式：资源费=进粉*粉单价，预估资源倍数=客损/资源费(1位小数)，三单客损=客损/三充(取整)，大首充/大三充指年龄大于23岁(24岁及以上)。\n【全团队共同灌输的核心业务经验】：\n{mem_text}"
                                ctx = f"粉单价：{fan_price} | 当前北京时间：{bj_clock_str}\n【全库每日大盘汇总】：\n{daily_tot.to_csv(index=False)}\n【全库渠道汇总】：\n{all_ch_tot.to_csv(index=False)}\n【全库打手姿势前150】：\n{all_op_tot.head(150).to_csv(index=False)}{drill_text}"

                                res = client.chat.completions.create(model=m_name, messages=[{"role": "system", "content": sys_instruction}, {"role": "user", "content": f"{ctx}\n\n问题：{prompt}"}])
                                reply = res.choices[0].message.content
                                st.write(reply)
                                st.session_state.messages.append({"role": "assistant", "content": reply})
                            except Exception as e:
                                st.error(f"调用出错：{e}")

    render_floating_ai_widget()
    st.components.v1.html("""
    <script>
    (function() {
        const doc = window.parent.document;
        if (!doc.getElementById('ai-compact-css')) {
            const stTag = doc.createElement('style');
            stTag.id = 'ai-compact-css';
            stTag.textContent = `
                .ai-float-box { background-color: #ffffff !important; height: auto !important; }
                .ai-float-box p, .ai-float-box li, .ai-float-box div[data-testid="stMarkdownContainer"] {
                    font-size: 13px !important; line-height: 1.45 !important; margin-bottom: 4px !important;
                }
                .ai-float-box h1, .ai-float-box h2, .ai-float-box h3, .ai-float-box h4 {
                    font-size: 14px !important; margin: 6px 0 4px 0 !important;
                }
                .ai-float-box table { font-size: 12px !important; }
                .ai-float-box [data-testid="stChatMessage"] { padding: 6px 8px !important; gap: 6px !important; }
                .ai-float-box [data-testid="stChatMessageAvatarUser"],
                .ai-float-box [data-testid="stChatMessageAvatarAssistant"] { width: 24px !important; height: 24px !important; }
            `;
            doc.head.appendChild(stTag);
        }

        setInterval(() => {
            const winMarker = doc.querySelector('.ai-win-anchor');
            if (winMarker) {
                const targetEl = winMarker.closest('div[data-testid="stElementContainer"]').nextElementSibling;
                const reqW = winMarker.getAttribute('data-w') || '450';
                if (targetEl) {
                    const isBtnOnly = targetEl.querySelector('button') && !targetEl.querySelector('textarea');
                    if (isBtnOnly) {
                        if (!targetEl.dataset.floatReady) {
                            targetEl.dataset.floatReady = "true";
                            Object.assign(targetEl.style, {
                                position: "fixed", bottom: "90px", right: "24px", zIndex: "99999", width: "auto"
                            });
                        }
                    } else {
                        targetEl.classList.add('ai-float-box');
                        if (targetEl.dataset.curW !== reqW) {
                            targetEl.dataset.curW = reqW;
                            targetEl.style.width = reqW + "px";
                            targetEl.style.left = "auto";
                            targetEl.style.right = "24px";
                        }
                        if (!targetEl.dataset.floatReady) {
                            targetEl.dataset.floatReady = "true";
                            Object.assign(targetEl.style, {
                                position: "fixed", bottom: "24px", right: "24px", zIndex: "99999",
                                maxWidth: "94vw", maxHeight: "92vh", backgroundColor: "#ffffff",
                                borderRadius: "12px", boxShadow: "0 10px 35px rgba(0,0,0,0.25)",
                                border: "1px solid #cbd5e1", overflowY: "auto", overflowX: "hidden",
                                paddingTop: "28px"
                            });
                            const topBar = doc.createElement('div');
                            Object.assign(topBar.style, {
                                position: 'absolute', top: '0', left: '0', right: '0', height: '26px',
                                backgroundColor: '#f1f5f9', borderBottom: '1px solid #e2e8f0',
                                display: 'flex', alignItems: 'center', padding: '0 10px',
                                cursor: 'move', userSelect: 'none', zIndex: '20', fontSize: '12px', color: '#475569'
                            });
                            topBar.textContent = '✥ 按住此处拖动窗口';
                            targetEl.appendChild(topBar);

                            let dragging = false, sx = 0, sy = 0, ol = 0, ot = 0;
                            topBar.addEventListener("mousedown", (e) => {
                                dragging = true;
                                const r = targetEl.getBoundingClientRect();
                                targetEl.style.left = r.left + "px"; targetEl.style.top = r.top + "px";
                                targetEl.style.right = "auto"; targetEl.style.bottom = "auto";
                                sx = e.clientX; sy = e.clientY; ol = r.left; ot = r.top; e.preventDefault();
                            });
                            doc.addEventListener("mousemove", (e) => {
                                if (!dragging) return;
                                targetEl.style.left = Math.min(Math.max(0, ol + e.clientX - sx), window.parent.innerWidth - 100) + "px";
                                targetEl.style.top = Math.min(Math.max(0, ot + e.clientY - sy), window.parent.innerHeight - 60) + "px";
                            });
                            doc.addEventListener("mouseup", () => { dragging = false; });
                        }
                    }
                }
            }
        }, 300);
    })();
    </script>
    """, height=0, width=0)

