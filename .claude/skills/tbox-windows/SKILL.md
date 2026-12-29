---
name: tbox-windows
description: "Covers Windows desktop authoring with tx: UIA, Win32, .NET WinForms and WPF, image-based matching and the TN3270 terminal. Use when a tx scan names this skill, when driving Notepad, Character Map or another Windows program, when a Windows dialog such as Save As or a message box opens, when a canvas or remote desktop shows no controls, or when connecting to a mainframe terminal."
metadata:
  version: "18"
---

# Windows desktop authoring with tx

Desktop engines run on Windows. Linux and macOS return `NotSupported` for them.
Syntax: `tx help uia`, `tx help winx`, `tx help dotnet`, `tx help image`, `tx help terminal`.
Read [references/engines.md](references/engines.md) (Image and Terminal) for details.

## Scan
- `tx scan --engine Uia|WinX|DotNet` scans a window by engine. It needs no title.
- Name a window as the SDK does: `tx win32 window "Character Map" scan`, `tx desktop window "*Notepad" scan`.
- Several windows match: the scan lists root refs (`w1`, `w2`). Scan one with `tx scan w2`.
- After a desktop step, `tx screenshot shot.png` takes the whole active monitor (Windows), never one window, so other open windows can be in the picture.
- A very large screen can take over a minute. Narrow the scan with a filter, `--business-type` or `--root`.

## Choose the engine
- Each engine has its own `tx help <engine>` page. Read it before you pick.
- Use `DotNet` for WinForms and WPF programs.
- Use the image engine only for canvases, games and remote desktops.

## Keys
- Send keys to a window with `tx desktop keys <keys> --title <window title>`.
- Keys are the last resort. Buttons get `click()`.
- Start a program with `tx desktop start <path>`.

## Dialogs, windows and the clipboard
TBox has standard tasks for these. Do not write a helper. `tx task --list window` lists them and `tx task <Name> --help` shows the parameters.
- Save As: `tb.tasks.save_as("Save As", r"C:\out\a.pdf")` waits for the dialog, types the path and clicks Save. Add `confirmation_popup_caption="Confirm Save As"` to answer the overwrite prompt.
- If Windows is not in English, also pass `file_name_label=` and `button=`. The defaults are `File name` and `Save`.
- Message box: `tb.tasks.dialog("<caption>", "Yes")`.
- Wait for, check, close or resize a window: `tb.tasks.call("WindowOperation", {"Caption": "<caption>", "Operation": "Wait On Open", "Timeout": "10s"})`.
- Programs and clipboard: `tb.desktop.start()`, `tb.desktop.close()`, `tb.desktop.clipboard()`, `tb.desktop.set_clipboard()`.

## Image-based matching
- `tb.image.screen().button("go.png")` matches a reference image on the whole screen.
- Crop the PNG at the screen scale and in the control's resting look. A hover or focus look is not found.
- `accuracy=` is the percent to match. The default is 95.
- `click()`, `exists()` and `read()` (OCR) work.

## TN3270 terminal
- CLI: `tx terminal connect <server> <port>`, `screen`, `input --label Userid alice`, `press enter`, `wait "Welcome"`.
- SDK: `screen = tb.terminal.connect(server, port)`, then `screen.field(label="Userid").input("alice")`.
- `input` sends no key. Press `enter` afterwards.
- Not covered: TLS, TN5250 and PA keys.
