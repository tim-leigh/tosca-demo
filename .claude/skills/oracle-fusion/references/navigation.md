# Navigation, Tasks Drawer, and Redwood Flows

## Global Navigator (`fusion.navigate`)

Springboard tab strips scroll horizontally and persist the last-selected group server-side across sessions, so early tabs may start outside the viewport. Use `fusion.navigate(target)` to open the global Navigator and click a work area by visible label, `"Group > Item"`, or stable `nv_*` id suffix:

```python
fusion.navigate("Invoices")
fusion.navigate("General Accounting > Journals")
fusion.navigate("nv_itemNode_payables_payables_invoices")
```

If an item lives inside a collapsed group or under **Show More**, `navigate` expands it automatically and retries.

## Springboard Quick Actions (for example HCM `Hire an Employee`)

Some HCM and self-service tasks are Quick Actions on the Springboard rather than top-level Navigator work areas (for example `Hire an Employee` under `My Client Groups -> Show More`). Open them cleanly from Home:

```python
fusion.go_home()
fusion.open_tab("My Client Groups")
try:
    fusion.click_action("Hire an Employee")
except Exception:
    fusion.click_action("Show More")
    fusion.click_action("Hire an Employee")
```

## Returning Home (`fusion.go_home`)

Classic ADF work areas keep `/fscmUI/faces/FuseWelcome` in the URL while encoding taskflow state in `?_adf.ctrl-state=...`. Navigating to a cached URL with `_adf.ctrl-state` returns to the previous work area instead of Home. `fusion.go_home()` strips query parameters and opens the clean Springboard URL.

## Active-Region ADF Tasks Drawer (`fusion.open_task`)

`FndOverview` retains cached prior taskflow shells in the DOM. Clicking the first matching `[title="Tasks"]` icon can hit a stale region and trigger an `ORA_FSCM_UIAPP` incident error. `fusion.open_task("Create Invoice")` always targets the active visible region's Tasks toggle, waits for task links under `FOTRaT`, and clicks the matching link.

## Actions, Sections, Tabs, Guided Processes, and Journeys

- `fusion.click_action(label)` clicks a visible button or action link on the active surface (note the method name is `click_action`, not `action`). When several controls carry the label (every catalog card has `Add to Cart`), it fails with `MultipleFound` and lists the names to use; pass `"<section, row or card text> > <label>"` (`"LaserJet Pro M277dw Wireless All-in-One > Add to Cart"`), or use `table.row_action(row, label)`.
- `fusion.click_menu("Menu > Item")` opens an ADF menu and picks an item; add a level for a submenu (`"Invoice Actions > Approval > Initiate"`) or a section in front when two toolbars have the same menu (`"Lines > View > Columns > Show All"`). Leave out keyboard shortcuts: the item is `Validate`, not `Validate Ctrl+Alt+V`. A missing item fails and lists what the menu holds. An action that Oracle refuses in a banner across the page (`This action isn't applicable for the invoice in its current state.`) fails with `StepFailed` and that text.
- `fusion.expand_section(label)` expands a collapsed ADF `RichShowDetailHeader` section (such as `"Lines"` on Create Invoice); it is a no-op if already expanded.
- `fusion.open_tab(tab_name)` switches ADF tabs (`RichShowDetailItem`), Redwood `oj-tab-bar` tabs, and Redwood bottom `oj-navigation-list` tabs. Pack scanning always scopes to the active visible tab so hidden inactive tabs never starve scans.
- `fusion.dismiss_journey()` clicks **Continue Without Journey** when a Redwood entry point (such as Add Absence) intercepts navigation with a Contextual Journey Gallery.
- `fusion.continue_step()` advances Redwood `oj-sp-guided-process` steps by clicking **Continue** (or **Start** on a splash screen).
- `fusion.cancel_form()` clicks **Cancel** (including Redwood `More Actions -> Cancel` overflow menus) and confirms unsaved-changes prompts (`Yes` / `Discard` / `OK`). An invalid field blocks Cancel in ADF: the call then fails with `StepFailed` and the field's error. Correct the field and call it again.
