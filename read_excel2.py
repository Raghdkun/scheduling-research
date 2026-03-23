import openpyxl
import warnings
warnings.filterwarnings('ignore')

filepath = '/Users/raghd/Desktop/scheduling-research/docs/3-24 Weekly schedule Chatterton 1  Attendance (1).xlsm'
wb = openpyxl.load_workbook(filepath, data_only=True, read_only=False)

# ===== MASTER SCHEDULE - DEEP ANALYSIS =====
ws = wb['Master Schedule']
print("=" * 80)
print("MASTER SCHEDULE - FULL STRUCTURE ANALYSIS")
print(f"Dimensions: {ws.dimensions} ({ws.max_row} rows x {ws.max_column} cols)")
print("=" * 80)

# Read ALL merged cell ranges to understand layout
print("\n=== MERGED CELLS ===")
for mc in sorted(ws.merged_cells.ranges, key=lambda x: (x.min_row, x.min_col)):
    # Get value from top-left cell of merged range
    val = ws.cell(row=mc.min_row, column=mc.min_col).value
    if val is not None:
        print(f"  {mc}: '{val}'")

# Now let's read the full sheet in sections
print("\n=== COLUMN MAPPING (scanning rows 1-30 for headers) ===")
col_purposes = {}
for col_idx in range(1, ws.max_column + 1):
    col_vals = []
    for row_idx in range(1, min(31, ws.max_row + 1)):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            col_vals.append((row_idx, val))
    if col_vals:
        col_letter = openpyxl.utils.get_column_letter(col_idx)
        col_purposes[col_idx] = col_vals
        print(f"\n  Col {col_letter} (#{col_idx}):")
        for row, val in col_vals[:8]:
            print(f"    Row {row}: {repr(val)}")

print("\n" + "=" * 80)
print("=== DATA REGION ANALYSIS (rows 30-60) ===")
print("=" * 80)
for row_idx in range(30, min(65, ws.max_row + 1)):
    row_data = []
    for col_idx in range(1, min(ws.max_column + 1, 60)):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            row_data.append(f"[{col_letter}] {repr(val)[:50]}")
    if row_data:
        print(f"Row {row_idx}: {' | '.join(row_data)}")

# Check the far right columns (day schedules?)
print("\n" + "=" * 80)
print("=== FAR COLUMNS (cols 50-173, rows 1-10) ===")
print("=" * 80)
for row_idx in range(1, min(11, ws.max_row + 1)):
    row_data = []
    for col_idx in range(50, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            row_data.append(f"[{col_letter}/{col_idx}] {repr(val)[:40]}")
    if row_data:
        print(f"Row {row_idx}: {' | '.join(row_data)}")

wb.close()
