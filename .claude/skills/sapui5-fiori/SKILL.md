---
name: sapui5-fiori
description: "Use when `tx run 'scan()'` shows `Pack     sapui5-fiori`, or the app is an SAP Fiori launchpad, UI5 app, SAP GUI for HTML (WebGUI) transaction or Web Dynpro ABAP app, or a SAP test needs data it should not build in the UI. Read together with the tbox-coded-tests skill."
metadata:
  version: "24"
---
# SAP Fiori and UI5 pages with the typed `Fiori` SDK
Install the standalone `sapui5-fiori` pack with `pip install tricentis-automation-pack-fiori` and refresh agent skills with `tx skill install`. No experimental flag is required.
**Read references lazily — do NOT read all files under `references/` upfront.** Read only the single reference named in a scan's `Pack` line (e.g. `references/fe-v4.md`, `references/webdynpro.md` or `references/webgui.md`), or `references/data-apis.md` when you need test data.
## Quick start (Python — sign-in, app navigation, save, and groups)
```python
from tricentis_automation import Secret, TBox
from tricentis_automation.fiori import Fiori

tb = TBox.session(shared=True)  # in pytest: close in finally unless TBOX_SHARED=1
f = Fiori(tb)
f.login(f"{base_url}#SalesOrder-manageV2", user, Secret.from_env("FIORI_PASSWORD"))
# Later in the same session: f.open_app("PurchaseOrder-manage", fresh=True)
with tb.group("Create sales order"):
    ...
    title = f.save()  # clicks Create/Save/Order/Post, confirms Warnings, waits; raises unless SAP confirms it saved
```
- **Explore in batches, not 1-step CLI loops:** Run 4–6 steps in one Python script against `TBox.session(shared=True)` (printing `tb.components()`, `f.page_title()`, `f.messages()`, dialogs) instead of 1 shell call per click or `tx scan` loops. Load `.env` files with pure stdlib (`Path(...).read_text().splitlines()`, never `import dotenv`).
- C#: `using Tricentis.Automation.Fiori; var f = new Fiori(tb);` · Java: `import com.tricentis.automation.fiori.*; Fiori f = new Fiori(tb);` · JS/TS: `import { Fiori } from 'tricentis-automation-pack-fiori'; const f = new Fiori(tb);`

## Scanning pack components during exploration
- Toggle packs per session without mutating `TX_PACKS` using `tb.use_packs("sapui5-fiori")` / `tb.use_packs("off")` / `tb.use_packs("on")`.
- Run `tx run 'scan()'` (where `f = Fiori(tb)` is pre-bound), or `tx run 'scan(raw=True)'` for a one-off raw TBox scan. Scan once per new screen, never inside a test: the scan line shows the `f.` call, and `f.field(...)` resolves live.

