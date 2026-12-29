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
    "BUYER": "CASEY.TULANE",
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
