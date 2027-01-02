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
| `test_tc5_auto_create_po_from_requisition.py` | TC-5 Auto-Create Purchase Order From Approved Requisition | Requester, Requisition Approver, Buyer | Passing (~5 min) |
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
| `test_tc26_reject_purchase_requisition.py` | TC-26 Reject Purchase Requisition | Requester, Requisition Approver | Passing (~4 min; netbook item) |
| `test_tc27_return_received_goods.py` | TC-27 Return Received Goods To Supplier | Buyer, Receiver | Passing (~7 min) |
| `test_tc28_submit_requisition_for_approval.py` | TC-28 Submit Requisition For Approval | Requester | Passing (~2.5 min) |
| `test_tc29_enrich_supplier_profile.py` | TC-29 Enrich Supplier Profile After Registration | Supplier Administrator | Passing (~4.5 min) |
| `test_tc30_submit_supplier_registration.py` | TC-30 Submit Supplier Registration Request | Supplier Administrator | Passing (~2 min) |
| `test_tc31_requisition_to_payment.py` | TC-31 Requisition to Payment | Requester, Requisition Approver, Buyer, Receiver, AP Specialist | Passing (~11 min) |
| `test_tc32_supplier_invoice_to_payment.py` | TC-32 Supplier Invoice to Payment | AP Specialist | Passing (~5 min) |
| `test_tc33_approve_expense.py` | TC-33 Approve expense | Employee, Expense Approver | Passing (~4 min) |
| `test_tc34_convert_lead_into_opportunity.py` | TC-34 Convert Lead into Opportunity | Sales Representative | Passing (~2 min) |
| (none) | TC-35 Approve timesheet | Project Manager, Line Manager | Blocked: submitted time cards get no approval task on this pod (see below) |
| `test_tc36_convert_partner.py` | TC-36 Convert Partner | Channel Operations Manager | Passing (~2 min) |
| `test_tc37_create_interorganization_transfer.py` | TC-37 Create Interorganization Transfer | Inventory Manager | Passing (~2 min) |
| `test_tc38_cash_advances.py` | TC-38 Cash Advances | Employee, Expense Approver | Passing (~4 min) |
| `test_tc39_reject_expense.py` | TC-39 Reject expense | Employee, Expense Approver | Passing (~4.5 min) |
| `test_tc41_create_change_request.py` | TC-41 Create Change Request | Project Manager | Passing (~2 min) |
| `test_tc40_assign_resources_to_project_tasks.py` | TC-40 Assign resources to project tasks | Project Manager | Passing (~6 min) |
| `test_tc42_create_verify_delete_task_from_lead.py` | TC-42 Create , Verify and Delete Task from Lead | Sales Representative | Passing (~2.5 min) |
| `test_tc43_create_subinventory_transfer.py` | TC-43 Create Subinventory Transfer | Inventory Manager | Passing (~4 min) |
| `test_tc44_create_account.py` | TC-44 Create Account | Sales Representative | Passing (~1 min) |
| `test_tc45_add_to_change_order.py` | TC-45 Add To Change Order | Product Manager | Passing (~2 min) |
| (none) | TC-46 Create Deliverables | Project Manager | Blocked: no Manage Deliverables for the available project managers (see below) |
| `test_tc47_create_issue.py` | TC-47 Create Issue | Project Manager | Passing (~4 min) |
| `test_tc48_create_business_plan_with_objective.py` | TC-48 Create Business Plan with objective | Sales Representative | Passing (~1 min) |
| `test_tc49_assign_item_to_new_organization.py` | TC-49 Assign Item to New Organization | Product Manager | Passing (~4 min) |
| `test_tc50_create_project_us_billable_no_burden_capital.py` | TC-50 Create new project with 'US Billable no burden - Capital' template. | Project Manager | Passing (~2 min) |
| `test_tc51_create_project_us_billable_with_burden.py` | TC-51 Create new project with 'US Billable with Burden' template. | Project Manager | Passing (~2 min) |
| `test_tc52_expense_air.py` | TC-52 Submit expense report against project for Air expense | Project Manager | Passing (~2.5 min) |
| `test_tc53_expense_breakfast.py` | TC-53 Submit expense report against project for Breakfast expense | Project Manager | Passing (~2.5 min) |
| `test_tc54_expense_car_rent_fuel.py` | TC-54 Submit expense report against project for Car Rent Fuel expense | Project Manager | Passing (~2.5 min) |
| `test_tc55_expense_car_rent.py` | TC-55 Submit expense report against project for Car Rent expense | Project Manager | Passing (~2.5 min) |
| `test_tc56_create_item_structure.py` | TC-56 Create Item Structure | Product Manager | Passing (~2.5 min) |
| `test_tc57_create_business_plan_without_objective.py` | TC-57 Create Business Plan without objective | Sales Representative | Passing (~1 min) |
| `test_tc58_create_project_us_billable_multilevel_prbs_pem.py` | TC-58 Create new project with 'US Billable with Multilevel PRBS for PEM Integration' template. | Project Manager | Passing (~1.5 min) |
| `test_tc59_create_project_us_east_billable_no_burden.py` | TC-59 Create new project with 'US East Billable no burden' template. | Project Manager | Passing (~1.5 min) |
| `test_tc60_create_call_report.py` | TC-60 Create Call Report | Sales Representative | Passing (~1 min) |
| (none) | TC-61 Attempt to open an already open period | General Accountant | Blocked: no ledger's current period is Open (see below) |
| `test_tc62_assign_employee_to_department_and_location.py` | TC-62 Assign Employee To Department and Location | HR Specialist | Passing (~5 min) |
| `test_tc63_create_pack.py` | TC-63 Create Pack | Product Manager | Passing (~2 min) |
| `test_tc64_create_contact.py` | TC-64 Create Contact | Sales Representative | Passing (~1 min) |
| (none) | TC-65 Create Accounting | Cash Manager | Blocked: Create Accounting ends in Error, Subledger Accounting Options not defined (see below) |
| `test_tc66_create_project_change_order.py` | TC-66 Create Project Change Order | Project Manager | Passing (~2 min) |
| `test_tc67_create_absence.py` | TC-67 Create Absence | Employee | Passing (~1.5 min) |
| `test_tc68_create_project_us_north_billable_no_burden.py` | TC-68 Create new project with 'US North Billable no Burden' template. | Project Manager | Passing (~1.5 min) |
| `test_tc69_create_project_us_south_billable_no_burden_document_space.py` | TC-69 Create new project with 'US South Billable no Burden - Document Space' template. | Project Manager | Passing (~1.5 min) |
| `test_tc70_create_deal_registration.py` | TC-70 Create Deal Registration | Channel Operations Manager | Passing (~1.5 min) |
| `test_tc71_expense_conference.py` | TC-71 Submit expense report against project for Conference expense | Project Manager | Passing (~2.5 min) |
| `test_tc72_expense_dinner.py` | TC-72 Submit expense report against project for Dinner expense | Project Manager | Passing (~3 min) |
| `test_tc73_expense_entertainment_non_employee.py` | TC-73 Submit expense report against project for Entertainment Non Employee Required expense | Project Manager | Passing (~2.5 min) |
| `test_tc74_expense_entertainment.py` | TC-74 Submit expense report against project for Entertainment expense | Project Manager | Passing (~2.5 min) |
| `test_tc75_create_bank_account_statement.py` | TC-75 Create Bank Account Statement | Cash Manager | Passing (~1.5 min) |
| `test_tc76_delete_item.py` | TC-76 Delete Item | Product Manager | Passing (~2.5 min); step 11 Submit Delete left out (see below) |
| `test_tc77_create_lead.py` | TC-77 Create Lead | Sales Representative | Passing (~1.5 min) |
| `test_tc78_create_project_us_south_billable_no_burden.py` | TC-78 Create new project with 'US South Billable no burden' template. | Project Manager | Passing (~1.5 min) |
| `test_tc79_create_project_us_west_billable_no_burden.py` | TC-79 Create new project with 'US West Billable no Burden' template. | Project Manager | Passing (~1.5 min) |
| `test_tc80_create_bank_account_transfer.py` | TC-80 Create Bank Account Transfer | Cash Manager | Passing (~1 min) |
| `test_tc81_update_item_attributes.py` | TC-81 Update item attributes | Product Manager | Passing (~2 min) |
| (none) | TC-82 Create Job Requisition With Job | Recruiter | Blocked: no recruiter user can sign in (see below) |
| `test_tc83_create_partner.py` | TC-83 Create Partner | Channel Operations Manager | Passing (~1.5 min) |
| `test_tc84_create_project_us1_billable_no_burden.py` | TC-84 Create new project with 'US1 Billable no Burden' template | Project Manager | Passing (~1.5 min) |
| `test_tc85_create_project_us1_billable_with_burden.py` | TC-85 Create new project with 'US1 Billable with Burden' template. | Project Manager | Passing (~1.5 min) |
| `test_tc86_validate_item_master_creation_in_wms.py` | TC-86 Validate item master creation in WMS | Product Manager | Passing (~1.5 min) |
| `test_tc87_create_bank_statement_report.py` | TC-87 Create Bank Statement Report | Cash Manager | Passing (~1 min); step 6 output not available on the pod (see below) |
| `test_tc88_create_product.py` | TC-88 Create Product | Sales Administrator | Passing (~1 min) |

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
are `KYLE.HUTCHINS` (contracts), `TIFFANY.IRVING` (requisitions over the
limit) and `ANITA.KENNEDY` (Casey's expenses and cash advances). TC-34 signs in as the
Sales Representative `CINDY.COCHRAN`, TC-36 as the Channel Operations Manager
`BILL.CROSS`, TC-40 as the Project Manager `AMY.MARLIN`. TC-45 signs in as the
Product Manager `KEVIN.SCHOTT`. TC-61 uses the GL Accountant `ART.RATCLIFFE` and
TC-62 the HR Specialist `LINDA.CAIRNS`. TC-88 signs in as the Sales
Administrator `BURT.LEE` (`AMY.FENG` is inactive). Override one with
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
- TC-5: only some requisitions become orders by themselves. The catalog
  Dell laptops are sourced from inventory (Source Type Inventory, Seattle),
  and noncatalog lines on agreement 52291 stop in Process Requisitions with
  "price isn't negotiated". The catalog netbook (Midtown Computer Supplies,
  349 USD) is approved by Tiffany Irving and is Ordered about a minute later,
  so TC-5 (and TC-26, TC-31) use it.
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
- TC-29/TC-30: supplier registration is a Redwood guided process in a new
  tab (final button Submit). Addresses are looked up through
  api.addressy.com, which the environment's network must allow. The
  questionnaire's compliance answer needs an attachment (a URL is attached);
  contacts use @example.com emails. The approval task reaches the worklist
  a few minutes after Submit.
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
- **Interorganization transfers (TC-37).** In Seattle the item CM28287 has a
  negative balance in Completed (the qTest subinventory), so the test ships
  from Stores. CASEY.BROWN's Redwood Inventory Management only lists Seattle,
  so the test checks Seattle's available quantity, not Atlanta's expected
  shipments. The line drawer's Submit posts the line; Transfer All stays
  disabled.
- **Expenses (TC-33, TC-38, TC-39).** CASEY.BROWN's expense items have no
  Project Number or Task Number fields, so the reports are submitted without
  the qTest project CD2001 / task 1.0. Casey's expense reports and cash
  advances go to Anita Kennedy (`ANITA.KENNEDY`, Expense Approver). Reports
  with the same type, date and amount as an earlier run raise a Duplicate
  Expenses dialog; the tests answer Keep these expenses. TC-39 leaves out the
  qTest clean-up step (delete the report and item): the tests never delete
  data. Each TC-39 run leaves one rejected report and its item. The Expenses work area reopens the panel used last, so the helpers
  open the Expenses panel first.
- **Leads (TC-34).** The qTest test data attachment is not on the case, so the
  test uses pod data: account Apex Graphics, product group Business Laptops,
  San Francisco (State and County fill in from the city). The Sales home page
  has no navigator; Leads and Opportunities open from their app cards.
- **Partners (TC-36).** Partners opens from its card on the home page's
  Partner Management tab. Assign Territories shows a Processing dialog that
  closes by itself; there is nothing to confirm. The street address is made
  up per run (no test data attachment on the case).
- **Project plans (TC-40).** Project Management has no Create Project on this
  pod, and projects created in Project Financial Management do not appear in
  Project Management's list (it seems to rely on an index the pod no longer
  refreshes), so the test builds the plan in Manage Financial Project Plan:
  Create Task > Subtask / Peer Task / Milestone as Peer, and each task's
  Manage Resources dialog for the labor resource. The project comes from the
  "US East Billable no burden" template, whose own tasks stay in the plan.
