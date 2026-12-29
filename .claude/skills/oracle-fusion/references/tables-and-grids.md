# Tables and Editable Grids (`FusionTable`)

Obtain a table handle with `tbl = fusion.table()` (primary visible data table) or `tbl = fusion.table("Lines")` (by table title/aria-label). ADF layout tables (`role="presentation"` / `RichPanelGroupLayout`) and null-ID plumbing headers are filtered out automatically.

## Supported Table Architectures

1. **Classic ADF `RichTable` & `RichTreeTable`:** handles `::ch` header tables, `::db` virtualized bodies, frozen columns, multi-tier grouped headers, and `clickToEdit` rows.
2. **Redwood `oj-table` & `oj-c-table`:** extracts clean column headers and row cells instead of concatenated accessible names, and supports `oj-row-expander` tree hierarchies.
3. **Redwood `oj-data-grid`:** reads frozen left attribute columns (`.oj-datagrid-header-frozen`) plus scrollable body cells (`.oj-datagrid-cell`) and activates inline cell editors on click (for example Time Card matrices).

## Reading, Searching, and Addressing Rows

```python
tbl = fusion.table()
cols = tbl.headers()
rows = tbl.rows()
count = tbl.row_count()

# Search by substring or multi-column criteria
hit = tbl.find("INV-1001")                           # hit.row (int, 1-based), hit.cells (list[str])
rec = tbl.row_where({"Status": "Validated"})         # rec.row (int, 1-based), rec.values (dict[str, str])
row1 = tbl.record_at(1)                              # dict[str, str] keyed by column header (int, 1-based)
amount = tbl.read_cell("1", "Amount")                # one cell; "true"/"false" for a checkbox
```

A row the table does not have fails with `NotFound`. An empty result table has `row_count() == 0`.

## Column Names

`headers()` gives every column its own name. A label that repeats is named by the header above it: `"Purchase Order > Number"` on Create Invoice Lines, `"Monday, December 28 > Start"` on a Time Card. If a label still repeats, the later ones end in ` (2)`, ` (3)`.

A part of a name works while it fits one column. `"Monday"` on a Time Card fits Start, Stop and Quantity, so it fails with `MultipleFound` and lists them.

If a row cannot be matched to the headers, reads and edits fail with `StepFailed` instead of using a neighbouring column.

## Clicking, Editing, Inline Editors, and Row Actions

```python
tbl.click_row("1")
tbl.expand_row("1")
tbl.edit_cell("1", "Amount", "250.00")
tbl.add_row()
tbl.row_action("1", "Details")

# Activate and verify an inline cell editor on Redwood oj-data-grid (e.g. Time Card) without saving:
grid = fusion.table()
assert not grid.has_active_editor()
day = next(h for h in grid.headers() if h.startswith("Monday"))   # "Monday, December 28 > Start"
grid.click_cell("1", day)
assert grid.has_active_editor()
```

On Create Invoice Lines the first row is already in edit mode, so `has_active_editor()` is `True` before any click there. Check the value with `read_cell` instead.

## Row Matching and Parameter Types

- `match` and `row_match` (`click_row`, `click_cell`, `expand_row`, `edit_cell`, `row_action`) are always `str` — pass `"1"` (never `int` `1`) for a 1-based row number, or pass a case-insensitive cell text substring (for example an invoice number or worker name). Positive integer strings within `1..row_count()` address that 1-based row directly; non-numeric strings or numbers larger than `row_count()` match cell text.
- `record_at(row)` takes a 1-based `int` (`tbl.record_at(hit.row)`).

## Row Expansion and Horizontal Scroll (`expand_row`)

In Classic ADF `RichTable`, the leading expand/detail disclosure column (`_d_index="1"`) has no `AdfRichColumn` id. When a wide table is scrolled horizontally to the right, standard clicks on the detail column miss. `tbl.expand_row(match)` explicitly resets horizontal scrollers (`scrollLeft = 0`) and invokes ADF column scroll fallback before clicking the disclosure toggle (`::di` / `Expand` / `oj-row-expander`).
