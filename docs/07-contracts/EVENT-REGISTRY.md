# Registri event

Tabel di bawah adalah baseline historis untuk 87 event berversi. [Registry machine-readable](../registry/events.json) tetap menjadi sumber canonical. Gunakan [skema event dan penyedia dua peran](TWO-ROLE-PROVIDER-SCHEMAS.md) sebagai acuan target.

`EVT-WSP-001`, `EVT-WSP-002`, `EVT-TEM-001`, `EVT-TEM-002`, dan `EVT-INB-002` berstatus retired untuk consumer baru. Riwayat event lama tetap dapat diaudit. Nama event tidak menyatakan bahwa event telah diterbitkan saat runtime.

| id | feature | event |
|---|---|---|
| EVT-PUB-001 | FG-01 | public_discovery.published.v1 |
| EVT-AUT-001 | FG-02 | authentication.pending_verification.v1 |
| EVT-ONB-001 | FG-03 | onboarding.confirmed.v1 |
| EVT-WSP-001 | FG-04 | workspace.active.v1 |
| EVT-CMD-001 | FG-05 | command_center.visible.v1 |
| EVT-COP-001 | FG-06 | copilot.answered.v1 |
| EVT-STR-001 | FG-07 | strategy.planned.v1 |
| EVT-MKT-001 | FG-08 | market_intelligence.recorded.v1 |
| EVT-CAM-001 | FG-09 | marketing.draft.v1 |
| EVT-SAL-001 | FG-10 | sales.confirmed.v1 |
| EVT-INB-001 | FG-11 | inbox.linked.v1 |
| EVT-CUS-001 | FG-12 | customers.active.v1 |
| EVT-PRD-001 | FG-13 | catalog.active.v1 |
| EVT-INV-001 | FG-14 | inventory.reserved.v1 |
| EVT-PUR-001 | FG-15 | procurement.ordered.v1 |
| EVT-FIN-001 | FG-16 | finance.posted.v1 |
| EVT-ANA-001 | FG-17 | analytics.computed.v1 |
| EVT-TWN-001 | FG-18 | digital_twin.frozen.v1 |
| EVT-SIM-001 | FG-19 | sandbox.simulated.v1 |
| EVT-SIG-001 | FG-20 | proactive_intelligence.reviewed.v1 |
| EVT-ACT-001 | FG-21 | action_center.proposed.v1 |
| EVT-APR-001 | FG-22 | approval.approved.v1 |
| EVT-EXE-001 | FG-23 | execution.completed.v1 |
| EVT-OUT-001 | FG-24 | outcome.evaluated.v1 |
| EVT-MED-001 | FG-25 | multimodal.previewed.v1 |
| EVT-KNO-001 | FG-26 | knowledge.published.v1 |
| EVT-KGR-001 | FG-27 | knowledge_graph.verified.v1 |
| EVT-MEM-001 | FG-28 | memory.confirmed.v1 |
| EVT-PER-001 | FG-29 | personalization.customized.v1 |
| EVT-LRN-001 | FG-30 | learning.proposed.v1 |
| EVT-INT-001 | FG-31 | integrations.connected.v1 |
| EVT-SYN-001 | FG-32 | import_sync.validated.v1 |
| EVT-TEM-001 | FG-33 | team.invited.v1 |
| EVT-POL-001 | FG-34 | automation_policy.active.v1 |
| EVT-NTF-001 | FG-35 | notifications.read.v1 |
| EVT-SEC-001 | FG-36 | settings_security.revoked.v1 |
| EVT-BIL-001 | FG-37 | billing.calculated.v1 |
| EVT-SUP-001 | FG-38 | support.open.v1 |
| EVT-ADM-001 | FG-39 | administration.reviewed.v1 |
| EVT-PUB-002 | FG-01 | public_help.viewed.v1 |
| EVT-AUT-002 | FG-02 | auth.password_reset.requested.v1 |
| EVT-ONB-002 | FG-03 | onboarding.profile_saved.v1 |
| EVT-WSP-002 | FG-04 | workspace.switched.v1 |
| EVT-CMD-002 | FG-05 | command_center.period_selected.v1 |
| EVT-COP-002 | FG-06 | copilot.answer_provided.v1 |
| EVT-STR-002 | FG-07 | strategy.progress_reviewed.v1 |
| EVT-MKT-002 | FG-08 | market.observations_compared.v1 |
| EVT-CAM-002 | FG-09 | campaign.approved.v1 |
| EVT-SAL-002 | FG-10 | sales.order_cancelled.v1 |
| EVT-INB-002 | FG-11 | inbox.lead_assigned.v1 |
| EVT-CUS-002 | FG-12 | customer.contact_updated.v1 |
| EVT-PRD-002 | FG-13 | catalog.product_archived.v1 |
| EVT-INV-002 | FG-14 | inventory.reservation_released.v1 |
| EVT-PUR-002 | FG-15 | procurement.goods_partially_received.v1 |
| EVT-FIN-002 | FG-16 | finance.income_recorded.v1 |
| EVT-ANA-002 | FG-17 | analytics.periods_compared.v1 |
| EVT-TWN-002 | FG-18 | digital_twin.snapshots_compared.v1 |
| EVT-SIM-002 | FG-19 | sandbox.scenarios_compared.v1 |
| EVT-SIG-002 | FG-20 | intelligence.signal_acknowledged.v1 |
| EVT-ACT-002 | FG-21 | action.proposal_cancelled.v1 |
| EVT-APR-002 | FG-22 | approval.revision_requested.v1 |
| EVT-EXE-002 | FG-23 | execution.verified.v1 |
| EVT-EXE-003 | FG-23 | execution.verification_failed.v1 |
| EVT-OUT-002 | FG-24 | outcome.feedback_recorded.v1 |
| EVT-MED-002 | FG-25 | multimodal.extraction_corrected.v1 |
| EVT-KNO-002 | FG-26 | knowledge.version_archived.v1 |
| EVT-KGR-002 | FG-27 | knowledge_graph.entity_resolved.v1 |
| EVT-MEM-002 | FG-28 | memory.preference_revoked.v1 |
| EVT-PER-002 | FG-29 | personalization.reset.v1 |
| EVT-LRN-002 | FG-30 | learning.hypothesis_reviewed.v1 |
| EVT-INT-002 | FG-31 | integration.disconnected.v1 |
| EVT-SYN-002 | FG-32 | import.partially_confirmed.v1 |
| EVT-TEM-002 | FG-33 | team.member_removed.v1 |
| EVT-POL-002 | FG-34 | automation.policy_activated.v1 |
| EVT-NTF-002 | FG-35 | notification.preferences_updated.v1 |
| EVT-SEC-002 | FG-36 | privacy.ai_consent_revoked.v1 |
| EVT-BIL-002 | FG-37 | billing.quota_limit_reached.v1 |
| EVT-SUP-002 | FG-38 | support.ticket_redacted.v1 |
| EVT-ADM-002 | FG-39 | administration.support_access_revoked.v1 |
| EVT-AUT-003 | FG-02 | auth.email_verified.v1 |
| EVT-AUT-004 | FG-02 | auth.session_revoked.v1 |
| EVT-AUT-005 | FG-02 | auth.account_deactivated.v1 |
| EVT-AUT-006 | FG-02 | auth.login_recorded.v1 |
| EVT-SAL-003 | FG-10 | sales.payment_recorded.v1 |
| EVT-SAL-004 | FG-10 | sales.return_refunded.v1 |
| EVT-SAL-005 | FG-10 | sales.order_fulfilled.v1 |
| EVT-INV-003 | FG-14 | inventory.stock_transferred.v1 |
| EVT-INV-004 | FG-14 | inventory.stock_reconciled.v1 |

[Daftar bagian](README.md)