- **Time cards (TC-35, blocked).** AMY.MARLIN can fill and submit a time card
  in the Redwood time card grid (`timecard_enter`, `add_time_card`,
  `submit_time_card` in `fusion_common.py`). Dixon BI Implementation (the
  qTest project) ended 1/31/26, so the current period is refused for it;
  Business World FAW Implementation (task Project Management) is accepted
  for the current period. But no approval is ever generated: the cards stay
  Submitted, View Approval History says the approval history isn't
  available, and Amy's line manager Donald Gray (`DONALD.GRAY`) has no time
  task in the Worklist or in Tools > Approvals (only expense, cash advance
  and authorization approvals). Amy's last approved time cards are from
  May 2025. Exploring left two submitted time cards for Amy (1/5/26 and
  12/28/26, 8 h each).
- **Subinventory transfers (TC-43).** Item CM2151001 has a negative balance in
  Completed (the qTest source) in Seattle, so the test moves it from Stores
  to Staging. As in TC-37, the line drawer's Submit posts the transfer
  without a message; the test checks both subinventories' available
  quantities.
- **Accounts (TC-44).** The test signs in as the Sales Representative
  (qTest names the Channel Operations Manager). The pack's LOV search puts the
  contact's name in the search dialog's Account field and finds nothing, so
  the test types Darvin Morton into Primary Contact, which autocompletes.
