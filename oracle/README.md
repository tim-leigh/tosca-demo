# Oracle Fusion regression tests

TBox SDK tests with the Oracle Fusion pack, built from the qTest project
**Oracle Fusion - Regression Testing** (158634). Each file is one qTest case
(`test_tc<N>_...` is TC-N).

| File | qTest case | Roles | State |
|---|---|---|---|
| `test_tc1_amend_procurement_contract.py` | TC-1 Amend Procurement Contract | Contract Manager, Contract Approver | Passing (~4-5 min) |
| `test_tc2_amend_purchase_order.py` | TC-2 Amend Purchase Order | Buyer | Passing (~4-10 min; waits for approval) |
| `test_tc3_approve_purchase_requisition.py` | TC-3 Approve Purchase Requisition | Requester, Requisition Approver | Passing (~4 min) |
| `test_tc4_auto_approve_requisition.py` | TC-4 Auto-Approve Requisition Under Approval Limits | Requester | Passing (~2 min) |
| (none) | TC-5 Auto-Create Purchase Order From Approved Requisition | Requester, Buyer | Blocked by the pod's setup (see below) |
| `test_tc6_cancel_supplier_invoice.py` | TC-6 Cancel Supplier Invoice | AP Specialist | Passing (~2 min) |
| `test_tc7_cancel_purchase_order.py` | TC-7 Cancel Purchase Order | Buyer | Passing (~4 min) |
| `test_tc8_cancel_requisition_before_approval.py` | TC-8 Cancel Requisition Before Approval | Requester | Passing (~2 min) |
| `test_tc9_cancel_sourcing_negotiation.py` | TC-9 Cancel Sourcing Negotiation | Category Manager | Passing (3-7 min; waits for approval) |
| `test_tc10_create_ad_hoc_payment.py` | TC-10 Create Ad Hoc Payment | Cash Manager | Passing (~1.5 min) |
| `test_tc11_create_blanket_purchase_agreement.py` | TC-11 Create Blanket Purchase Agreement | Buyer | Passing (~1.5 min) |
| `test_tc12_create_contract_purchase_agreement.py` | TC-12 Create Contract Purchase Agreement | Buyer | Passing (~1.5 min) |
| `test_tc13_create_procurement_contract.py` | TC-13 Create Procurement Contract | Contract Manager | Passing (~3 min) |
| `test_tc14_create_payment_for_supplier_invoice.py` | TC-14 Create Payment For Supplier Invoice | AP Specialist | Passing (~4 min) |
| `test_tc15_create_requisition_from_catalog_item.py` | TC-15 Create Requisition From Catalog Item | Requester | Passing (~2.5 min) |
| `test_tc16_create_standard_supplier_invoice.py` | TC-16 Create Standard Supplier Invoice | AP Specialist | Passing (~2 min) |
| `test_tc17_create_noncatalog_requisition.py` | TC-17 Create Noncatalog Requisition | Requester | Passing (~1.5 min) |
| `test_tc18_create_sourcing_negotiation.py` | TC-18 Create Sourcing Negotiation | Category Manager | Passing (~3 min) |
| (none) | TC-19 Create Purchase Order Report From Data Model | BI Author | Blocked: the BI Publisher report wizard's drag-and-drop does not register in this headless Linux runner (see below) |
| `test_tc20_create_purchase_order_manually.py` | TC-20 Create Purchase Order Manually | Buyer | Passing (~2.5 min) |
| `test_tc21_match_invoice_to_po_2way.py` | TC-21 Match Supplier Invoice To Purchase Order (2-Way) | Buyer, AP Specialist | Passing (~4.5 min) |
| `test_tc22_match_invoice_to_po_receipt_3way.py` | TC-22 Match Supplier Invoice To Purchase Order And Receipt (3-Way) | Buyer, Receiver, AP Specialist | Passing (~6 min) |
| `test_tc23_receive_partial_quantity.py` | TC-23 Receive Partial Quantity Against Purchase Order | Buyer, Receiver | Passing (~5.5 min) |
| `test_tc24_receive_purchase_order_items.py` | TC-24 Receive Purchase Order Items (Standard Receipt) | Buyer, Receiver | Passing (~6 min) |
| `test_tc25_process_requisition_document_builder.py` | TC-25 Process Requisition To Purchase Order Using Document Builder | Requester, Buyer | Passing (~5.5 min) |
| `test_tc26_reject_purchase_requisition.py` | TC-26 Reject Purchase Requisition | Requester, Requisition Approver | Passing (~4 min) |
| `test_tc27_return_received_goods.py` | TC-27 Return Received Goods To Supplier | Buyer, Receiver | Passing (~7 min) |
| `test_tc28_submit_requisition_for_approval.py` | TC-28 Submit Requisition For Approval | Requester | Passing (~2.5 min) |
| (none) | TC-29 Enrich Supplier Profile After Registration | Supplier Administrator | Blocked: the address field needs api.addressy.com, which this environment's network does not allow |
| (none) | TC-30 Submit Supplier Registration Request | Supplier Administrator | Blocked: same as TC-29 |
| `test_tc31_requisition_to_payment.py` | TC-31 Requisition to Payment | Requester, Requisition Approver, Buyer, Receiver, AP Specialist | Passing (~11 min) |
| `test_tc32_supplier_invoice_to_payment.py` | TC-32 Supplier Invoice to Payment | AP Specialist | Passing (~5 min) |

