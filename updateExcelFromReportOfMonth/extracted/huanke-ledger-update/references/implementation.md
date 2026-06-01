# 完整实现代码

## 依赖安装

```bash
pip install python-docx openpyxl --break-system-packages
```

---

## 完整脚本（update_huanke.py）

```python
#!/usr/bin/env python3
"""
根据月报更新环科院台账
用法: python update_huanke.py <月报.docx> <台账.xlsx> [输出.xlsx]
"""
import re, sys, shutil
from docx import Document
from openpyxl import load_workbook
from openpyxl.styles import PatternFill

# ── 配置 ─────────────────────────────────────────────────────────────────────

# Word表格索引 → (Sheet名, 点位名称列0-based, 当月投诉量列0-based, 区列0-based)
WORD_MAP = {
    "工业":    (2, 2, 3, 1),
    "固定设备": (3, 2, 3, 1),
    "公共场所": (4, 2, 3, 1),
    "交通":    (5, 2, 3, 1),
    "施工噪声": (6, 2, 3, 1),
}

# Excel各Sheet配置（列号均为1-based）
EXCEL_CFG = {
    "工业":    dict(name_col=3, area_col=2, period_col=20,
                   sum_tpl="=SUM(G{r}:R{r})", sum_col=19, data_start=3),
    "固定设备": dict(name_col=4, area_col=2, period_col=20,
                   sum_tpl="=SUM(G{r}:R{r})", sum_col=19, data_start=3),
    "公共场所": dict(name_col=3, area_col=2, period_col=19,
                   sum_tpl="=SUM(F{r}:Q{r})", sum_col=18, data_start=3),
    "交通":    dict(name_col=3, area_col=2, period_col=20,
                   sum_tpl="=SUM(G{r}:R{r})", sum_col=19, data_start=3,
                   city_col=4),   # 周边小区列
    "施工噪声": dict(name_col=3, area_col=2, period_col=20,
                   sum_tpl="=SUM(G{r}:R{r})", sum_col=19, data_start=3,
                   noise_src_col=4),  # 主要噪声源列
}

YELLOW = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")


# ── 期次处理 ──────────────────────────────────────────────────────────────────

def extract_period(doc):
    """从封面表格提取期次，返回简称如'16期'"""
    try:
        text = doc.tables[0].rows[1].cells[0].text.strip()
        # 优先从"总第N期"提取简称
        m = re.search(r'总第(\d+)期', text)
        if m:
            return f"{m.group(1)}期"
        # 备用：提取"2026年第N期"
        m2 = re.search(r'\d{4}年第(\d+)期', text)
        if m2:
            return f"{m2.group(1)}期"
    except Exception:
        pass
    return None

def append_period(ws, row, period_col, period):
    cur = ws.cell(row, period_col).value
    if not cur or period not in str(cur):
        ws.cell(row, period_col).value = (str(cur) + "、" + period) if cur else period


# ── 字段归一化 ────────────────────────────────────────────────────────────────

def normalize(s):
    return re.sub(r'[\s\u3000<>（）()【】\[\]、，,。站路线]', '', str(s or '')).strip()


# ── 精准匹配 ──────────────────────────────────────────────────────────────────

def match_traffic(word_name, excel_rows):
    """交通Sheet专用：线路+小区双重匹配"""
    city_m = re.search(r'[（(](.+?)[）)]', word_name)
    city_kw = city_m.group(1) if city_m else ""
    line_kw = re.sub(r'[（(].+?[）)]', '', word_name).strip()
    line_keys = [k for k in re.split(r'[\s　]+', line_kw) if len(k) > 1]

    for r, (eline, ecity) in excel_rows.items():
        line_match = any(k in str(eline or '') for k in line_keys)
        city_match = city_kw and city_kw in str(ecity or '')
        if line_match and city_match:
            return r, city_kw
    return None, city_kw

def fuzzy_match(word_name, excel_points):
    """通用模糊匹配"""
    wn = normalize(word_name)
    for r, en in excel_points.items():
        if normalize(en) == wn:
            return r
    best_r, best_score = None, 0
    for r, en in excel_points.items():
        en_n = normalize(en)
        shorter = min(wn, en_n, key=len)
        longer  = max(wn, en_n, key=len)
        if shorter in longer and len(shorter) > best_score and len(shorter) >= 4:
            best_r, best_score = r, len(shorter)
    return best_r


# ── 月份列定位 ────────────────────────────────────────────────────────────────

def find_month_col(ws, month_label="3月"):
    """动态定位月份列（不硬编码）"""
    for c in range(1, ws.max_column + 1):
        for r in [1, 2]:
            if ws.cell(r, c).value == month_label:
                return c
    return None

def find_next_empty_row(ws, name_col, data_start):
    for r in range(data_start, ws.max_row + 100):
        if not ws.cell(r, name_col).value:
            return r
    return ws.max_row + 1


# ── 写入单行 ──────────────────────────────────────────────────────────────────

def write_row(ws, row, month_col, val, period_col, period, highlight=False):
    cell = ws.cell(row, month_col)
    cell.value = val
    if highlight:
        cell.fill = YELLOW
    append_period(ws, row, period_col, period)


# ── 主流程 ────────────────────────────────────────────────────────────────────

def update_ledger(word_path, excel_path, output_path=None, month_label="3月"):
    if not output_path:
        output_path = excel_path.replace(".xlsx", "_更新.xlsx")
    shutil.copy(excel_path, output_path)

    doc = Document(word_path)
    period = extract_period(doc)
    if not period:
        raise ValueError("未找到期次，请检查Word封面表格格式")

    wb = load_workbook(output_path)
    stats = {"period": period, "sheets": {}}

    for sheet_name, (t_idx, w_name_col, w_val_col, w_area_col) in WORD_MAP.items():
        cfg = EXCEL_CFG[sheet_name]
        ws  = wb[sheet_name]
        table = doc.tables[t_idx]

        # 定位月份列
        month_col = find_month_col(ws, month_label)
        if not month_col:
            print(f"⚠️ [{sheet_name}] 未找到'{month_label}'列，跳过")
            continue

        # 建立Excel点位索引
        if sheet_name == "交通":
            excel_rows = {r: (ws.cell(r, cfg["name_col"]).value,
                              ws.cell(r, cfg.get("city_col", 4)).value)
                          for r in range(cfg["data_start"], ws.max_row + 1)
                          if ws.cell(r, cfg["name_col"]).value}
        else:
            excel_points = {r: ws.cell(r, cfg["name_col"]).value
                            for r in range(cfg["data_start"], ws.max_row + 1)
                            if ws.cell(r, cfg["name_col"]).value}

        matched, added = [], []

        for row in list(table.rows)[1:]:
            cells = [c.text.strip().replace('\n', '') for c in row.cells]
            if not any(cells): continue
            word_name = cells[w_name_col].strip()
            word_area = cells[w_area_col].strip()
            if not word_name: continue
            try:
                word_val = int(float(cells[w_val_col].strip()))
            except (ValueError, IndexError):
                continue
            highlight = isinstance(word_val, int) and word_val > 100

            if sheet_name == "交通":
                match_r, city_kw = match_traffic(word_name, excel_rows)
            else:
                match_r = fuzzy_match(word_name, excel_points)
                city_kw = ""

            if match_r:
                write_row(ws, match_r, month_col, word_val,
                          cfg["period_col"], period, highlight)
                # 补填周边小区（若为空）
                if sheet_name == "交通" and city_kw:
                    city_col = cfg.get("city_col", 4)
                    if not ws.cell(match_r, city_col).value:
                        ws.cell(match_r, city_col).value = city_kw
                matched.append((match_r, word_name, word_val))
            else:
                # 新增行
                new_r = find_next_empty_row(ws, cfg["name_col"], cfg["data_start"])
                ws.cell(new_r, cfg["area_col"]).value = word_area
                ws.cell(new_r, cfg["name_col"]).value = word_name
                write_row(ws, new_r, month_col, word_val,
                          cfg["period_col"], period, highlight)
                ws.cell(new_r, cfg["sum_col"]).value = cfg["sum_tpl"].format(r=new_r)
                # 补填附加字段
                if sheet_name == "交通" and city_kw:
                    ws.cell(new_r, cfg.get("city_col", 4)).value = city_kw
                if sheet_name == "施工噪声":
                    src_col = cfg.get("noise_src_col", 4)
                    if not ws.cell(new_r, src_col).value:
                        ws.cell(new_r, src_col).value = "施工噪声"
                # 加入索引防重复
                if sheet_name == "交通":
                    excel_rows[new_r] = (word_name, city_kw)
                else:
                    excel_points[new_r] = word_name
                added.append((new_r, word_name, word_val))

        stats["sheets"][sheet_name] = {"matched": len(matched), "added": len(added)}
        print(f"[{sheet_name}] 写入已有行{len(matched)}，新增行{len(added)}")

    wb.save(output_path)
    stats["output_path"] = output_path
    return stats


# ── 收尾整理 ──────────────────────────────────────────────────────────────────

def cleanup(output_path):
    """删除空行，重排序号"""
    wb = load_workbook(output_path)
    SHEET_CFG2 = {
        "工业":    dict(name_col=3, seq_col=1, data_start=3),
        "固定设备": dict(name_col=4, seq_col=1, data_start=3),
        "公共场所": dict(name_col=3, seq_col=1, data_start=3),
        "交通":    dict(name_col=3, seq_col=1, data_start=3),
        "施工噪声": dict(name_col=3, seq_col=1, data_start=3),
    }
    for sheet_name, cfg in SHEET_CFG2.items():
        ws = wb[sheet_name]
        max_col = ws.max_column
        # 收集有数据的行
        data_rows = []
        for r in range(cfg["data_start"], ws.max_row + 1):
            if ws.cell(r, cfg["name_col"]).value:
                data_rows.append([ws.cell(r, c).value for c in range(1, max_col + 1)])
        # 清空后重写+重编序号
        for r in range(cfg["data_start"], ws.max_row + 1):
            for c in range(1, max_col + 1):
                ws.cell(r, c).value = None
        for i, row_data in enumerate(data_rows):
            r = cfg["data_start"] + i
            for c, val in enumerate(row_data, 1):
                ws.cell(r, c).value = val
            ws.cell(r, cfg["seq_col"]).value = i + 1
        print(f"[{sheet_name}] 整理后{len(data_rows)}行，序号1-{len(data_rows)}")
    wb.save(output_path)


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python update_huanke.py <月报.docx> <台账.xlsx> [输出.xlsx] [月份如3月]")
        sys.exit(1)
    word_path  = sys.argv[1]
    excel_path = sys.argv[2]
    output     = sys.argv[3] if len(sys.argv) > 3 else None
    month      = sys.argv[4] if len(sys.argv) > 4 else "3月"

    stats = update_ledger(word_path, excel_path, output, month)
    cleanup(stats["output_path"])

    print(f"\n✅ 更新完成  期次：{stats['period']}")
    print(f"{'─'*40}")
    print(f"{'Sheet':<10} {'写入已有行':>8} {'新增行':>6}")
    total_m = total_a = 0
    for s, d in stats["sheets"].items():
        print(f"{s:<10} {d['matched']:>8} {d['added']:>6}")
        total_m += d["matched"]; total_a += d["added"]
    print(f"{'─'*40}")
    print(f"{'合计':<10} {total_m:>8} {total_a:>6}")
    print(f"\n输出：{stats['output_path']}")
    print("\n请人工核对：")
    print("  □ 是否有点位被多个Word行匹配（投诉量被覆盖）")
    print("  □ 新增点位的区县是否正确")
    print("  □ 交通新增点位的周边小区是否已填")
    print("  □ 施工噪声新增点位的主要承办单位（需手动填写）")
    print("  □ 固定设备旧名点位是否写入已有行而非新增行")
```

---

## Claude 执行步骤

1. 安装依赖：
   ```bash
   pip install python-docx openpyxl --break-system-packages
   ```
2. 将脚本写入 `/home/claude/update_huanke.py`
3. 执行更新：
   ```bash
   python /home/claude/update_huanke.py \
     "/mnt/user-data/uploads/月报.docx" \
     "/mnt/user-data/uploads/台账.xlsx" \
     "/mnt/user-data/outputs/台账_更新.xlsx" \
     "3月"
   ```
4. 执行后逐 Sheet 核查写入情况（见 `references/verification.md`）
5. 根据核查结果修正误匹配
6. 用 `present_files` 返回结果文件
7. 在对话中展示统计信息 + 人工核对清单