- **Lead tasks (TC-42).** The qTest delete steps (Delete Task, check it is
  gone) are left out: no deletes for now. Each run leaves its lead and task on
  the pod. "Today" is the pod's date, read from the new lead's
  Creation Date, because the pod runs on US Pacific time. The task opens in
  an Edit Task dialog whose Actions menu (Delete Task) is separate from the
  lead page's.
- **Closed accounting period (TC-32).** Since the pod's date rolled over to
  1/1/27, Post to Ledger fails with "The accounting date 01-JAN-27 isn't in an
  open or a future enterable period": the January 2027 period is not open.
  Until it is opened (pod setup, not done by the tests), set
  `AP_ACCOUNTING_DATE=12/31/26` so `create_invoice` puts the invoice in the
  last open period (header Show More > Accounting tab > Accounting Date).
  The same will happen at each month end while periods are not opened ahead.
- **Business plans (TC-48).** CINDY.COCHRAN can create business plans. The
  app opens from the home page's Business Plans link; the plan and its
  objective open as dialogs on the Business Plans page.
- **Project Management Tasks panel (TC-41).** The right-hand Tasks icon on
  Project Management lists the tasks (Create Project, Manage Change Requests,
  Manage Issues...). Each opens a Redwood page in a new tab for the project
  selected in My Projects; the test closes the old tab. The qTest delete
  steps are left out (no deletes for now); each TC-41 run leaves its change
  request on the pod.
