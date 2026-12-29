# Oracle Fusion regression tests

TBox SDK tests with the Oracle Fusion pack, built from the qTest project
**Oracle Fusion - Regression Testing** (158634). Each file is one qTest case
(`test_tc<N>_...` is TC-N).

| File | qTest case | Roles | State |
|---|---|---|---|
| `test_tc2_amend_purchase_order.py` | TC-2 Amend Purchase Order | Buyer | Draft, not yet run |

## Run

```bash
pip install -r requirements.txt
tx auth
export ORACLE_FUSION_PASSWORD=...   # or ORACLE_FUSION_<ROLE>_PASSWORD
pytest oracle
```

On Linux, tx also needs the ASP.NET Core Runtime 10
(`apt-get install aspnetcore-runtime-10.0`).

Users, URL and password variables are described in `fusion_common.py`.