## Typed handles (pick the accessor matching the control's kind)
- Lifecycle & navigation: `f.login(url, user, Secret.from_env(...))`, `f.open_app(intent, fresh=False)`, `f.wait_ready(timeout=30000)`, `f.save(action=..., confirm_warnings=True)`
- Fields & filters: `f.field(name)` (`.read()`, `.set(v)`/`.input(v)`, `.add(v)`, `.clear()`, `.value_help(column=..., text=..., search=...)`, `.open_value_help() -> title`, `.range_to(v)`, `.is_editable()`, `.description()` for the text SAP shows beside a key), `f.adapt_filters()` (`.add(field)`, `.remove(field)` — no `.confirm()` needed)
  - Check values by kind: `.expect(v)` waits for the whole value, `.number()` / `.verify_number(1234.5)` compare amounts as numbers, `.date()` gives `YYYY-MM-DD` (user's format). A checkbox takes `"true"` / `"false"`.
  - `set(v)` replaces a multi-value filter's tokens; `add(v)` keeps them and adds one (a MultiInput token or a MultiComboBox option). Use values the field accepts: a refused one stays as typed text, not a token.
  - `open_value_help()` leaves the dialog open and returns its title: `dlg = f.dialog(title)`, read `dlg.virtual_grid("Items")` or `dlg.field("Search")`, then `dlg.action("Cancel").click()`.
  - `range_to(v)` works on smart-filter ranges and on WebGUI selection screens (`ME2N`, `FBL3N`: the "to" box on the line of the "from" box).
- Variants: `f.variants()` is the filter bar's variant management, `f.variants(True)` the table's: `.current()`, `.names()`, `.select(name)`, `.is_modified()`. Selecting a variant that runs the search can fold the header away: `f.action("Expand Header").click()` brings the filter bar back.
- Actions & feedback: `f.action(name).click()`, `.read()` (the control's text: a button label, a tile's title and subtitle, a menu item), `.is_enabled()`, `f.go()`, `f.back()`, `f.messages()`, `f.toast()`, `f.page_title()`
- Popovers and menus: an open one is a `Popover` component in the scan with its items (`Select View`, a Billing menu button, the user menu); its items resolve as `f.action("<item>")`, disabled ones read `is_enabled() == False`.
- Launchpad shell bar: `f.action("Notifications")` (`"0 Notifications"` also works), `f.action("Help")`, `f.action("Profile")` (the user menu; also `"User Actions Menu"`; then `f.action("About")`, `"Settings"`, `"App Finder"`), `f.field("Shell Search").set("purchase order")` (opens the box, types, presses Enter; result tiles resolve with `f.action("<tile title>")`). Spaces/tabs that appear twice need `f.section("1.Purchasing").open()`.
- Tables & grids:
  - `f.growing_table(name)`: `.count()`, `.headers()`, `.items()` (`.columns`, `.rows`, `.hint` when there is more), `.records()`, `.find(text)`, `.row(where=...)`, `.open(row)`, `.select(row)`, `.deselect(row)`, `.load_more()`
  - `f.virtual_grid(name)`: same calls, **no `load_more()`** — use `items(first=N)`, `find()`, or `row(where=...)`. Lists, trees (`.expand(text)`, `.collapse(text)`, `row(where={"Path": "Parent/Child"})`), classic ABAP lists and step loops read through it too
  - `f.editable_table(name)`: `.add_row({...}) -> int` (1-based row number), `.set_row(row, {...})` (`commit="none"` types without Enter; a WebGUI status-bar Error alone does not raise: read `f.messages()`), `.items()`, `.row(where=...) -> FioriTableRow`, `.find(text)`
  - `row = tbl.row(where=...)` returns a `FioriTableRow` (`row.number`, `row.values`, `row.cell(col).read()` / `.expect(v)` / `.double_click()`, `row.open()`, `row.select()`); `where` matches a whole cell, its text or key in `Text (KEY)`, or `*`; `tbl.open(n)` / `tbl.select(n)` take `int` `row.number` (and `select(n)` checks inline row `sap.m.CheckBox` columns such as Post Goods Receipt `"OK"`).
- Sections, charts, dialogs: `f.section(name)` (`.open()`, `.read()`, `.items()`, `.count()`, `.headers()`), `f.chart(name).read()`, `f.dialog(title)` (`.read()`, `.action(name).click()`, `.field(name)`)

## Common S/4HANA Fiori intents (`f.open_app(intent, fresh=True)`)
Skip Launchpad search when you know the app: `SalesOrder-manageV2` (*Manage Sales Orders V2*), `PurchaseOrder-manage` (*Manage Purchase Orders*), `PurchaseOrder-createGR` (*Post Goods Receipt for Purchasing Document* — select item row with `f.growing_table("Items").select(1)`, set both `Document Date` and `Posting Date`, click `f.action("Post").click()`, read `f.dialog("Success").read()`), `MaterialMovement-displayList` (*Material Documents Overview*), `AccountingDocument-postGLDocument` (*Post General Journal Entries*), `BusinessPartner-manage` (*Manage Business Partner Master Data*).

## Fast SAP OData APIs (`f.data`) — setup and cleanup only
Use `f.data` for setup data (an existing PO, sales order, stock, business partner), master-data discovery and cleanup; check what the test asserts in the UI. Calls run in ~1 s on the signed-in browser session (no passwords, automatic CSRF on writes) and log steps; **only the step the test asserts runs in the UI**:
```python
f.data.apis()  # -> SapApiCatalog (v2, v4 — e.g. API_SALES_ORDER_SRV, API_PURCHASEORDER_PROCESS_SRV, API_MATERIAL_STOCK_SRV)
rows = f.data.api("API_SALES_ORDER_SRV").entity("A_SalesOrder").list(filter="SoldToParty eq '17100001'", top=5)
stock = f.data.api("API_MATERIAL_STOCK_SRV").entity("A_MatlStkInAcctMod").list(filter="Material eq 'TG11' and Plant eq '1710'", top=5)
```
Read `references/data-apis.md` for SD, MM, FI, Warehouse, and Master Data APIs, plus `create`/`update`/`request`.

## SAP-wide gotchas
- `key <Name>` on a field's scan line is language-independent (`f.field("PurchasingOrganization")`). Numbered names (`1.Sold-to Party`, `Group.Label`) are used as shown.
- **SAP remembers per user** between runs: filter-bar variants and tokens, table layouts, collapsed sections, last values. Explicitly `set()` or `clear()` what a test depends on.
- **Names and waits are strict:** a name two controls share raises and lists `1.Name`, `2.Name`; a page that does not settle raises. **After reading `f.dialog("Success")`, close it** (`f.dialog("Success").action("OK").click()`); `f.save()` closes it itself, and `f.toast()` then gives its text (the document number).
- **A test is not `tx run`:** `tx run` keeps one shared session with `f` bound, for exploring; a test makes its own in a pytest fixture (`tb = TBox.session()`, `yield Fiori(tb)`, `tb.close()`).
- **Drafts and refused saves:** use `f.save()` to save and settle; it raises unless SAP confirms. A button click (`f.action("Post").click()`) does not raise when SAP refuses, so assert the success message (`f.messages()` or the Success dialog). `f.messages()` returns UI5 messages or the WebGUI status bar. Leaving an unsaved draft opens a confirmation (`f.dialog("Warning").action("Discard Draft").click()`). **Leaving an opened draft with Back asks Order / Keep Draft / Discard Draft and the default is Order, which posts it:** answer with `Discard Draft` or `Keep Draft`, never the dialog's OK. In a list report, set `f.field("Editing Status").set("All (Hiding Drafts)")` when a test opens rows.
- **Waiting:** use `f.wait_ready()` or `target.verify(True, prop="Visible", timeout=30000)` — never `time.sleep()` and never rely on `target.exists(timeout=...)` to wait across page transitions.
- **SAP GUI for HTML (WebGUI):** both Launchpad WebGUI tiles and standalone `/sap/bc/gui/sap/its/webgui?...&~transaction=<TCODE>` screens are claimed by this pack (`f.field("Enter transaction code").set("/nME53N")`). Read `references/webgui.md`.

## References (read only the one your page needs)

| Read | When |
| --- | --- |
| `references/fe-v4.md` | scan shows `FE V4` (`sap.fe` / `sap.ui.mdc` apps such as Manage Sales Orders V2) |
| `references/create-and-edit.md` | create/edit pages, `editable_table`, item rows, choices, saving, drafts, toasts, blocking dialogs |
| `references/names-filters-tables.md` | a name fails; filter bars, dates, value help, Adapt Filters; growing tables vs virtual grids |
| `references/object-page.md` | display pages: sections, header fields, charts, View By, T-account views |
| `references/webgui.md` | SAP GUI for HTML (WebGUI) transactions: `FB50`, `MIGO`, `ME21N`, `VA01`, status bar, STCS tables, popups |
| `references/webdynpro.md` | scan shows `Web Dynpro ABAP app`: filters, value help, views, analytical grids and hierarchies, charts, menus, save |
| `references/app-post-gl.md` | Post General Journal Entries (`#AccountingDocument-postGLDocument`) app-specific patterns |
| `references/data-apis.md` | SAP test data over `f.data`: SD/MM/FI/Warehouse OData client (`apis`, `check`, `api().entity()`, `request`) |
