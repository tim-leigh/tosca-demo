"""Shared helpers for the Oracle Fusion regression tests.

The tests come from the qTest project "Oracle Fusion - Regression Testing"
(158634). Each test file names its qTest case (TC-n) in its docstring.

Configuration, all from the environment:

| Variable | Default | Meaning |
|---|---|---|
| `ORACLE_FUSION_APP_URL` | the saasfademo1 dev46 demo pod | Fusion URL the tests open |
| `ORACLE_FUSION_PASSWORD` | (none) | Password shared by the demo users |
| `ORACLE_FUSION_<ROLE>_PASSWORD` | (none) | Password for one role; wins over the shared one |
| `ORACLE_FUSION_<ROLE>_USER` | see `DEFAULT_USERS` | Username for one role |

Never put a password in this repo.
"""

from __future__ import annotations

import os

from tricentis_automation import Secret
from tricentis_automation.oracle_fusion import OracleFusion

DEFAULT_APP_URL = (
    "https://fa-esll-dev46-saasfademo1.ds-fa.oraclepdemos.com"
    "/fscmUI/faces/FuseWelcome?fndThemeName=Vision_Default"
)

# Role (as the qTest steps name it) -> demo-pod username.
DEFAULT_USERS = {
    "BUYER": "CASEY.BROWN",
}


def app_url() -> str:
    return os.environ.get("ORACLE_FUSION_APP_URL", DEFAULT_APP_URL)


def _role_key(role: str) -> str:
    return role.upper().replace(" ", "_")


def user_for(role: str) -> str:
    key = _role_key(role)
    user = os.environ.get(f"ORACLE_FUSION_{key}_USER") or DEFAULT_USERS.get(key)
    if not user:
        raise KeyError(
            f"No user for role {role!r}: set ORACLE_FUSION_{key}_USER or add it to DEFAULT_USERS"
        )
    return user


def password_for(role: str) -> Secret:
    key = _role_key(role)
    for var in (f"ORACLE_FUSION_{key}_PASSWORD", "ORACLE_FUSION_PASSWORD"):
        if os.environ.get(var):
            return Secret.from_env(var)
    raise KeyError(f"Set ORACLE_FUSION_{key}_PASSWORD or ORACLE_FUSION_PASSWORD")


def sign_in(tb, role: str) -> OracleFusion:
    """Open Fusion and sign in as the test user for `role` (e.g. "Buyer")."""
    with tb.group(f"Sign in as {role}"):
        tb.open(app_url(), timeout=90000)
        fusion = OracleFusion(tb)
        fusion.login(user_for(role), password_for(role))
        fusion.wait_ready()
        return fusion


# Fusion (ADF) reports a failed background request with a native alert such as
# "A connection to the server has failed. (status=403)". TBox cannot answer
# native alerts on Linux, so one alert blocks every later step. This script
# records alerts and failed requests in sessionStorage instead; the test still
# checks the outcome of its step and can show the record when that fails.
_ALERT_GUARD_JS = r"""
(function () {
  sessionStorage.removeItem('__txAlertGuard');
  if (window.__txAlertGuard) { return 'already'; }
  window.__txAlertGuard = true;
  function rec(s) {
    try {
      var a = JSON.parse(sessionStorage.getItem('__txAlertGuard') || '[]');
      a.push(new Date().toISOString() + ' ' + s);
      sessionStorage.setItem('__txAlertGuard', JSON.stringify(a.slice(-30)));
    } catch (e) {}
  }
  window.alert = function (m) { rec('alert: ' + m); };
  var open = XMLHttpRequest.prototype.open, send = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.open = function (m, u) { this.__txUrl = m + ' ' + u; return open.apply(this, arguments); };
  XMLHttpRequest.prototype.send = function () {
    var x = this;
    x.addEventListener('loadend', function () {
      if (x.status >= 400 || x.status === 0) { rec('xhr ' + x.status + ' ' + String(x.__txUrl).slice(0, 300)); }
    });
    return send.apply(this, arguments);
  };
  return 'installed';
})()
"""


def guard_native_alerts(tb) -> None:
    """Record Fusion's native alerts on the current page instead of letting them block TBox.

    Each call also clears what an earlier call recorded."""
    result = tb.web.page(title="*").javascript("return " + _ALERT_GUARD_JS.strip())
    assert result in ("installed", "already"), f"Alert guard not installed: {result!r}"


def guarded_alerts(tb) -> list[str]:
    """Alerts and failed requests recorded by `guard_native_alerts` in this tab."""
    import json

    raw = tb.web.page(title="*").javascript("return sessionStorage.getItem('__txAlertGuard') || '[]'")
    return json.loads(raw)
