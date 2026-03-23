import openpyxl

wb = openpyxl.load_workbook('/Users/raghd/Desktop/scheduling-research/docs/3-24 Weekly schedule Chatterton 1  Attendance (1).xlsm', data_only=True, read_only=False)
print("=== SHEET NAMES ===")
for s in wb.sheetnames:
    print(f"  - '{s}'")

print("\n=== LOOKING FOR MASTER SCHEDULE ===")
target = None
for s in wb.sheetnames:
    if 'master' in s.lower() and 'schedule' in s.lower():
        target = s
        break
    elif 'master' in s.lower():
        target = s

if not target:
    for s in wb.sheetnames:
        if 'schedule' in s.lower():
            if not target:
                target = s

print(f"Target sheet: '{target}'")

if target:
    ws = wb[target]
    print(f"\nDimensions: {ws.dimensions}")
    print(f"Min row: {ws.min_row}, Max row: {ws.max_row}")
    print(f"Min col: {ws.min_column}, Max col: {ws.max_column}")

    print("\n=== FIRST 20 ROWS (all columns) ===")
    for row_idx in range(1, min(21, ws.max_row + 1)):
        row_data = []
        for col_idx in range(1, min(ws.max_column + 1, 50)):
            cell = ws.cell(row=row_idx, column=col_idx)
            val = cell.value
            if val is not None:
                row_data.append(f"[C{col_idx}] {repr(val)}")
        if row_data:
            print(f"Row {row_idx}: {' | '.join(row_data)}")
        else:
            print(f"Row {row_idx}: (empty)")
else:
    print("No matching sheet found. Showing all sheets with their first rows:")
    for s in wb.sheetnames:
        ws = wb[s]
        print(f"\n--- Sheet: '{s}' (rows: {ws.max_row}, cols: {ws.max_column}) ---")
        for row_idx in range(1, min(6, ws.max_row + 1)):
            row_data = []
            for col_idx in range(1, min(ws.max_column + 1, 30)):
                cell = ws.cell(row=row_idx, column=col_idx)
                val = cell.value
                if val is not None:
                    row_data.append(f"[C{col_idx}] {repr(val)}")
            if row_data:
                print(f"  Row {row_idx}: {' | '.join(row_data)}")

wb.close()