- **Project issues (TC-47).** Manage Issues (ADF, same tab) has no Create
  Issue task; the test uses its Create button. The default "Open action
  items" filter hides a new issue, so the test removes it before searching,
  and the search can take a minute or two to find it. The qTest delete steps
  are left out (no deletes for now); each TC-47 run leaves its issue.
- **Items and change orders (TC-45).** CASEY.BROWN opens Product Information
  Management but sees no item classes; LINDA.WILLIAMS and KAREN.CURTIS are
  inactive ("inactive for an extended period"), so the test uses
  KEVIN.SCHOTT. Create Item needs an Item Class (Root Item Class by default)
  and asks to confirm that item classes are redeployed. Each run adds a line
  for its new item to change order HCPROD100002.
- **Deliverables (TC-46, blocked).** AMY.MARLIN has no Manage Deliverables:
  not in Project Management's Tasks panel, not in My Work, and no navigator
  item. Manage Work Items can only link existing items. The other project
  managers offered, ALAN.JAMES and MARY.WHITAKER, are inactive ("inactive
  for an extended period").
- **Projects from templates (TC-50, TC-51, TC-58, TC-59, TC-68, TC-69, TC-78, TC-79, TC-84, TC-85).** Manage Projects > Create only
  offers Save and Continue, which opens the new project's financial plan; the
  tests close it with Save and Close. New projects start as Approved; the
  tests change them to Active from the Project Status link. TC-58's template
  (Multilevel PRBS for PEM Integration) starts projects as Active already.
- **Project expenses (TC-52 to TC-55, TC-71 to TC-74).** The tests sign in as AMY.MARLIN, whose
  expense items have Project Number and Task Number (CD2001 / 1.0 by
  default); CASEY.BROWN's have none. Her project expense reports are routed
  to Karim Williams. The Dinner report (TC-72, itemized as a Dinner Employee
  Attendee line) goes to her line manager Donald Gray instead. The Entertainment
  Non Employee Required type (TC-73) has no project fields, so that report is
  not charged to CD2001 and also goes to Donald Gray; each TC-73 run creates
  one nonemployee attendee record (TBoxGuest Attendee<digits>). The date is set to today (UTC). The qTest clean-up
  steps (withdraw and delete the report, delete the item) are left out: no
  deletes for now, so each run leaves one submitted report.
- **Bank statements and transfers (TC-75, TC-80).** The qTest test data
  attachments are missing, so the tests pick their own values. TC-75 creates
  a manual statement TBXSTMT-<stamp> on BofA-2869 for today, with one line
  (transaction code 195 Incoming Money Transfer, Credit, 10 USD) and a
  closing booked (CLBD) balance of 10. Nothing is reconciled. TC-80 submits a
  1 USD transfer from BofA-2869 to Bofa-2870 (US1 Business Unit, payment
  method Electronic, payment profile BOFA ISO20022 CGI). It stops where qTest
  stops: the transfer shows Pending Approval, then moves by itself to
  Settlement in Process with "Pending action to address payment validation
  errors". The test takes no action on it, so no payment file is made. No
  deletes, so each run leaves one statement or one transfer.
- **Delete Item (TC-76).** The qTest delete group REGRESSION does not exist
  on the pod. Each run creates a new item and a new delete group "TBox Delete
  <stamp>" holding only that item (its description names the item). qTest
  step 11 (Actions > Submit Delete) is left out on purpose: no group is ever
  submitted, so nothing is deleted, and each run leaves one new item and one
  unsubmitted delete group. KEVIN.SCHOTT has no Manage Delete Groups task, so
  step 10 is checked through Actions > Delete > Add to existing delete group >
  Search..., which finds the group by name; both dialogs are then cancelled.
  That search does not list the group's items. Exploration left item
  WMS_ITEM46633 in group "TBox Delete PROBE" (also unsubmitted).
- **New items (TC-81, TC-86).** Both sign in as KEVIN.SCHOTT (see TC-45)
  and create their own item in organization 000 (unit Ea, Finished Good,
  stocked and transactable). TC-81 then changes only that new item's
  description to "Mango Juice 1L – Premium."; no existing item is edited.
  The item numbers (INV-100 plus 3 digits, WMS_ITEM plus 4 digits) follow
  qTest, so a clash with an earlier run's item is possible. No deletes, so
  each run leaves its item.
- **Partner with mobile phone (TC-83).** Like TC-36, but without Assign
  Territories. The contact gets Job Title Sales Manager and a Mobile Phone
  with country code 1, area code 555 and a random number; the address,
  contact name and @example.com email are made up (no test data
  attachment). Each run leaves its partner and contact.
- **Bank Statement Report (TC-87).** No test data attachment; the test uses
  BofA-2869 and a From Statement End Date 7 days back. The report is a BI
  Publisher job that ESS runs asynchronously: the process reaches Succeeded
  with a log (ESS_L_<id>), but its Output section stays empty (External Job
  Status NA), so qTest step 6 "view its output" cannot be checked. The test
  checks the process details and the log attachment and prints the Output
  section. The report only reads data.
- **Sales product (TC-88).** AMY.FENG is inactive, so the test uses
  BURT.LEE. Create Product defaults the Product Number from a sequence; the
  Products page's Find and Advanced Search search by Product Number only, so
  the test notes the number at create time, searches it and checks the name.
  Only a new product is created (no catalog or price book change). Each run
  leaves its product; exploration left product 9005 "TBox Product PROBE".
- **Job requisition (TC-82, blocked).** None of the recruiter users
  offered can sign in: CONRAD.HAGAN is refused with "Invalid username or
  password"; HELEN.MATTHEWS, JAMES.MILLER, MARK.WINTERLING, SHERIDAN.ROWE and
  JACK.FISHER (Director of Recruitment) are inactive ("inactive for an
  extended period"). Each was tried once; nothing else was done. The test
  needs a working Recruiter user (set ORACLE_FUSION_RECRUITER_USER).
- **Item organization assignment (TC-49).** Signs in as KEVIN.SCHOTT (see
  TC-45). The Assign to Organizations mass change runs as a process; the test
  searches Manage Items until the item shows in organization 001. The search
  region collapses after each search, so the test expands it again.
- **Quick Actions (TC-60, TC-64).** Create Call Report and Create Contact are
  links on the Sales home page. TC-64's contact email uses @example.com
  rather than qTest's @test.com.
- **Accounting periods (TC-61, blocked).** KERRY.LANE is inactive;
  ART.RATCLIFFE (GL Accountant) sees one ledger in Period Close > Manage
  Accounting Periods: University US Primary Ledger, current period JAN-27
  Future Enterable (prior period Open, next Never Opened). The qTest case
  needs a ledger whose current period is already Open; here Open Current
  Period would really open JAN-27, a pod setup change, so the test is not
  written. It can be once a current period is Open.
- **Hire and assignment change (TC-62).** The test hires its own employee
  (US1 Legal Entity, New York address, work phone and @example.com email,
  US1 Annual Salary) on every run, so no existing person is changed and there
  is no original department or location to restore. The optional National
  Identifier (SSN) row is left out. The department is "HCM US" on the pod;
  the department list only offers Search..., so the test uses its search
  dialog. New hires and assignment changes show in Person Management after a
  minute or so; the test searches until they do. Each run leaves one hired
  employee (Tbox<timestamp>, TBoxHire).
- **Absences (TC-67).** CASEY.BROWN adds a Sick absence for today (Add
  Absence > Continue Without Journey, reason COVID-19). The qTest delete step
  is left out (no deletes for now); each run leaves one saved absence
  (runs on the same day add absences on the same date).
- **Project change orders (TC-66).** This is a Projects change order (Manage
  Change Orders from Project Management's Tasks panel), run as AMY.MARLIN:
  create, submit for approval, approve, close the change document. After the
  close the order is listed under Show = Completed; the first change of Show
  away from the default does not refresh the list, so the helper changes it
  twice. Each run leaves one closed change order on Dixon BI Implementation.
- **Create Accounting (TC-65, blocked).** The qTest parameter attachment is
  missing. As PHILIP.CAWLEY, Bank Statements and Reconciliation > Tasks >
  Create Accounting was run in Accounting Mode = Draft (Draft hides Transfer
  to GL, Post in GL and Journal Batch, so nothing is transferred or posted)
  with Ledger = US Primary Ledger, End Date = today, Process Events = All,
  Report Style = Summary, first for Subledger Application = Cash Management
  (process 10371799), then Payables (10371802). Both ended in Error:
  "Subledger Accounting Options are not defined for this ledger and
  application. Please run Update Subledger Accounting Options". Running that
  program is pod setup, so the test is not written. Once the options exist,
  the agreed design is Draft by default and Final + Post only with
  CREATE_ACCOUNTING_MODE=final (which accounts and posts every unaccounted
  transaction of the subledger and ledger, not only test data).
