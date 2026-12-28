import re
import requests
import pandas as pd
from io import BytesIO
from datetime import datetime, timedelta
from supabase import create_client

SUPABASE_URL = "https://" + "lbaipxnqteebcfdiyrkp" + ".supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxiYWlweG5xdGVlYmNmZGl5cmtwIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc2NzU2ODMsImV4cCI6MjExMzI1MTY4M30.xBTOMcvM2iWN9N2YcuRX9Sd8f9jGiTTHfblBXUpKul4"

def run_sync(sheet_url: str):
    domain_prefix = "docs." + "google" + ".com"
    if not sheet_url or domain_prefix not in sheet_url:
        return 0, "未配置有效的谷歌表格链接"
    m = re.search(r"/d/([a-zA-Z0-9-_]+)", sheet_url)
    if not m:
        return 0, "无法解析谷歌表格 ID"
    file_id = m.group(1)
    export_url = "https://" + domain_prefix + "/spreadsheets/d/" + file_id + "/export?format=xlsx"
    try:
        resp = requests.get(export_url, timeout=120)
        if resp.status_code != 200 or b"<html" in resp.content[:200].lower():
            return 0, "谷歌表格下载失败！请确认已开启【知道链接的任何人可查看】。"
    except Exception as e:
        return 0, f"网络请求异常：{e}"

    try:
        excel_file = BytesIO(resp.content)
        sheet_names = pd.ExcelFile(excel_file).sheet_names
        main_sheet = next((s for s in sheet_names if "天马" in s and "汇总" not in s), sheet_names[0])
        detail_sheet = next((s for s in sheet_names if "首充" in s and "客损" in s), sheet_names[1] if len(sheet_names) > 1 else None)

        df_main = pd.read_excel(excel_file, sheet_name=main_sheet, header=None)
        df_detail = pd.read_excel(excel_file, sheet_name=detail_sheet, header=None) if detail_sheet else pd.DataFrame()
    except Exception as e:
        return 0, f"解析表格失败：{e}"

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
        val = str(row[i]).replace('\u3000', ' ').strip()
        return d if val in ["nan", "None", ""] else val

    big_first_map = {}
    big_third_map = {}
    hgr_map = {}
    if not df_detail.empty:
        for row in df_detail.values.tolist()[1:]:
            if len(row) < 19: continue
            try: d_date = pd.to_datetime(str(row[1]).strip()).strftime('%Y-%m-%d')
            except: continue
            d_card = c_str(row, 9)
            d_ch = c_str(row, 10)
            d_op = c_str(row, 11)
            d_m = c_str(row, 12)
            age = c_int(row, 13)
            p1 = c_int(row, 15)
            p3 = c_int(row, 18)
            hgr_v = c_int(row, 26)
            k = (d_date, d_card, d_ch, d_op, d_m)
            if age > 23:
                big_first_map[k] = big_first_map.get(k, 0) + p1
                big_third_map[k] = big_third_map.get(k, 0) + p3
            if hgr_v > 0:
                hgr_map[k] = hgr_map.get(k, 0) + hgr_v


    bj_now = datetime.utcnow() + timedelta(hours=8)
    cutoff_str = (bj_now - timedelta(days=30)).strftime('%Y-%m-%d')

    records = []
    for row_idx, row in enumerate(df_main.values.tolist()[1:]):
        if len(row) < 15: continue
        raw_d = str(row[0]).strip()
        if "粉量" in raw_d or "当天日期" in raw_d or "合计" in raw_d or "总计" in raw_d:
            continue
        try: rec_date = pd.to_datetime(raw_d).strftime('%Y-%m-%d')
        except: continue
        if rec_date < cutoff_str:
            continue
        code_id = c_str(row, 2)
        card_k = c_str(row, 8)
        ch = c_str(row, 9, "未知渠道")
        op = c_str(row, 10, "未知打手")
        mtd = c_str(row, 11, "未知姿势")
        fans = c_int(row, 12)
        dl = c_int(row, 13)
        p1 = c_int(row, 14)
        s1 = c_int(row, 15)
        s2 = c_int(row, 16)
        p3 = c_int(row, 17)
        p4 = c_int(row, 18)
        p5 = c_int(row, 19)
        p6 = c_int(row, 20)
        loss = c_flt(row, 21)

        if ch == "未知渠道" or (fans == 0 and dl == 0 and p1 == 0 and p3 == 0 and loss == 0):
            continue
        k = (rec_date, card_k, ch, op, mtd)
        op_id = f"{file_id}_{rec_date}_{code_id}_{card_k}_{row_idx}"
        records.append({
            "op_id": op_id, "record_date": rec_date, "return_date": rec_date,
            "card_key": card_k, "channel": ch, "operator_name": op, "method": mtd,
            "fans": fans, "downloads": dl, "first_pay": p1, "big_first_pay": big_first_map.get(k, 0),
            "second_pay": s1, "third_pay": p3, "big_third_pay": big_third_map.get(k, 0),
            "fourth_pay": p4, "fifth_pay": p5, "sixth_pay": p6, "customer_loss": loss, "huiguorou": hgr_map.get(k, 0)
        })

    if not records:
        return 0, f"在【{main_sheet}】中未解析到最近30天内的有效数据"

    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    supabase.table("channel_stats").delete().like("op_id", f"{file_id}_%").execute()
    supabase.table("channel_stats").delete().lt("record_date", cutoff_str).execute()

    for i in range(0, len(records), 500):
        supabase.table("channel_stats").upsert(records[i:i+500]).execute()
    return len(records), f"已从【{main_sheet}】成功同步"

if __name__ == "__main__":
    sb = create_client(SUPABASE_URL, SUPABASE_KEY)
    cfg = sb.table("app_config").select("sheet_url").eq("id", 1).execute()
    if cfg.data and cfg.data[0].get("sheet_url"):
        c, m = run_sync(cfg.data[0]["sheet_url"])
        if c > 0:
            now_s = (datetime.utcnow() + timedelta(hours=8)).strftime('%Y-%m-%d %H:%M:%S')
            sb.table("app_config").upsert({"id": 1, "last_updated": now_s}).execute()
