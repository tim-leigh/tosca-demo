# sapui5-fiori: Web Dynpro ABAP apps

Read this when a scan's `Pack` line says `Web Dynpro ABAP app`: Trial Balance, Journal Entry Analyzer, Change Supplier and other launchpad tiles (`sap-ui-tech-hint=WDA`).

Use the same calls as on any Fiori page. Names are the texts on screen; the generated ids (`WD1A`) change every session, so never write one into a test. `tx run 'scan()'` lists the names; raw `tx scan` shows layout tables.

```python
f.open_app(f"{FLP}#GLAccount-analyzeTrialBalance", fresh=True)
f.field("Company Code").set("1710")
f.go()
grid = f.virtual_grid("Results")
amount = grid.row(where={"G/L Account": "11001000 Main Bank Acct (C/B)"}).cell("Ending Balance in Company Code Currency").read()
f.action("Export/Export").click()   # the spreadsheet lands in the browser's download folder
```

## Fields
- **Multi-value filters** hold tokens. `read()` gives them joined with `, `; `set(value)` removes what is there and adds one; `add(value)` keeps the others; `clear()` removes all. Filters start with defaults (Ledger, posting dates): `set()` what the test depends on.
- Text boxes, drop-downs, checkboxes and radio buttons take `set()`; a drop-down error lists its choices. Values shown as text are read-only fields.

## Actions, menus, tabs, popups
- `f.go()` presses `Go` (or `Apply`, `Search`, `Execute` where the app has no `Go`).
- A toolbar menu's entry is `<Button>/<Entry>`: `f.action("Export/Export").click()`, `f.action("Sort/More Options...").click()`.
- `f.section("Graphical Display").open()` opens a tab.
- An open popup takes all names until it is closed: `f.field("Fiscal Year")`, `f.action("OK")`, or qualified, `f.dialog("Adapt Filters").action("OK")`.
- `f.adapt_filters().add("Fiscal Year")` / `.remove(...)` changes the filter bar.

## Value help
```python
f.field("Company Code").value_help(column="Company Code", text="1710")
f.field("Purchaser Responsible").value_help(column="Full Name", text="Franz Musterman")
```
`column` is a column of the dialog's list. `search=` goes into the dialog's Search or Free Text box, else the field named like `column`, else its first field. `open_value_help()` leaves the dialog open and returns its title; its controls then answer (`f.field("User")`, `f.action("Go")`, `f.virtual_grid("Items")`, `f.action("Cancel")`).

## Views and bookmarks
`f.variants()` is the page's saved views, `f.variants(True)` the loaded grid's saved bookmarks: `current()`, `names()`, `select(name)`, `is_modified()`.

## Tables
- An analytical grid is `Results`; other tables go by their title, else `Table` (`1.Table`, `2.Table` when there are several).
- A row is what lies on one line: a row title that spans lines repeats on each, and a key with its text reads as one value (`"10010000 Petty Cash"`).
- Rows are numbered across the whole table: `count()`, `items()`, `records()`, `find()` and `row()` scroll to them, a few seconds per screen, up to 40 screens. `records()` gives 50 rows unless you pass `limit=`. Beyond that, filter or export.

## Hierarchies
The `Hierarchy` menu is greyed until a cell of the column it acts on is clicked.
```python
grid = f.virtual_grid("Results")
grid.row(where={"G/L Account": "52041000*"}).cell("G/L Account").click()
f.action("Hierarchy/Select Hierarchy").click()
f.action("Search").click()
f.virtual_grid("Table").row(where={"Name of Hierarchy": "$US2"}).select()
f.action("OK").click()
grid.expand("00ASSETS")   # or the whole cell, "00ASSETS $US2/00ASSETS"
```

## Charts
`f.section("Graphical Display").open()`, then `f.chart("Chart").read()`: the chart's type, drawn data points, dimensions and measures. Assert amounts on the grid.

## Save
`f.save()` presses `Create`, `Save`, `Order` or `Post` (or `action=`) once and returns the title only when SAP answers with a success message. It raises on an error message, an open popup (answer it with `f.action("<title>/<button>")`), a warning alone and `Save not required`.

## Leaving a form
A form with unsaved input, also after a refused `save()`, makes the browser ask before the page is left or closed. On macOS and Linux, with the default driver, `tx` can't answer that prompt, and later steps and sessions fail: save before the test leaves the page or closes the session.

## Messages and waits
- `f.messages()` returns the message area's texts. A missing required filter shows there after `f.go()`, and the grid stays empty.
- Each step waits for the server's answer. No `time.sleep()`.
