# Fields, Dropdowns, LOVs, Key Flexfields, and Validation

All field operations resolve controls strictly inside the active visible surface (the topmost visible modal/drawer first, else the active visible page/tab), ignoring dimmed background fields and hidden closed LOV dialogs retained in `#DhtmlZOrderManagerLayerContainer`.

## Basic Fields, Disambiguation, and Checkboxes

- `fusion.fill(label, value)` fills ADF inputs/textareas and Redwood `oj-input-text` / `oj-c-input-text` / `oj-text-area`. Labels are resolved from live DOM/JS properties (never raw `[[...]]` Knockout bindings or broken ADF `<label for>` pointers on composite LOVs). Disabled or read-only fields raise `NotSteerable`.
- **Duplicate labels:** when two visible fields share a label, pass `"Section > Label"` (for example `"Billing > Amount"`).
- `fusion.set_checkbox(label, state)` toggles ADF checkboxes, Redwood `oj-switch`, `oj-checkboxset`, and `oj-sp-flex-checkbox`.

## Selects, Dropdowns, and LOVs (`fusion.select` vs `fusion.select_lov`)

- `fusion.select(label, option)` handles:
  1. Native `<select>` / ADF `RichSelectOneChoice` (`::drop`) and ADF `inputSearch`
  2. Redwood `oj-select-single` and `oj-c-select-single` LOV dropdowns (such as `Legal Employer`, `Business Unit`, `Type`, `Job`) — automatically bypasses the `<oj-label data-oj-internal>` overlay, types the filter, and picks the matching option or `oj-table` row
  3. ADF `<af:inputComboboxListOfValues>` (such as `Category` on Create Journal) and `<af:inputListOfValues>` — delegates automatically, picking directly from the open dropdown when visible or searching in the `Search and Select` modal
- Use `fusion.select_lov(label, query, pick=None)` when you want to search by one substring and highlight a different row label before clicking **OK**:

```python
fusion.select("Legal Employer", "US1 Legal Entity")
fusion.select("Category", "Adjustment")
fusion.select_lov("Supplier", "Advanced", pick="Advanced Corp")
```

## Key Flexfields (`fusion.fill_kff`)

```python
fusion.fill_kff("Account", {"Company": "101", "Account": "1210", "Cost Center": "000"})
```

To look a segment up instead of typing its value, open the picker and use `fusion.select_lov("Account", "78630")` inside it, then `fusion.confirm_dialog("OK")`.

`fill_kff` opens the `*KBIMG` Account/Combination picker modal (or uses it if already open), sets `Alias` or individual segment comboboxes by label, clicks **OK**, and raises immediately if Fusion reports `"No valid combination"` or `"invalid"`. When a negative test intentionally submits an invalid combination, the modal remains open after the error so you can assert `fusion.messages()` and close it with `fusion.confirm_dialog("Cancel")`.

## Dates (`fusion.set_date`)

Unified date steering across all three Fusion date widgets:
1. Classic ADF `RichInputDate` (`::content`) — reformats ISO/slash input to match the field's locale hint
2. Redwood `oj-input-date`
3. Core Pack `oj-c-input-date-mask` 3-segment `spinbutton` (`Month`, `Day`, `Year`)

Pass dates as `YYYY-MM-DD` or `MM/DD/YYYY`.

## Validation, Banners, and Toasts

- `fusion.messages()` returns structured messages (`severity`, `field`, `text`, `source`) from ADF `#_FOd1::msgDlg`, `.p_AFError`, `.af_noteWindow`, KFF tooltips, Redwood `.oj-invalid` / `.oj-messaging-inline-container .oj-message-detail`, visible `[role="alert"]`, and `oj-c-message-toast`.
- Pre-mounted hidden Redwood banners (such as `#ojspPreferenceErrorBanner`) are automatically excluded.
- `fusion.errors()` returns error strings; `fusion.toast()` returns visible confirmation toast text; `fusion.dialog()` and `fusion.confirm_dialog(button)` inspect and confirm visible modals/drawers. `fusion.confirm_dialog("Close")` also uses the X of a dialog that has no Close button.

## Text Without a Field

`fusion.read(label)` also reads display-only values with a label beside or above them, such as `Supplier Number` or the Create Invoice totals: `fusion.read("Totals > Tax")`. Name the section, because short labels such as `Tax` repeat. Tax stays at its old value until the invoice is validated or `Calculate Tax` runs.

## SDK Locators Next to the Pack

Use the pack methods first. When a control needs an SDK locator, identify it by label and visibility:

```python
page = tb.web.page()
page.control("TextBox", business_params={"AssociatedLabel": "Taxpayer ID"}, visible=True)          # ADF
page.control("TextBox", params={"AriaLabel": "Search for items or services"}, visible=True)       # Redwood
```

`AssociatedLabel` belongs in `business_params`; in `params` it matches nothing. A header field and a table cell can share a label (`Number` and `Amount` on Create Invoice), so reach table cells through `fusion.table(...)`.

## Search Boxes (`fusion.search`)

```python
fusion.search("Search for items or services", "paper")
fusion.click_action("Bounty Paper Towel Extra Strength 12P > Add to Cart")
```

`fusion.search(label, text)` types the text and presses Enter; `fusion.fill` only types. In the Redwood catalog each search adds a keyword that narrows the previous one, so a second search can end in `0 items`. Start over with `fusion.click_action("Go back")` first.

## Repeated Test Data

A second invoice with the same supplier, date, amount and currency makes Oracle show a duplicate warning that waits for **Continue**. Use a different amount per run, or confirm it with `fusion.confirm_dialog("Continue")`.
