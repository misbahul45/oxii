# Registri halaman

Tabel di bawah adalah baseline historis untuk 87 halaman rencana. [Registry machine-readable](../registry/pages.json) tetap menjadi sumber canonical. Gunakan [navigasi dua peran](TWO-ROLE-USER-FLOWS.md) sebagai acuan target.

`PG-WSP-001`, `PG-WSP-002`, `PG-TEM-001`, `PG-TEM-002`, dan `PG-INB-002` berstatus retired pada target. Halaman bisnis lain hanya untuk `USER` pada bisnis sendiri. Halaman administrasi hanya untuk `ADMIN`. Rute dalam tabel bukan bukti bahwa halaman masih boleh dipakai.

| id | feature | route | flow |
|---|---|---|---|
| PG-PUB-001 | FG-01 | / | UF-PUB-001 |
| PG-AUT-001 | FG-02 | /authentication | UF-AUT-001 |
| PG-ONB-001 | FG-03 | /onboarding | UF-ONB-001 |
| PG-WSP-001 | FG-04 | /workspace | UF-WSP-001 |
| PG-CMD-001 | FG-05 | /command-center | UF-CMD-001 |
| PG-COP-001 | FG-06 | /copilot | UF-COP-001 |
| PG-STR-001 | FG-07 | /strategy | UF-STR-001 |
| PG-MKT-001 | FG-08 | /market-intelligence | UF-MKT-001 |
| PG-CAM-001 | FG-09 | /marketing | UF-CAM-001 |
| PG-SAL-001 | FG-10 | /sales | UF-SAL-001 |
| PG-INB-001 | FG-11 | /inbox | UF-INB-001 |
| PG-CUS-001 | FG-12 | /customers | UF-CUS-001 |
| PG-PRD-001 | FG-13 | /catalog | UF-PRD-001 |
| PG-INV-001 | FG-14 | /inventory | UF-INV-001 |
| PG-PUR-001 | FG-15 | /procurement | UF-PUR-001 |
| PG-FIN-001 | FG-16 | /finance | UF-FIN-001 |
| PG-ANA-001 | FG-17 | /analytics | UF-ANA-001 |
| PG-TWN-001 | FG-18 | /digital-twin | UF-TWN-001 |
| PG-SIM-001 | FG-19 | /sandbox | UF-SIM-001 |
| PG-SIG-001 | FG-20 | /proactive-intelligence | UF-SIG-001 |
| PG-ACT-001 | FG-21 | /action-center | UF-ACT-001 |
| PG-APR-001 | FG-22 | /approval | UF-APR-001 |
| PG-EXE-001 | FG-23 | /execution | UF-EXE-001 |
| PG-OUT-001 | FG-24 | /outcome | UF-OUT-001 |
| PG-MED-001 | FG-25 | /multimodal | UF-MED-001 |
| PG-KNO-001 | FG-26 | /knowledge | UF-KNO-001 |
| PG-KGR-001 | FG-27 | /knowledge-graph | UF-KGR-001 |
| PG-MEM-001 | FG-28 | /memory | UF-MEM-001 |
| PG-PER-001 | FG-29 | /personalization | UF-PER-001 |
| PG-LRN-001 | FG-30 | /learning | UF-LRN-001 |
| PG-INT-001 | FG-31 | /integrations | UF-INT-001 |
| PG-SYN-001 | FG-32 | /import-sync | UF-SYN-001 |
| PG-TEM-001 | FG-33 | /team | UF-TEM-001 |
| PG-POL-001 | FG-34 | /automation-policy | UF-POL-001 |
| PG-NTF-001 | FG-35 | /notifications | UF-NTF-001 |
| PG-SEC-001 | FG-36 | /settings-security | UF-SEC-001 |
| PG-BIL-001 | FG-37 | /billing | UF-BIL-001 |
| PG-SUP-001 | FG-38 | /support | UF-SUP-001 |
| PG-ADM-001 | FG-39 | /administration | UF-ADM-001 |
| PG-PUB-002 | FG-01 | /help | UF-PUB-002 |
| PG-AUT-002 | FG-02 | /auth/password/reset | UF-AUT-002 |
| PG-ONB-002 | FG-03 | /onboarding/profile | UF-ONB-002 |
| PG-WSP-002 | FG-04 | /workspaces/{workspace_id}/switch | UF-WSP-002 |
| PG-CMD-002 | FG-05 | /command-center/period | UF-CMD-002 |
| PG-COP-002 | FG-06 | /copilot/answers | UF-COP-002 |
| PG-STR-002 | FG-07 | /strategy/reviews | UF-STR-002 |
| PG-MKT-002 | FG-08 | /market/compare | UF-MKT-002 |
| PG-CAM-002 | FG-09 | /campaigns/{campaign_id}/approval | UF-CAM-002 |
| PG-SAL-002 | FG-10 | /orders/{order_id}/cancel | UF-SAL-002 |
| PG-INB-002 | FG-11 | /leads/{lead_id}/assignment | UF-INB-002 |
| PG-CUS-002 | FG-12 | /customers/{customer_id}/contact | UF-CUS-002 |
| PG-PRD-002 | FG-13 | /products/{product_id}/archive | UF-PRD-002 |
| PG-INV-002 | FG-14 | /stock-reservations/{reservation_id}/release | UF-INV-002 |
| PG-PUR-002 | FG-15 | /purchase-orders/{order_id}/receipts | UF-PUR-002 |
| PG-FIN-002 | FG-16 | /finance/income | UF-FIN-002 |
| PG-ANA-002 | FG-17 | /analytics/period-comparison | UF-ANA-002 |
| PG-TWN-002 | FG-18 | /digital-twin/snapshots/compare | UF-TWN-002 |
| PG-SIM-002 | FG-19 | /sandbox/scenarios/compare | UF-SIM-002 |
| PG-SIG-002 | FG-20 | /alerts/{alert_id}/acknowledge | UF-SIG-002 |
| PG-ACT-002 | FG-21 | /actions/{action_id}/cancel | UF-ACT-002 |
| PG-APR-002 | FG-22 | /approvals/{approval_id}/revision | UF-APR-002 |
| PG-EXE-002 | FG-23 | /executions/{execution_id}/retry | UF-EXE-002 |
| PG-OUT-002 | FG-24 | /outcomes/feedback | UF-OUT-002 |
| PG-MED-002 | FG-25 | /documents/{document_id}/corrections | UF-MED-002 |
| PG-KNO-002 | FG-26 | /knowledge/documents/{document_id}/archive | UF-KNO-002 |
| PG-KGR-002 | FG-27 | /knowledge-graph/entities/resolve | UF-KGR-002 |
| PG-MEM-002 | FG-28 | /memory/{memory_id}/revoke | UF-MEM-002 |
| PG-PER-002 | FG-29 | /personalization/reset | UF-PER-002 |
| PG-LRN-002 | FG-30 | /learning/hypotheses/{hypothesis_id}/review | UF-LRN-002 |
| PG-INT-002 | FG-31 | /integrations/{integration_id}/disconnect | UF-INT-002 |
| PG-SYN-002 | FG-32 | /imports/{import_id}/confirm | UF-SYN-002 |
| PG-TEM-002 | FG-33 | /team/members/{member_id}/remove | UF-TEM-002 |
| PG-POL-002 | FG-34 | /automation/policies/{policy_id}/activate | UF-POL-002 |
| PG-NTF-002 | FG-35 | /notifications/preferences | UF-NTF-002 |
| PG-SEC-002 | FG-36 | /settings/consent/revoke | UF-SEC-002 |
| PG-BIL-002 | FG-37 | /billing/limits | UF-BIL-002 |
| PG-SUP-002 | FG-38 | /support/tickets/{ticket_id}/redactions | UF-SUP-002 |
| PG-ADM-002 | FG-39 | /admin/support-grants/{grant_id}/revoke | UF-ADM-002 |
| PG-AUT-003 | FG-02 | /auth/email/verify | UF-AUT-003 |
| PG-AUT-004 | FG-02 | /auth/sessions/revoke | UF-AUT-004 |
| PG-AUT-005 | FG-02 | /auth/account/deactivate | UF-AUT-005 |
| PG-AUT-006 | FG-02 | /login | UF-AUT-006 |
| PG-SAL-003 | FG-10 | /orders/{order_id}/payments | UF-SAL-003 |
| PG-SAL-004 | FG-10 | /orders/{order_id}/returns | UF-SAL-004 |
| PG-SAL-005 | FG-10 | /orders/{order_id}/fulfillment | UF-SAL-005 |
| PG-INV-003 | FG-14 | /stock-transfers | UF-INV-003 |
| PG-INV-004 | FG-14 | /stock-reconciliations | UF-INV-004 |

[Daftar bagian](README.md)
