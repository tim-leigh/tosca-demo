---
name: tbox-web
description: "Covers web authoring with tx and the Automation SDK: finders, locator choice, iframes and shadow DOM, tabs, tables, dialogs, file uploads and downloads, single-page apps and the desktop browser extension. Use when driving a web page in Chrome, Edge or Firefox, when `tx open` fails, when a locator breaks on generated ids like `__button3`, or when a control sits in an iframe, a second tab or a table."
metadata:
  version: "18"
---

# Web authoring with tx

Syntax: `tx help web`, `tx help precedence`, `tx help table`.
Read [references/explore-and-write.md](references/explore-and-write.md) for the finder and action order, and [references/engines.md](references/engines.md) (Web) for dialogs and scrolling.
When `tx scan` or `tx run 'scan()'` prints a `Pack` line, install the pack if missing (`tx skill install` afterwards) and read that pack skill instead of writing raw locators for its widgets.

## SDK traps
- `TBox.session(...)` is a context manager: Python `with TBox.session(...) as tb:`, `using` in C# (IDisposable), try-with-resources in Java (AutoCloseable). The `tb` fixture closes it for you.
- Finders take keyword arguments. Never pass a bare string or `inner_text=`.
- `page.control("<BusinessType>", ...)` needs a business type first, such as `page.control("DatePicker", id="start")`. There is no `page.text()`. Use `page.element(...)`.
- Read the whole page text with `page.element(tag="BODY").read()`.
- Fill `os.environ` before you import `tricentis_automation`. Load `.env` with stdlib only.
- Extra browser flags such as incognito: `TBox.session(browser_args=["--incognito"])`, `$TBOX_BROWSER_ARGS` (`tx open` reads it too), or `tx open <url> --browser-arg --incognito` (repeatable).

## Locators
- Prefer `id`, `name`, `test_id` and `aria_label`.
- `name` and `aria_label` are the HTML attributes, not the visible label.
- An id with a generated part (`__clone12`, `__button3`, `__xmlview5`) changes between loads. Use `text=` or wildcard the stable part.
- The wildcard is `*`. `?` is not a wildcard.
- Address a table cell by its row values, not by position: `table(...).row(where={"Status": "Shipped"}).cell("Order")`.
- Use `css=` or `xpath=` only when no property works, and say why.
- Containers do not show in `tx scan`. Anchor with `Id=<id>` or CSS `#id` of the container: `Id=cart >> Button:InnerText=Remove`.

## Actions
- `click()` first. Use `click(simulated=True)` for hover menus, `mousedown` handlers and drags.
- Use `input("x", then="ENTER")` for text plus a key.
- A click at coordinates comes last.
- Set the text first. Switch to `typing_mode="keys"` only when the page ignores it, for example React inputs.

## Iframes, tabs, tables
- A control in an iframe or an open shadow root needs `steering={"CrossContextSearch": "True"}`.
- A link that opens a second tab: `tb.web.page(title="...")`. `tb.web.pages()` lists the tabs. CLI: `tx web page "<title>" read css=h1`.
- Several tables on a page fail as MultipleFound. A sticky header is often a copy of the table. Pick one by `id` or `index=2`.
- `InnerText` is raw page text. Check it with a wildcard string (`verify("*Total*")`) or `V.regex`, or read the cells.

## Dialogs
- Answer a native alert, confirm or prompt with `page.accept_dialog()` or `page.dismiss_dialog()`.
- A Windows dialog over the browser, such as Save As, is not part of the page. Read the `tbox-windows` skill.

## JavaScript on a control
- Use the normal calls first: input, click, read, verify, properties.
- Run a script on the element (`control.javascript("return el.dataset.state")`, CLI `tx javascript <target> <script>`) only when TBox has no call for it or that call failed.
- Never use it to get around a disabled or hidden control just to make a test pass.

## Uploads
- Always `upload(path)` (CLI `tx upload <target> <file>...`) on the `<input type=file>` itself. The code is the same on every driver.
- Never click the button first and never steer the Windows file dialog.
- Behind a styled button (Fiori FileUploader and similar) target the hidden file field by its id: `page.button(id="...")`, CLI `Button:Id=...`.
- A `display:none` field is not in `tx scan`. Find its id with `tx javascript "return Array.from(document.querySelectorAll('input[type=file]'), e => e.id).join()"`.
- Several files: a list, on a field that takes several. At most 100 MB in total.

## Downloads
- WebDriver Chrome and Firefox: files land in the `downloads` folder of the run output, and the result of the action prints `downloaded: <path>`.
- Extension Chrome and Edge: the browser's own download folder (the one in its default profile, else the user's Downloads). tx watches it and prints the same line.
- WebDriver Edge, IE mode, cdp, Island and phone browsers: tx sets no folder, watches none and prints no line.
- Wait for a file with `tb.tasks.call("FileExistence", {"Directory": folder, "File": V.wait_on("*.pdf")}, timeout=30000)`. A plain value checks once and ignores the timeout.

## Single-page apps
- A tab can crash after many screens. Between apps in one test call `tb.open(url, fresh=True)` or `tb.web.reload()`. Both keep the login.

## Screenshots
- `page.screenshot(file)` and `tasks.print_screen` take the page when the test last worked in a browser, else the whole active monitor (Windows), so other open windows can be in it. `select_screen="Everything"` makes `print_screen` take all screens. With `extension` they take the active tab of the browser, which can be another tab than the one the test worked on. A failed step gets a picture by itself on a page or phone only, never of the desktop.

## Browser drivers
- `webdriver`: the default and the most stable. Starts its own browser. Use it unless you have a reason not to.
- `cdp`: faster to run, but not the default. Starts its own browser. If a test is unreliable with it, switch to `webdriver`. CLI: `tx open <url> --driver cdp [--browser-path <exe>] [--headed]`.
- `extension`: works in the browser you already use, with your sign-ins. Windows only, needs the Tricentis extension. CLI: `tx open <url> --driver extension --browser chrome|edge`.

## Use a browser that is already open
"Use my open browser", "I'm already signed in there" or "attach to my Chrome" means `--driver extension`. `webdriver` and `cdp` start their own browser and can't attach to it. Don't try a debug port.

1. `tx browser install-extension --browser <chrome|edge> --check` prints the `state`.
2. If it isn't `enabled`, run it without `--check`. It opens the browser's extensions page. If tx can't open it, the `instruction` says so.
3. Give its `instruction` to the user, ask them to click the enable toggle, and wait for them. Don't click it yourself and never close their browser.
4. Run `--check` until it prints `enabled`. `unknown` means tx can't tell, such as with a custom user data folder: go on.
5. `tx open <url> --driver extension --browser <chrome|edge>` opens the page in a new tab.

If the install is blocked (company policy), ask the user to install the extension from the browser's store.

**A tab that is already open:** don't run `tx open`. `tx scan --engine Html` scans the one window it finds. With several, it lists their `--root` targets. Then pass `--root 'HtmlDocument:Title=<title>*;browser=Chrome'` to the scan and to every step. SDK: `TBox.session(driver="extension", browser="chrome")`, then `tb.web.page(title="<title>*")` without `tb.open`. With `driver="extension"`, a script on a page without a title or url runs in the browser's active tab (name the page to be sure of the tab), and a returned Promise fails there.

Joining a browser that tx opened itself is something else and works with `webdriver` and `cdp`: `tx open <url>`, then `TBOX_SHARED=1` for the test. The test takes the driver of that session.
