import openpyxl
import warnings
warnings.filterwarnings('ignore')

filepath = '/Users/raghd/Desktop/scheduling-research/docs/3-24 Weekly schedule Chatterton 1  Attendance (1).xlsm'
wb = openpyxl.load_workbook(filepath, data_only=True, read_only=False)

ws = wb['Master Schedule']

# ===== PART 1: MERGED CELLS (the real structural clue) =====
print("=" * 80)
print("MERGED CELL RANGES WITH VALUES")
print("=" * 80)
for mc in sorted(ws.merged_cells.ranges, key=lambda x: (x.min_row, x.min_col)):
    val = ws.cell(row=mc.min_row, column=mc.min_col).value
    col_start = openpyxl.utils.get_column_letter(mc.min_col)
    col_end = openpyxl.utils.get_column_letter(mc.max_col)
    print(f"  R{mc.min_row}:R{mc.max_row} x C{col_start}({mc.min_col}):C{col_end}({mc.max_col}) => {repr(val)[:80] if val else '(empty)'}")

# ===== PART 2: LEFT COLUMNS (employee data, cols 1-30) =====
print("\n" + "=" * 80)
print("EMPLOYEE DATA COLUMNS (A-AD, cols 1-30)")
print("=" * 80)
# Header exploration - first 30 rows, first 30 cols
for col_idx in range(1, 31):
    col_letter = openpyxl.utils.get_column_letter(col_idx)
    vals = []
    for row_idx in range(1, min(50, ws.max_row + 1)):
        v = ws.cell(row=row_idx, column=col_idx).value
        if v is not None:
            vals.append((row_idx, v))
    if vals:
        print(f"\n  Col {col_letter} (#{col_idx}):")
        for r, v in vals[:12]:
            print(f"    R{r}: {repr(v)[:70]}")

# ===== PART 3: IDENTIFY DAY COLUMNS PATTERN =====
print("\n" + "=" * 80)
print("DAY COLUMN BLOCKS (looking for date headers)")
print("=" * 80)
import datetime
for col_idx in range(1, ws.max_column + 1):
    for row_idx in range(1, 25):
        v = ws.cell(row=row_idx, column=col_idx).value
        if isinstance(v, (datetime.datetime, datetime.date)):
            cl = openpyxl.utils.get_column_letter(col_idx)
            print(f"  Date found: {v} at R{row_idx}:C{cl}({col_idx})")
        elif isinstance(v, str) and any(d in v.lower() for d in ['monday','tuesday','wednesday','thursday','friday','saturday','sunday']):
            cl = openpyxl.utils.get_column_letter(col_idx)
            print(f"  Day name: '{v}' at R{row_idx}:C{cl}({col_idx})")

# ===== PART 4: EMPLOYEE ROWS (typical data row) =====
print("\n" + "=" * 80)
print("SAMPLE EMPLOYEE ROWS (rows 24-40, cols 1-50)")
print("=" * 80)
for row_idx in range(22, 45):
    row_data = []
    for col_idx in range(1, 51):
        v = ws.cell(row=row_idx, column=col_idx).value
        if v is not None:
            cl = openpyxl.utils.get_column_letter(col_idx)
            row_data.append(f"{cl}={repr(v)[:40]}")
    if row_data:
        print(f"  R{row_idx}: {' | '.join(row_data)}")

wb.close()
