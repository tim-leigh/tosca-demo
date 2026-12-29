---
name: oracle-fusion
description: "Use when `tx run 'scan()'` shows `Pack     oracle-fusion`, or the app is Oracle Fusion Cloud Applications (`*.fa.*.oraclecloud.com`, `*.fs.*.oraclecloud.com`, `*.ds-fa.oraclepdemos.com`, `/fscmUI/`, `/hcmUI/`, `/crmUI/`, `/xmlpserver/`). Read together with the tbox-coded-tests skill."
metadata:
  version: "3"
---

# Oracle Fusion Cloud Applications with `OracleFusion`

Install the pack with `pip install tricentis-automation-pack-oracle-fusion` and install skills with `tx skill install`.

This hybrid pack disables TBox's built-in `OracleAdf` framework on pack steps and provides active-surface scanning and steering across **Classic Oracle ADF**, **Redwood (Oracle JET 20.0)**, and **BI Publisher (`/xmlpserver`)**.

**Read references lazily — do not read all files under `references/` upfront.** Open only the reference needed for the task you are automating.

## Imports and Quick Start

- Python: `from tricentis_automation.oracle_fusion import OracleFusion`
- C#: `using Tricentis.Automation.OracleFusion;`
- Java: `import com.tricentis.automation.oraclefusion.OracleFusion;`
- JS/TS: `import { OracleFusion } from 'tricentis-automation-pack-oracle-fusion';`

```python
import os
from tricentis_automation import Secret, TBox
from tricentis_automation.oracle_fusion import OracleFusion

tb = TBox.session()
tb.open(os.environ["ORACLE_FUSION_APP_URL"], timeout=90000)
fusion = OracleFusion(tb)
fusion.login(os.environ["ORACLE_FUSION_USER"], Secret.from_env("ORACLE_FUSION_PASSWORD"))
fusion.navigate("Invoices")
fusion.open_task("Create Invoice")
```

- **Open the app URL first:** call `tb.open(app_url)` and `fusion.login(...)` (a no-op if already signed in) before calling `navigate()` or `scan()`. Never open the identity `/ui/v1/signin` URL directly.
- **Explore in batches, not 1-step `tx run` loops:** run 4–6 steps in one short Python script against `TBox.session(shared=True)` (printing `tb.components()`, `fusion.page_title()`, `fusion.floorplan()`, `fusion.messages()`) instead of one shell call per click.
- **Join an open `tx` browser from a script:** set `TBOX_SHARED=1` and `TX_SESSION=<name>`, then call `tb.web.page(title="*")` before `OracleFusion(tb)`. Without it the script has no page.
- **Take labels from the pack scan (`tx run 'scan()'`), not ids from `tx scan`.** ADF ids such as `_FOpt1:_FOr1:0:...::content` change with the page.
- **Standalone pytest vs `tx run`:** `tx run` pre-binds `tb`, `s`, `c()`, `scan()`, and `fusion`. Standalone pytest files do **not** have `tb.c(...)` or `s`; use `OracleFusion(tb)`, `fusion.click_action(...)` (not `fusion.action(...)`), and `tb.web.page()` (a method call, not a property).

## Core Methods (exact Python signatures)

- **Session & state:** `login(username, password, timeout_ms=90000)`, `wait_ready(timeout_ms=45000)`, `stack()`, `page_title()`, `floorplan()`.
- **Navigation & actions:** `go_home()`, `navigate(target)` (visible label, `"Group > Item"`, or `nv_*` suffix), `open_task(task_name)` (active-region ADF Tasks drawer), `open_tab(tab_name)`, `expand_section(label)` (collapsed ADF section), `click_action(label)`, `click_menu(path)` (`"Invoice Actions > Validate"`, submenus too), `continue_step()`, `dismiss_journey()`, `cancel_form()`.
- **Forms:** `read(label)` (also display-only values: `"Totals > Tax"`), `fill(label, value)`, `search(label, text)` (types and presses Enter), `select(label, option)` (handles `<select>`, ADF `::drop`, Redwood `oj-select-single` LOVs, and ADF combobox/modal LOVs), `select_lov(label, query, pick=None)` (when search query differs from the picked row), `set_date(label, value)`, `fill_kff(label, segments)`, `set_checkbox(label, state)`. Use `"Section > Label"` when two visible fields or buttons share a label.
- **Tables & grids (`t = fusion.table(name=None)`):**
  - Read & search: `t.headers()`, `t.rows()`, `t.row_count()`, `t.find(text)` (`.row`, `.cells`), `t.row_where(where, nth=1)` (`.row`, `.values`), `t.record_at(row)` (`row: int`, 1-based), `t.read_cell(row_match, column)`.
  - Steer & edit: `t.click_row(match)`, `t.click_cell(row_match, column)`, `t.has_active_editor()`, `t.expand_row(match)`, `t.edit_cell(row_match, column, value)`, `t.add_row()`, `t.row_action(row_match, action_label)`.
  - `match` and `row_match` are `str` (`"1"` for row 1, or a case-insensitive cell text substring — never an `int`); `record_at(row)` takes a 1-based `int`.
  - Columns that share a label are named by their group: `"Purchase Order > Number"`, `"Monday, December 28 > Start"`. Take names from `t.headers()`.
- **Dialogs & validation:** `messages()`, `errors()`, `toast()`, `dialog()` (`None`, or `.title`, `.kind`, `.body_text`, `.buttons`, `.is_error`), `confirm_dialog(button=None)`.

## Key Rules

- Never retry a failed sign-in; accounts lock. Pass passwords via `Secret.from_env(...)`.
- Never rely on `location.href` on Classic ADF `FndOverview`/`FuseWelcome` — dynamic taskflows swap regions without changing the URL. Check `fusion.page_title()` and `fusion.floorplan()`.
- Prefer `fusion.navigate("Group > Item")` for work areas; for Springboard-only Quick Actions (such as HCM `Hire an Employee`), call `fusion.go_home()`, `fusion.open_tab("My Client Groups")`, click `Show More` if needed, then `fusion.click_action("Hire an Employee")`.
- Use `fusion.go_home()` instead of navigating to a saved `FuseWelcome?_adf.ctrl-state=...` URL.

- A step that did nothing fails; fix the cause it names, do not wrap it in `try`. `MultipleFound`: use the full column name or `"Section > Label"`. `StepFailed` from `cancel_form()`: correct the invalid field it lists, then cancel again.
- Some menu items save the form: `Invoice Actions > Calculate Tax` saves a new invoice, and `cancel_form()` does not undo it.

## References (read only what your page needs)

| Read | When |
| --- | --- |
| `references/login.md` | Sign-in, IDCS redirects, headless user-agent, and dual-stack settle behavior |
| `references/navigation.md` | Navigator, Springboard Quick Actions, ADF Tasks drawer, Guided Processes, Journey gates, and `cancel_form()` |
| `references/forms-lov-kff.md` | Fields, dropdowns, LOVs (`select` vs `select_lov`), Key Flexfields, dates, `"Section > Label"`, and validation |
| `references/tables-and-grids.md` | ADF `RichTable`, Redwood `oj-table`, `oj-data-grid`, `find`/`row_where`/`record_at`, `click_cell`/`has_active_editor`, and `expand_row` |
