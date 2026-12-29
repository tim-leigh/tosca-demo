# Sign-in and Settle Behavior

## Session Start Order

Always open the Fusion application URL (`/fscmUI/`, `/hcmUI/`, or `/crmUI/`) and call `fusion.login(...)` before calling `fusion.navigate(...)` or `tb.scan()`:

```python
tb.open(os.environ["ORACLE_FUSION_APP_URL"], timeout=90000)
fusion = OracleFusion(tb)
fusion.login(os.environ["ORACLE_FUSION_USER"], Secret.from_env("ORACLE_FUSION_PASSWORD"))
```

Fusion redirects unauthenticated sessions automatically to Oracle Identity Cloud Service (`/ui/v1/signin`). Opening `/ui/v1/signin` directly displays a bookmark error with no sign-in form.

When running headless Chrome, ensure the browser sends a standard Chrome user agent (not `HeadlessChrome`) so the gateway does not return `Access Denied` before the sign-in screen.

## `fusion.login(username, password, timeout_ms=90000)`

- If the browser is already signed into Fusion, `login` returns immediately (safe to call at the start of every test).
- If `Access Denied` appears, `login` fails immediately without submitting credentials.
- On the IDCS sign-in form, `login` enters the username and password into the Oracle JET fields (`idcs-signin-basic-signin-form-username|input`, `idcs-signin-basic-signin-form-password|input`), handles two-step username-then-password flows, and clicks **Next** at most once per stage.
- Pass credentials through `Secret.from_env("ORACLE_FUSION_PASSWORD")`. Never log or hardcode passwords, and never retry a rejected login (accounts lock).

## `fusion.wait_ready(timeout_ms=45000)`

`wait_ready` detects the active stack (`adf`, `redwood`, `bip`, `signin`) automatically:

- **Classic ADF:** waits for `AdfPage.PAGE.isSynchronizedWithServer() === true`, absence of visible `AFBlockingGlassPane` / `.p_AFBusy` overlays, and zero in-flight non-poller PPR requests (background `RichPoll` and MCA traffic is ignored).
- **Redwood (Oracle JET 20.0):** waits for `oj.Context.getPageContext().getBusyContext().isReady()`, zero visible progress circles/skeletons/`Loading...` table placeholders, and zero in-flight REST requests. If a Visual Builder landing page keeps `BusyContext` busy for more than 8 seconds, `wait_ready` automatically falls back to DOM and REST quiescence so tests do not deadlock.
- **Fail-fast errors:** Akamai `Access Denied`, session expiry redirects back to `/ui/v1/signin`, and ADF `ORA_FSCM_UIAPP` incident modals fail immediately with a clear error message.
