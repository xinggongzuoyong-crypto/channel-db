import re
import urllib.parse
import pandas as pd
from datetime import datetime, timedelta
from supabase import create_client

SUPABASE_URL = "https://" + "lbaipxnqteebcfdiyrkp" + ".supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxiYWlweG5xdGVlYmNmZGl5cmtwIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc2NzU2ODMsImV4cCI6MjExMzI1MTY4M30.xBTOMcvM2iWN9N2YcuRX9Sd8f9jGiTTHfblBXUpKul4"

def run_sync(custom_url=None):
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    
    if not custom_url:
        cfg = supabase.table("app_config").select("sheet_url").eq("id", 1).execute()
        if not cfg.data or not cfg.data[0].get("sheet_url"):
            return 0, "尚未在网页设置谷歌表格链接"
        custom_url = cfg.data[0]["sheet_url"].strip()

    id_match = re.search(r'/d/([a-zA-Z0-9-_]+)', custom_url)
    if not id_match:
        return 0, "链接格式不对，请确保复制完整的谷歌表格网址"
    sheet_id = id_match.group(1)

    gid_match = re.search(r'gid=(\d+)', custom_url)
    gid = gid_match.group(1) if gid_match else "0"
    csv_url = "https://docs." + "google" + ".com/spreadsheets/d/" + f"{sheet_id}/export?format=csv&gid={gid}"
    
    raw_df = pd.read_csv(csv_url, header=None)
    rows_list = raw_df.values.tolist()

    def c_int(row, i):
        if i >= len(row): return 0
        v = str(row[i]).strip().replace(',', '')
        try: return int(float(v)) if v and v not in ["nan", "None"] else 0
        except: return 0

    def c_flt(row, i):
        if i >= len(row): return 0.0
        v = str(row[i]).strip().replace(',', '')
        try: return float(v) if v and v not in ["nan", "None"] else 0.0
        except: return 0.0

    def c_str(row, i, d=""):
        if i >= len(row): return d
        val = str(row[i]).strip()
        return d if val in ["nan", "None", ""] else val

    records = []
    for row_idx, row in enumerate(rows_list):
        if len(row) < 15:
            continue
        try:
            rec_date = pd.to_datetime(str(row[0]).strip()).strftime('%Y-%m-%d')
        except:
            continue

        records.append({
            "record_date": rec_date, "return_date": rec_date, "op_id": f"{rec_date}_gid{gid}_row_{row_idx}",
            "card_key": c_str(row, 8), "channel": c_str(row, 9, "未知渠道"),
            "operator_name": c_str(row, 10, "未知打手"), "method": c_str(row, 11, "未知姿势"),
            "fans": c_int(row, 12), "downloads": c_int(row, 13), "first_pay": c_int(row, 14),
            "second_pay": c_int(row, 15), "third_pay": c_int(row, 17), "fourth_pay": c_int(row, 18),
            "fifth_pay": c_int(row, 19), "sixth_pay": c_int(row, 20), "customer_loss": c_flt(row, 21),
            "big_first_pay": 0, "big_third_pay": 0
        })

    # 使用 URL 编码 + 导出格式读取【首充123单客损】全量分页（无视筛选器隐藏行）
    sheet_name_encoded = urllib.parse.quote("首充123单客损")
    age_csv_url = "https://docs." + "google" + ".com/spreadsheets/d/" + f"{sheet_id}/gviz/tq?tqx=out:csv&sheet={sheet_name_encoded}"
    age_df = pd.read_csv(age_csv_url, header=None)
    age_rows = age_df.values.tolist()

    # 自动扫描前 5 行识别列名位置，防止列号偏移
    col_map = {}
    for r in age_rows[:5]:
        r_strs = [str(c).replace('\n', '').replace(' ', '').strip() for c in r]
        if "年龄" in r_strs and ("首充" in r_strs or "三充" in r_strs):
            for idx, name in enumerate(r_strs):
                if name and name not in col_map:
                    col_map[name] = idx
            break

    idx_dt = next((i for k, i in col_map.items() if "充值日" in k or "日期" in k), 1)
    idx_ch = col_map.get("渠道", 9)
    idx_op = col_map.get("打手", 10)
    idx_mth = col_map.get("姿势", 11)
    idx_age = col_map.get("年龄", 13)
    idx_p1 = col_map.get("首充", 15)
    idx_p3 = col_map.get("三充", 18)

    age_count = 0
    for r_idx, row in enumerate(age_rows):
        if len(row) <= max(idx_age, idx_p1):
            continue
        try:
            rec_date = pd.to_datetime(str(row[idx_dt]).strip()).strftime('%Y-%m-%d')
        except:
            continue
        age_val = c_int(row, idx_age)
        if age_val > 23:
            p1_big = c_int(row, idx_p1)
            p3_big = c_int(row, idx_p3)
            if p1_big > 0 or p3_big > 0:
                age_count += 1
                records.append({
                    "record_date": rec_date, "return_date": rec_date, "op_id": f"{rec_date}_age23_row_{r_idx}",
                    "card_key": "", "channel": c_str(row, idx_ch, "未知渠道"),
                    "operator_name": c_str(row, idx_op, "未知打手"), "method": c_str(row, idx_mth, "未知姿势"),
                    "fans": 0, "downloads": 0, "first_pay": 0,
                    "second_pay": 0, "third_pay": 0, "fourth_pay": 0,
                    "fifth_pay": 0, "sixth_pay": 0, "customer_loss": 0.0,
                    "big_first_pay": p1_big, "big_third_pay": p3_big
                })

    if records:
        for i in range(0, len(records), 1500):
            supabase.table("channel_stats").upsert(records[i:i+1500]).execute()
        
        cutoff_date = (datetime.now() - timedelta(days=65)).strftime('%Y-%m-%d')
        supabase.table("channel_stats").delete().lt("record_date", cutoff_date).execute()
        
        # 记录精确到秒的当地时间 (UTC+6:30)，手动同步和每15分钟自动同步均生效
        now_str = (datetime.utcnow() + timedelta(hours=6, minutes=30)).strftime('%Y-%m-%d %H:%M:%S')
        supabase.table("app_config").upsert({"id": 1, "last_updated": now_str}).execute()
        
    return len(records), f"同步成功（含大龄记录 {age_count} 条）"


