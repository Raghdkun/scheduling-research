import openpyxl
import warnings
warnings.filterwarnings('ignore')

filepath = '/Users/raghd/Desktop/scheduling-research/docs/3-24 Weekly schedule Chatterton 1  Attendance (1).xlsm'
wb = openpyxl.load_workbook(filepath, data_only=True, read_only=False)

# ===== ALL OTHER SHEETS ANALYSIS =====
sheets_to_analyze = ['Employee Schedule', 'Position Chart', 'C-Panel', '4 Week Sales', 'Hourly Sales', 'Daily Cleaning', 'Avg Hourly Sales']

for sheet_name in sheets_to_analyze:
    if sheet_name not in wb.sheetnames:
        continue
    ws = wb[sheet_name]
    print("=" * 80)
    print(f"SHEET: '{sheet_name}' ({ws.max_row} rows x {ws.max_column} cols)")
    print("=" * 80)

    # Read first 25 rows, first 40 cols
    for row_idx in range(1, min(30, ws.max_row + 1)):
        row_data = []
        for col_idx in range(1, min(45, ws.max_column + 1)):
            v = ws.cell(row=row_idx, column=col_idx).value
            if v is not None:
                cl = openpyxl.utils.get_column_letter(col_idx)
                row_data.append(f"{cl}={repr(v)[:50]}")
        if row_data:
            print(f"  R{row_idx}: {' | '.join(row_data)}")
    print()

# ===== MASTER SCHEDULE: Far right section (attendance/summary cols) =====
ws = wb['Master Schedule']
print("=" * 80)
print("MASTER SCHEDULE: WEEKLY SUMMARY COLUMNS (cols 127-173)")
print("=" * 80)
for col_idx in range(127, ws.max_column + 1):
    cl = openpyxl.utils.get_column_letter(col_idx)
    vals = []
    for row_idx in range(1, min(35, ws.max_row + 1)):
        v = ws.cell(row=row_idx, column=col_idx).value
        if v is not None:
            vals.append((row_idx, v))
    if vals:
        print(f"\n  Col {cl} (#{col_idx}):")
        for r, v in vals[:10]:
            print(f"    R{r}: {repr(v)[:60]}")

# ===== MASTER SCHEDULE: Control Panel Reference (Row 3-18, Col 23-30) =====
print("\n" + "=" * 80)
print("MASTER SCHEDULE: LEGEND / CONTROL BLOCKS")
print("=" * 80)
# Position codes (D3:E18)
print("\nPOSITION CODES:")
for r in range(3, 19):
    code = ws.cell(row=r, column=4).value
    name = ws.cell(row=r, column=5).value
    rate = ws.cell(row=r, column=6).value
    perf = ws.cell(row=r, column=7).value
    hrs = ws.cell(row=r, column=3).value
    if code:
        print(f"  {code}: {name} | Base: ${rate} | Perf: ${perf} | Max Hrs: {hrs}")

# Status letters (W23:X11)
print("\nSTATUS LETTERS:")
for r in range(3, 12):
    letter = ws.cell(row=r, column=23).value
    desc = ws.cell(row=r, column=24).value
    if letter:
        print(f"  {letter}: {desc}")

# Weather codes
print("\nWEATHER CODES:")
for r in range(3, 7):
    w = ws.cell(row=r, column=25).value
    if w:
        print(f"  {w}")

# Shift types (AA3:AB6)
print("\nSHIFT PREFERENCES:")
for r in range(3, 7):
    pref = ws.cell(row=r, column=27).value
    emp_type = ws.cell(row=r, column=28).value
    if pref:
        print(f"  {pref}: {emp_type}")

# Label column (AD3:AD14)
print("\nSCHEDULE LABELS:")
for r in range(3, 15):
    label = ws.cell(row=r, column=30).value
    if label:
        print(f"  R{r}: {label}")

wb.close()