All times are standalone runs on the demo pod.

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
- Invoices: the header Amount is set to line + tax after Calculate Tax
  (ABC Bank invoices get tax). Invoice approval is Not required for ABC Bank
  and Midtown, so TC-32's approval steps do not apply. This release calls
  "Account in Final" Post to Ledger.
- A new purchase order shows up in Create Invoice's Identifying PO search a
  few minutes after it is Open; TC-21 repeats that search.
- Receiving and returns use the Redwood Inventory Management page
  (Expected Shipment Lines; View all actions > Returns). Its default Due
  Date filter is cleared so new lines show; the receipt number is read from
  the short-lived "Receipt N created" message.
- PO schedules match by Order, so the Match Invoice Lines dialog shows no
  receipt number for a 3-way match; TC-22 checks the schedule's received
  quantity and that the invoice validates with no holds.
- TC-25: Acknowledge Within Days is enabled only after Required
  Acknowledgment = Yes is saved; there is no Note to Receiver field on this
  pod, so that input is skipped. The PDF check reads the downloaded file's
  content streams for the order number.
- TC-19: CASEY.BROWN can open Reports and Analytics and the BI Publisher
  Create Report wizard (data model and layout steps work), but dragging the
  Documentstyle field onto the table does nothing here: tx reports that
  WebDriverXScanUi is missing, so pointer actions fall back to an OS mouse
  this headless runner does not have. Try it on a Windows runner.
- TC-29/TC-30: supplier registration (a Redwood guided process opened in a
  new tab) looks up addresses through api.addressy.com; with that host
  blocked the required Enter Address field cannot be filled.
- TC-31: the catalog netbook (Midtown, 349 USD) is approved by Tiffany
  Irving and becomes an order by itself within a minute. Its invoice amount
  repeats between runs, so Oracle's duplicate invoice warning is answered
  Continue. Manage Orders leaves closed orders out unless Include Closed
  Documents = Yes.
- TC-17's qTest steps use More Actions > Enter Requisition Line; this pod's
  Redwood page has Create Noncatalog Request with the same fields. Its
  category list shows a code before the name ("204.54 Laptops").
- On a headless 1024 or 1280 px wide browser the PO Lines cells all stay
  editable; a NotSteerable on the Description cell seen on a narrower
  headed Windows browser could not be reproduced here.
- A requisition cancelled within seconds of Submit (before Fusion starts the
  approval) silently stays Pending approval; TC-8 retries the cancel.
- Orders and change orders for the Buyer approve automatically within about
  a minute; Status stays Open while a change order is pending.
