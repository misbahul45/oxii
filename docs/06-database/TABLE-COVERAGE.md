# TABLE-COVERAGE

DESIGN_ONLY menunggu kontrak alur dan retensi. `financial_transactions` menjadi buku transaksi tunggal dan `jobs` menjadi sumber eksekusi yang sudah ada. `privacy_requests` adalah target desain untuk penghapusan dan belum dapat digunakan aplikasi. Status di tabel ini menggambarkan keadaan fisik; pemetaan fitur hanya menunjukkan pemilik domain yang mengusulkan entitas.

| Entitas | Domain | Fitur | Keputusan |
|---|---|---|---|
| users | IDENTITY AND WORKSPACE | FG-02 | REUSE_EXISTING |
| auth_tokens | IDENTITY AND WORKSPACE | FG-02 | CREATE_NOW |
| auth_email_deliveries | IDENTITY AND WORKSPACE | FG-02 | CREATE_NOW |
| auth_idempotency_records | IDENTITY AND WORKSPACE | FG-02 | CREATE_NOW |
| auth_sessions | IDENTITY AND WORKSPACE | FG-02 | CREATE_NOW |
| auth_rate_limit_buckets | IDENTITY AND WORKSPACE | FG-02 | CREATE_NOW |
| tenants | IDENTITY AND WORKSPACE | FG-04 | REUSE_EXISTING |
| workspace_records | IDENTITY AND WORKSPACE | FG-04 | CREATE_NOW |
| business_profiles | IDENTITY AND WORKSPACE | FG-04 | CREATE_NOW |
| branches | IDENTITY AND WORKSPACE | FG-04 | CREATE_NOW |
| memberships | TEAM | FG-33 | DESIGN_ONLY |
| roles | TEAM | FG-33 | DESIGN_ONLY |
| permissions | TEAM | FG-33 | DESIGN_ONLY |
| role_permissions | TEAM | FG-33 | DESIGN_ONLY |
| invitations | TEAM | FG-33 | DESIGN_ONLY |
| sessions | IDENTITY AND WORKSPACE | FG-02 | DESIGN_ONLY |
| user_mfa_factors | IDENTITY AND WORKSPACE | FG-02 | DESIGN_ONLY |
| user_preferences | PERSONALIZATION | FG-29 | DESIGN_ONLY |
| workspace_settings | IDENTITY AND WORKSPACE | FG-04 | DESIGN_ONLY |
| audit_logs | GOVERNANCE | FG-36 | REUSE_EXISTING |
| consent_records | GOVERNANCE | FG-36 | DESIGN_ONLY |
| privacy_requests | GOVERNANCE | FG-36 | DESIGN_ONLY |
| deletion_requests | GOVERNANCE | FG-36 | REJECTED_DUPLICATE |
| support_grants | ADMINISTRATION | FG-39 | DESIGN_ONLY |
| idempotency_keys | GOVERNANCE | FG-36 | DESIGN_ONLY |
| outbox_events | GOVERNANCE | FG-36 | DESIGN_ONLY |
| notifications | GOVERNANCE | FG-36 | DESIGN_ONLY |
| notification_preferences | GOVERNANCE | FG-36 | DESIGN_ONLY |
| onboarding_sessions | ONBOARDING | FG-03 | DESIGN_ONLY |
| onboarding_responses | ONBOARDING | FG-03 | DESIGN_ONLY |
| business_goals | ONBOARDING | FG-03 | DESIGN_ONLY |
| business_preferences | ONBOARDING | FG-03 | DESIGN_ONLY |
| business_maturity_assessments | ONBOARDING | FG-03 | DESIGN_ONLY |
| product_categories | CATALOG | FG-13 | DESIGN_ONLY |
| products | CATALOG | FG-13 | CREATE_NOW |
| product_variants | CATALOG | FG-13 | DESIGN_ONLY |
| product_units | CATALOG | FG-13 | DESIGN_ONLY |
| product_prices | CATALOG | FG-13 | CREATE_NOW |
| services | CATALOG | FG-13 | DESIGN_ONLY |
| service_bookings | CATALOG | FG-13 | DESIGN_ONLY |
| customers | CUSTOMERS AND SALES | FG-12 | CREATE_NOW |
| customer_identities | CUSTOMERS | FG-12 | DESIGN_ONLY |
| customer_contacts | CUSTOMERS | FG-12 | DESIGN_ONLY |
| customer_consents | CUSTOMERS | FG-12 | DESIGN_ONLY |
| customer_segments | CUSTOMERS | FG-12 | DESIGN_ONLY |
| customer_activities | CUSTOMERS | FG-12 | DESIGN_ONLY |
| leads | CUSTOMERS | FG-12 | DESIGN_ONLY |
| conversations | INBOX | FG-11 | DESIGN_ONLY |
| messages | INBOX | FG-11 | DESIGN_ONLY |
| orders | CUSTOMERS AND SALES | FG-10 | CREATE_NOW |
| order_items | CUSTOMERS AND SALES | FG-10 | CREATE_NOW |
| order_status_history | CUSTOMERS AND SALES | FG-10 | DESIGN_ONLY |
| payments | CUSTOMERS AND SALES | FG-10 | CREATE_NOW |
| payment_allocations | CUSTOMERS AND SALES | FG-10 | DESIGN_ONLY |
| fulfillments | CUSTOMERS AND SALES | FG-10 | DESIGN_ONLY |
| fulfillment_items | CUSTOMERS AND SALES | FG-10 | DESIGN_ONLY |
| returns | CUSTOMERS AND SALES | FG-10 | DESIGN_ONLY |
| return_items | CUSTOMERS AND SALES | FG-10 | DESIGN_ONLY |
| refunds | CUSTOMERS AND SALES | FG-10 | DESIGN_ONLY |
| stock_locations | INVENTORY | FG-14 | DESIGN_ONLY |
| stock_balances | INVENTORY | FG-14 | CREATE_NOW |
| stock_moves | INVENTORY | FG-14 | CREATE_NOW |
| stock_reservations | INVENTORY | FG-14 | CREATE_NOW |
| stock_adjustments | INVENTORY | FG-14 | DESIGN_ONLY |
| stock_transfers | INVENTORY | FG-14 | DESIGN_ONLY |
| stock_transfer_items | INVENTORY | FG-14 | DESIGN_ONLY |
| inventory_thresholds | INVENTORY | FG-14 | DESIGN_ONLY |
| suppliers | PROCUREMENT | FG-15 | CREATE_NOW |
| supplier_products | PROCUREMENT | FG-15 | DESIGN_ONLY |
| purchase_requests | PROCUREMENT | FG-15 | DESIGN_ONLY |
| purchase_orders | PROCUREMENT | FG-15 | CREATE_NOW |
| purchase_order_items | PROCUREMENT | FG-15 | CREATE_NOW |
| goods_receipts | PROCUREMENT | FG-15 | DESIGN_ONLY |
| goods_receipt_items | PROCUREMENT | FG-15 | DESIGN_ONLY |
| supplier_obligations | PROCUREMENT | FG-15 | DESIGN_ONLY |
| financial_accounts | FINANCE | FG-16 | CREATE_NOW |
| financial_categories | FINANCE | FG-16 | DESIGN_ONLY |
| financial_transactions | FINANCE | FG-16 | CREATE_NOW |
| journal_entries | FINANCE | FG-16 | REJECTED_DUPLICATE |
| journal_lines | FINANCE | FG-16 | REJECTED_DUPLICATE |
| expenses | FINANCE | FG-16 | DESIGN_ONLY |
| receivables | FINANCE | FG-16 | DESIGN_ONLY |
| payables | FINANCE | FG-16 | DESIGN_ONLY |
| cost_records | FINANCE | FG-16 | DESIGN_ONLY |
| pricing_rules | FINANCE | FG-16 | DESIGN_ONLY |
| strategic_goals | STRATEGY | FG-07 | DESIGN_ONLY |
| strategic_plans | STRATEGY | FG-07 | DESIGN_ONLY |
| strategy_milestones | STRATEGY | FG-07 | DESIGN_ONLY |
| campaigns | MARKETING | FG-09 | DESIGN_ONLY |
| campaign_contents | MARKETING | FG-09 | DESIGN_ONLY |
| campaign_audiences | MARKETING | FG-09 | DESIGN_ONLY |
| market_observations | MARKET INTELLIGENCE | FG-08 | DESIGN_ONLY |
| competitor_records | MARKET INTELLIGENCE | FG-08 | DESIGN_ONLY |
| metric_definitions | ANALYTICS | FG-17 | DESIGN_ONLY |
| metric_snapshots | ANALYTICS | FG-17 | DESIGN_ONLY |
| business_snapshots | DIGITAL TWIN | FG-18 | DESIGN_ONLY |
| business_signals | PROACTIVE INTELLIGENCE | FG-20 | DESIGN_ONLY |
| business_insights | PROACTIVE INTELLIGENCE | FG-20 | DESIGN_ONLY |
| alerts | PROACTIVE INTELLIGENCE | FG-20 | DESIGN_ONLY |
| knowledge_sources | KNOWLEDGE AND MEMORY | FG-26 | DESIGN_ONLY |
| documents | KNOWLEDGE AND MEMORY | FG-26 | DESIGN_ONLY |
| document_versions | KNOWLEDGE AND MEMORY | FG-26 | DESIGN_ONLY |
| document_chunks | KNOWLEDGE AND MEMORY | FG-26 | DESIGN_ONLY |
| knowledge_entities | KNOWLEDGE GRAPH | FG-27 | DESIGN_ONLY |
| knowledge_relationships | KNOWLEDGE GRAPH | FG-27 | DESIGN_ONLY |
| memory_records | MEMORY | FG-28 | DESIGN_ONLY |
| memory_evidence | MEMORY | FG-28 | DESIGN_ONLY |
| conversation_threads | AGENTIC EXECUTION | FG-23 | DESIGN_ONLY |
| agent_runs | AGENTIC EXECUTION | FG-23 | REUSE_EXISTING |
| agent_steps | AGENTIC EXECUTION | FG-23 | DESIGN_ONLY |
| tool_calls | AGENTIC EXECUTION | FG-23 | DESIGN_ONLY |
| action_proposals | ACTION CENTER | FG-21 | DESIGN_ONLY |
| action_versions | ACTION CENTER | FG-21 | DESIGN_ONLY |
| approval_requests | APPROVAL | FG-22 | DESIGN_ONLY |
| approval_decisions | APPROVAL | FG-22 | DESIGN_ONLY |
| automation_policies | AUTOMATION POLICY | FG-34 | DESIGN_ONLY |
| policy_versions | AUTOMATION POLICY | FG-34 | DESIGN_ONLY |
| workflow_runs | AGENTIC EXECUTION | FG-23 | REJECTED_DUPLICATE |
| execution_attempts | AGENTIC EXECUTION | FG-23 | DESIGN_ONLY |
| execution_evidence | AGENTIC EXECUTION | FG-23 | DESIGN_ONLY |
| expected_outcomes | OUTCOME EVALUATION | FG-24 | DESIGN_ONLY |
| observed_outcomes | OUTCOME EVALUATION | FG-24 | DESIGN_ONLY |
| feedback_records | OUTCOME EVALUATION | FG-24 | DESIGN_ONLY |
| evaluation_runs | OUTCOME EVALUATION | FG-24 | DESIGN_ONLY |
| experience_records | LEARNING | FG-30 | DESIGN_ONLY |
| improvement_hypotheses | LEARNING | FG-30 | DESIGN_ONLY |
| integration_connections | INTEGRATIONS | FG-31 | DESIGN_ONLY |
| integration_capabilities | INTEGRATIONS | FG-31 | DESIGN_ONLY |
| sync_cursors | INTEGRATIONS | FG-31 | DESIGN_ONLY |
| import_jobs | IMPORT AND SYNC | FG-32 | DESIGN_ONLY |
| import_rows | IMPORT AND SYNC | FG-32 | DESIGN_ONLY |
| reconciliation_records | IMPORT AND SYNC | FG-32 | DESIGN_ONLY |
| webhook_receipts | INTEGRATIONS | FG-31 | DESIGN_ONLY |
| plans | PLATFORM AND RESOURCES | FG-37 | DESIGN_ONLY |
| subscriptions | PLATFORM AND RESOURCES | FG-37 | DESIGN_ONLY |
| entitlements | PLATFORM AND RESOURCES | FG-37 | DESIGN_ONLY |
| usage_records | PLATFORM AND RESOURCES | FG-37 | DESIGN_ONLY |
| support_requests | SUPPORT | FG-38 | DESIGN_ONLY |
| administrative_actions | ADMINISTRATION | FG-39 | DESIGN_ONLY |
| simulation_scenarios | SIMULATION | FG-19 | DESIGN_ONLY |
| simulation_parameters | SIMULATION | FG-19 | DESIGN_ONLY |
| simulation_results | SIMULATION | FG-19 | DESIGN_ONLY |
| experiment_definitions | SIMULATION | FG-19 | DESIGN_ONLY |
| experiment_results | SIMULATION | FG-19 | DESIGN_ONLY |
| alembic_version | Infrastructure | FG-23 | REUSE_EXISTING |
| jobs | Infrastructure | FG-23 | REUSE_EXISTING |
| dispatch_outbox | Infrastructure | FG-23 | REUSE_EXISTING |
| job_events | Infrastructure | FG-23 | REUSE_EXISTING |
| checkpoint_migrations | LangGraph | FG-23 | REUSE_EXISTING |
| checkpoints | LangGraph | FG-23 | REUSE_EXISTING |
| checkpoint_blobs | LangGraph | FG-23 | REUSE_EXISTING |
| checkpoint_writes | LangGraph | FG-23 | REUSE_EXISTING |
| subscription_history | PLATFORM AND RESOURCES | FG-37 | DESIGN_ONLY |
| billing_invoices | PLATFORM AND RESOURCES | FG-37 | DESIGN_ONLY |
| billing_payments | PLATFORM AND RESOURCES | FG-37 | DESIGN_ONLY |
| billing_webhook_events | PLATFORM AND RESOURCES | FG-37 | DESIGN_ONLY |
| usage_counters | PLATFORM AND RESOURCES | FG-37 | DESIGN_ONLY |
| support_messages | SUPPORT | FG-38 | DESIGN_ONLY |

[Indeks](../INDEX.md)
