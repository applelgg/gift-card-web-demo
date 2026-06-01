# 核查与收尾整理规范

## 一、写入后核查流程

每次脚本运行完成后，必须执行以下核查，**不能仅凭脚本无报错就认为数据正确**。

### 1. 逐 Sheet 核查写入情况

```python
# 核查脚本：打印所有有3月数据的行
from openpyxl import load_workbook

wb = load_workbook("台账_更新.xlsx")
SHEET_CFG = {
    "工业":    dict(name_col=3, month3_col=9,  period_col=20),
    "固定设备": dict(name_col=4, month3_col=9,  period_col=20),
    "公共场所": dict(name_col=3, month3_col=8,  period_col=19),
    "交通":    dict(name_col=3, month3_col=9,  period_col=20),
    "施工噪声": dict(name_col=3, month3_col=9,  period_col=20),
}
for sheet_name, cfg in SHEET_CFG.items():
    ws = wb[sheet_name]
    print(f"\n[{sheet_name}]")
    for r in range(3, ws.max_row+1):
        m3 = ws.cell(r, cfg["month3_col"]).value
        name = ws.cell(r, cfg["name_col"]).value
        per = ws.cell(r, cfg["period_col"]).value
        if m3 is not None:
            print(f"  行{r:2d} m3={m3:>5} | {name}")
```

### 2. 数值核验（必做）

将 Excel 写入的数值与 Word 原始数据逐一对比：

```python
# Word原始数据（每次从月报提取后填入）
WORD_TRUTH = {
    "工业":    [8, 7, 4, 3, 3, 3, 2],         # 按投诉量降序
    "固定设备": [12, 11, 10, 8, 7, 6, 5, 5, 5, 5],
    "公共场所": [51, 31, 25, 14, 14, 13, 12, 11, 10, 10],
    "交通":    [79, 70, 36, 26, 22, 22, 16, 16, 15, 14],
    "施工噪声": [49, 48, 47, 39, 37, 33, 31, 28, 26, 23],
}
# 核验：Excel写入的数值集合 == Word原始数值集合
for sheet_name, expected in WORD_TRUTH.items():
    cfg = SHEET_CFG[sheet_name]
    ws = wb[sheet_name]
    written = sorted([int(ws.cell(r, cfg["month3_col"]).value)
                      for r in range(3, ws.max_row+1)
                      if isinstance(ws.cell(r, cfg["month3_col"]).value, (int,float))],
                     reverse=True)
    ok = written == sorted(expected, reverse=True)
    print(f"{'✅' if ok else '❌'} [{sheet_name}] 期望{sorted(expected,reverse=True)} 实际{written}")
```

### 3. 高风险点位专项核查

重点检查以下容易误匹配的点位：

| Sheet | 检查项 | 原因 |
|-------|--------|------|
| 固定设备 | 航天二院变电站(应10) vs 航天工程研究所(应5) | 均含"航天"，易互相覆盖 |
| 固定设备 | 工体/星辰/十六中酱肉馆 | 台账旧名与月报新名略有差异 |
| 交通 | S1线苹果园站、昌平线朱辛庄站 | 同一线路多小区，易串行 |
| 施工噪声 | 太平桥西里/东里、泛海国际 | 名称中含常见地名，易误匹配 |

---

## 二、常见误匹配处理方法

### 情形1：同一行被多个点位写入（后写覆盖前写）
**症状**：某点位数值与Word不符，但是Word中某其他点位的值
**修正**：
```python
ws.cell(row, month_col).value = 正确值
# 若被错误匹配的点位是新点位，需另找空行新增
```

### 情形2：已有点位被当作新点位新增
**症状**：台账中出现两行名称相似的点位，一行有历史数据，一行只有本月数据
**修正**：
```python
# 将新增行的数据迁移到已有行，清空新增行
ws.cell(已有行, month_col).value = 正确值
append_period(ws, 已有行, period_col, period)
for c in range(1, ws.max_column+1):
    ws.cell(新增行, c).value = None
```

### 情形3：台账已有行被错误写入（点位名匹配错误）
**症状**：台账某行（本月Word无此点位）出现了本月数据
**修正**：
```python
ws.cell(误写行, month_col).value = None
# 从期次中移除本期
cur = ws.cell(误写行, period_col).value
ws.cell(误写行, period_col).value = str(cur).replace("、本期", "").replace("本期、", "").replace("本期", "")
```

---

## 三、收尾整理步骤

更新和核查均确认无误后执行：

```python
def cleanup(output_path):
    wb = load_workbook(output_path)
    SHEET_CFG2 = {
        "工业":    dict(name_col=3, seq_col=1, period_col=20, data_start=3),
        "固定设备": dict(name_col=4, seq_col=1, period_col=20, data_start=3),
        "公共场所": dict(name_col=3, seq_col=1, period_col=19, data_start=3),
        "交通":    dict(name_col=3, seq_col=1, period_col=20, data_start=3),
        "施工噪声": dict(name_col=3, seq_col=1, period_col=20, data_start=3),
    }
    for sheet_name, cfg in SHEET_CFG2.items():
        ws = wb[sheet_name]
        max_col = ws.max_column
        # 收集有数据行
        data_rows = []
        for r in range(cfg["data_start"], ws.max_row + 1):
            if ws.cell(r, cfg["name_col"]).value:
                data_rows.append([ws.cell(r, c).value for c in range(1, max_col+1)])
        # 清空重写
        for r in range(cfg["data_start"], ws.max_row + 1):
            for c in range(1, max_col+1):
                ws.cell(r, c).value = None
        for i, row_data in enumerate(data_rows):
            r = cfg["data_start"] + i
            for c, val in enumerate(row_data, 1):
                ws.cell(r, c).value = val
            ws.cell(r, cfg["seq_col"]).value = i + 1
    wb.save(output_path)
```

**整理顺序**：先核查修正 → 再执行 cleanup → 最后保存下载

---

## 四、人工补填事项

以下信息 Word 月报中未提供，需人工在 Excel 中补填：

| Sheet | 字段 | 说明 |
|-------|------|------|
| 施工噪声 | 主要承办单位（列5） | 新增点位需人工填写对应街道/分中心 |
| 工业 | 主要承担单位（列4）、最新办理结果（列5） | 新增点位需补填 |
| 公共场所 | 主要承办单位（列4） | 新增点位需补填 |
