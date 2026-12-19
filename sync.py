import re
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

    # 提取网址中的 gid，只精准导出当前选中的这一个分页（速度极快，仅需1-2秒）
    gid_match = re.search(r'gid=(\d+)', custom_url)
    gid = gid_match.group(1) if gid_match else "0"
    csv_url = "https://docs." + "google" + ".com/spreadsheets/d/" + f"{sheet_id}/export?format=csv&gid={gid}"
    
    raw_df = pd.read_csv(csv_url, header=None)
    rows_list = raw_df.values.tolist()

    records = []
    for row_idx, row in enumerate(rows_list):
        if len(row) < 15:
            continue
        try:
            rec_date = pd.to_datetime(str(row[0]).strip()).strftime('%Y-%m-%d')
        except:
            continue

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

        row_uid = f"{rec_date}_gid{gid}_row_{row_idx}"
        records.append({
            "record_date": rec_date, "return_date": rec_date, "op_id": row_uid,
            "card_key": c_str(8), "channel": c_str(9, "未知渠道"),
            "operator_name": c_str(10, "未知打手"), "method": c_str(11, "未知姿势"),
            "fans": c_int(12), "downloads": c_int(13), "first_pay": c_int(14),
            "second_pay": c_int(15), "third_pay": c_int(17), "fourth_pay": c_int(18),
            "fifth_pay": c_int(19), "sixth_pay": c_int(20), "customer_loss": c_flt(21)
        })

    if records:
        for i in range(0, len(records), 500):
            supabase.table("channel_stats").upsert(records[i:i+500]).execute()
        
        cutoff_date = (datetime.now() - timedelta(days=65)).strftime('%Y-%m-%d')
        supabase.table("channel_stats").delete().lt("record_date", cutoff_date).execute()
        
        # 记录精确到秒的上次更新时间（按北京时间 UTC+8，如需改其他时区把 hours=8 改掉即可）
        now_str = (datetime.utcnow() + timedelta(hours=8)).strftime('%Y-%m-%d %H:%M:%S')
        supabase.table("app_config").upsert({"id": 1, "last_updated": now_str}).execute()
        
    return len(records), "同步成功"


if __name__ == "__main__":
    cnt, msg = run_sync()
    print(f"{msg}: {cnt} 条")
