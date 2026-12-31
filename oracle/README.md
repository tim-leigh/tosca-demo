# Oracle Fusion regression tests

TBox SDK tests with the Oracle Fusion pack, built from the qTest project
**Oracle Fusion - Regression Testing** (158634). Each file is one qTest case
(`test_tc<N>_...` is TC-N).

| File | qTest case | Roles | State |
|---|---|---|---|
| `test_tc1_amend_procurement_contract.py` | TC-1 Amend Procurement Contract | Contract Manager, Contract Approver | Passing (standalone, ~4 min) |
| `test_tc2_amend_purchase_order.py` | TC-2 Amend Purchase Order | Buyer | Passing (standalone, ~4 min) |
| `test_tc3_approve_purchase_requisition.py` | TC-3 Approve Purchase Requisition | Requester, Requisition Approver | Passing (standalone, ~4 min) |
| `test_tc4_auto_approve_requisition.py` | TC-4 Auto-Approve Requisition Under Approval Limits | Requester | Passing (standalone, ~2 min) |
| `test_tc6_cancel_supplier_invoice.py` | TC-6 Cancel Supplier Invoice | AP Specialist | Passing (standalone, ~2 min) |
| `test_tc7_cancel_purchase_order.py` | TC-7 Cancel Purchase Order | Buyer | Passing (standalone, ~4 min) |
| `test_tc10_create_ad_hoc_payment.py` | TC-10 Create Ad Hoc Payment | Cash Manager (PHILIP.CAWLEY) | Passing (standalone, ~1.5 min) |
| `test_tc8_cancel_requisition_before_approval.py` | TC-8 Cancel Requisition Before Approval | Requester | Passing (standalone, ~2 min) |
| `test_tc9_cancel_sourcing_negotiation.py` | TC-9 Cancel Sourcing Negotiation | Category Manager | Passing (standalone, 3-7 min; waits for approval) |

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
On the demo pod `CASEY.BROWN` holds most roles (`CASEY.TULANE` is locked as
inactive). The Cash Manager is `PHILIP.CAWLEY`, the Contract Manager
`CALVIN.ROTH` (a Procurement Manager), and the approvers Fusion routes to
are `KYLE.HUTCHINS` (contracts) and `TIFFANY.IRVING` (requisitions over the
limit). Override one with
`ORACLE_FUSION_<ROLE>_USER`.

Shared flows (sign-in, sign-out and switch user, Submit with its confirmation,
Refresh until a state, purchase order create/search/open/change order,
requisition cart/submit/open/status) are in `fusion_common.py`.

## Tosca Cloud

Tosca Cloud finds the tests in `tricentis-automation-manifest.json` at the
repository root (tags `oracle-fusion` and `regression`, folder
`Oracle Fusion/oracle`). A test's first docstring line is its name in Tosca
Cloud (`TC-N <qTest name>`), the rest its description. After adding or
changing a test, run `tx manifest sync` and commit the manifest with it;
`tx manifest check` fails when it is stale.

## Demo pod notes

- **CDN 403 after the first Submit.** In a fresh browser, the pod's Akamai CDN
  refuses (`403 Access Denied`) the page refresh that follows the first Submit.
  Fusion has saved and submitted the document by then, but shows the native
  alert "A connection to the server has failed. (status=403)" instead of the
  confirmation. TBox cannot answer native alerts on Linux, so
  `fusion_common.guard_native_alerts()` records alerts on the page instead;
  the test then reloads Fusion and checks the result in Manage Orders.
- **Confirmation dialogs.** The pack treats Fusion's "Confirmation" message
  dialog after Submit as an error (`click_action("Submit")` raises
  `StepFailed`), so the tests click Submit with an SDK locator and check the
  dialog text themselves.
- **Change orders.** Lines for Midtown Computer Supplies pick up source
  agreement 52291, which makes the line Description read-only in the Lines
  table of a change order; it is edited on the line's Edit page. A change
  order also needs its own Description.
- Purchase requisitions: the tests never delete cart lines. A cart left by
  someone else is moved out with More Actions > Save for Later (it stays a
  Draft requisition).
- TC-5 (auto-create PO from an approved requisition) is not in the suite:
  it is blocked by the pod's setup, and no setup was changed.
  - The catalog laptops and paper towels are sourced from Inventory
    (Seattle), so their requisitions never become purchase orders
    (requisition 204461 stayed Approved).
  - A non-catalog request for Midtown Computer Supplies (requisition
    204462) picks up contract purchase agreement 52291, which has automatic
    sourcing and automatic order generation on, and buyer Calvin Roth.
    Generate Orders runs and skips the line; Process Requisitions shows
    "The requisition line wasn't processed into a purchase order because the
    price isn't negotiated."
  - The requester cannot mark a price as negotiated: neither the noncatalog
    request form nor Edit Line Details has the option.
  - TC-5 needs a catalog item on a blanket purchase agreement (negotiated
    prices) with automatic order generation, or the Negotiated option for
    requesters. A buyer step in Process Requisitions would make it TC-25's
    flow instead.
  - Left on the pod: 204462 in Calvin Roth's Process Requisitions queue and
    draft 204463 (saved for later).
- A requisition cancelled within seconds of Submit (before Fusion starts the
  approval) silently stays Pending approval; TC-8 retries the cancel.
- Orders and change orders for the Buyer approve automatically within about
  a minute; Status stays Open while a change order is pending.
