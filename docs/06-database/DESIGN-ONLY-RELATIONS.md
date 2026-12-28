# Rancangan relasional DESIGN_ONLY

Dokumen ini melengkapi semua baris berstatus `DESIGN_ONLY` dalam [registri tabel](../registry/database-tables.json). Rancangan ini bukan tabel aktif. Nama dan kolom baru masuk ke metadata serta Alembic hanya setelah spesifikasi fitur menetapkan aturan, akses, retensi dan kebutuhan query.

## Konvensi rancangan

Setiap entitas tenant memakai `id UUID PK`, `tenant_id UUID NOT NULL FK tenants.id`, `created_at TIMESTAMPTZ NOT NULL`, dan `updated_at TIMESTAMPTZ NOT NULL` kecuali disebut sebagai catatan immutable. Semua relasi ke entitas tenant menggunakan FK gabungan `(tenant_id, id)`; semua kode unik menjadi `UNIQUE (tenant_id, code)`. Indeks mulai dengan `tenant_id`, lalu kolom filter/join dan waktu. Semua uang IDR memakai `NUMERIC(20,0)` dalam Rupiah utuh; kuantitas memakai `NUMERIC(18,3)`. Status adalah `TEXT` dengan CHECK daftar transisi yang disetujui. JSONB dibatasi pada snapshot, payload eksternal, atau metadata tervalidasi.

Singkatan: `T` = tenant scope, `U` = unique tenant-scoped, `FK` = foreign key tenant gabungan, `C` = check constraint, `IDX` = indeks akses yang diharapkan. Kolom umum konvensi di atas tidak diulang pada tiap baris.

## Identitas dan ruang kerja

| Tabel | Kolom domain dan hubungan | Batasan / indeks |
|---|---|---|
| memberships | `user_id UUID`, `role_id UUID`, `status TEXT`, `joined_at TIMESTAMPTZ`, `revoked_at TIMESTAMPTZ`; FK ke users dan roles | U(user_id); IDX(role_id,status) |
| roles | `code TEXT`, `name TEXT`, `scope TEXT`, `is_system BOOLEAN` | U(code); C(scope in tenant/platform) |
| permissions | `code TEXT`, `resource TEXT`, `action TEXT`, `description TEXT` | U(code); U(resource,action) |
| role_permissions | `role_id UUID`, `permission_id UUID`, `granted_at TIMESTAMPTZ`; FK roles, permissions | U(role_id,permission_id) |
| invitations | `email CITEXT`, `role_id UUID`, `token_hash BYTEA`, `status TEXT`, `expires_at`, `accepted_at`; FK roles | U(token_hash); IDX(email,status,expires_at); token hanya hash |
| sessions | `user_id UUID`, `token_hash BYTEA`, `expires_at`, `revoked_at`, `last_seen_at`; FK users | U(token_hash); IDX(user_id,expires_at); secret tidak disimpan |
| user_mfa_factors | `user_id UUID`, `factor_type TEXT`, `secret_ciphertext BYTEA`, `verified_at`, `revoked_at`; FK users | IDX(user_id,factor_type,status); rahasia terenkripsi |
| user_preferences | `user_id UUID`, `preference_key TEXT`, `value JSONB`, `confirmed_at`; FK users | U(user_id,preference_key) |
| workspace_settings | `setting_key TEXT`, `value JSONB`, `version INTEGER`, `updated_by UUID`; FK users | U(setting_key); C(version>0) |

`memberships` menjadi sumber keanggotaan banyak user per tenant saat multi-user diaktifkan; tabel `users.tenant_id` lama tetap kompatibel sampai semua pemanggil dimigrasikan. Role platform dan role tenant dibedakan dengan `scope`, bukan tenant null yang ambigu. Transfer owner memerlukan keputusan layanan dan audit sebelum menambah state khusus.

## Tata kelola dan onboarding

| Tabel | Kolom domain dan hubungan | Batasan / indeks |
|---|---|---|
| consent_records | `user_id UUID`, `purpose TEXT`, `policy_version TEXT`, `decision TEXT`, `decided_at`, `withdrawn_at`; FK users | IDX(user_id,purpose,decided_at); append-only decisions |
| privacy_requests | `requester_user_id UUID`, `request_type TEXT`, `status TEXT`, `requested_at`, `due_at`, `completed_at`, `evidence JSONB`; FK users | IDX(status,due_at); satu permintaan aktif per user/type |
| support_grants | `support_actor_id UUID`, `subject_user_id UUID`, `scope JSONB`, `reason TEXT`, `expires_at`, `revoked_at`; FK users | C(actor<>subject); IDX(subject_user_id,expires_at); grant selalu kedaluwarsa |
| idempotency_keys | `operation TEXT`, `key_hash BYTEA`, `request_fingerprint BYTEA`, `state TEXT`, `result_type TEXT`, `result_id UUID`, `expires_at`, `attempt_count INTEGER`; user nullable FK users | U(operation,key_hash); IDX(state,expires_at); key asli tidak disimpan |
| outbox_events | `aggregate_type TEXT`, `aggregate_id UUID`, `event_type TEXT`, `event_version INTEGER`, `payload JSONB`, `state TEXT`, `attempt_count INTEGER`, `available_at`, `published_at` | U(aggregate_type,aggregate_id,event_version); IDX(state,available_at) |
| notifications | `recipient_user_id UUID`, `event_key TEXT`, `kind TEXT`, `payload JSONB`, `read_at`, `created_at`; FK users | U(recipient_user_id,event_key); IDX(recipient_user_id,created_at DESC) |
| notification_preferences | `user_id UUID`, `kind TEXT`, `channel TEXT`, `enabled BOOLEAN`; FK users | U(user_id,kind,channel) |
| onboarding_sessions | `user_id UUID`, `state TEXT`, `current_step TEXT`, `started_at`, `completed_at`, `expires_at`; FK users | IDX(user_id,state,created_at); satu sesi aktif/user |
| onboarding_responses | `session_id UUID`, `question_code TEXT`, `answer JSONB`, `source TEXT`, `answered_at`; FK onboarding_sessions | U(session_id,question_code); jawaban tervalidasi per kontrak |
| business_goals | `code TEXT`, `target_value NUMERIC(20,3)`, `unit TEXT`, `starts_on DATE`, `ends_on DATE`, `status TEXT`; FK profile/branch opsional gabungan | IDX(status,ends_on); C(ends_on>=starts_on) |
| business_preferences | `preference_key TEXT`, `value JSONB`, `source TEXT`, `confirmed_at`, `confirmed_by UUID`; FK users opsional | U(preference_key); bukti perubahan terpisah |
| business_maturity_assessments | `assessment_version TEXT`, `level SMALLINT`, `answers JSONB`, `assessed_at`, `assessed_by UUID`; FK users | C(level between 0 and 5); IDX(assessed_at DESC) |

`privacy_requests` menjadi satu-satunya workflow permintaan privasi. `deletion_requests` ditolak sebagai duplikat. `outbox_events` berbeda dari `dispatch_outbox`: tabel yang ada khusus pengiriman job, sedangkan desain ini untuk event domain idempotent.

## Katalog dan pelanggan

| Tabel | Kolom domain dan hubungan | Batasan / indeks |
|---|---|---|
| product_categories | `parent_id UUID NULL`, `code TEXT`, `name TEXT`, `sort_order INTEGER`; FK self gabungan | U(code); IDX(parent_id,sort_order) |
| product_variants | `product_id UUID`, `sku TEXT`, `attributes JSONB`, `active BOOLEAN`; FK products | FK(product_id); U(sku); IDX(product_id,active) |
| product_units | `product_id UUID`, `unit_code TEXT`, `label TEXT`, `base_multiplier NUMERIC(18,6)`; FK products | U(product_id,unit_code); C(base_multiplier>0) |
| services | `code TEXT`, `name TEXT`, `duration_minutes INTEGER`, `price NUMERIC(20,0)`, `active BOOLEAN` | U(code); C(duration_minutes>0 AND price>=0) |
| service_bookings | `service_id UUID`, `customer_id UUID`, `starts_at`, `ends_at`, `status TEXT`; FK services/customers | IDX(service_id,starts_at); C(ends_at>starts_at) |
| customer_identities | `customer_id UUID`, `identity_type TEXT`, `normalized_value TEXT`, `verified_at`; FK customers | U(identity_type,normalized_value); simpan minimum data |
| customer_contacts | `customer_id UUID`, `contact_type TEXT`, `value TEXT`, `is_primary BOOLEAN`, `verified_at`; FK customers | IDX(customer_id,is_primary); satu kontak utama/type |
| customer_consents | `customer_id UUID`, `purpose TEXT`, `decision TEXT`, `source TEXT`, `decided_at`, `withdrawn_at`; FK customers | IDX(customer_id,purpose,decided_at); append-only |
| customer_segments | `code TEXT`, `name TEXT`, `definition JSONB`, `version INTEGER`, `active BOOLEAN` | U(code); C(version>0) |
| customer_activities | `customer_id UUID`, `activity_type TEXT`, `occurred_at`, `source_type TEXT`, `source_id UUID`, `summary TEXT`; FK customers | IDX(customer_id,occurred_at DESC); append-only |
| leads | `code TEXT`, `name TEXT`, `source TEXT`, `owner_user_id UUID`, `status TEXT`, `converted_customer_id UUID NULL`; FK users/customers | U(code); IDX(status,created_at) |
| conversations | `customer_id UUID NULL`, `channel TEXT`, `external_ref TEXT`, `status TEXT`, `assigned_user_id UUID`; FK customers/users | U(channel,external_ref); IDX(status,updated_at) |
| messages | `conversation_id UUID`, `sender_type TEXT`, `body TEXT`, `external_ref TEXT NULL`, `sent_at`, `delivery_status TEXT`; FK conversations | U(conversation_id,external_ref) when present; IDX(conversation_id,sent_at) |
| order_status_history | `order_id UUID`, `from_status TEXT NULL`, `to_status TEXT`, `actor_user_id UUID NULL`, `reason TEXT`, `occurred_at`; FK orders/users | IDX(order_id,occurred_at); immutable |
| payment_allocations | `payment_id UUID`, `order_id UUID`, `amount NUMERIC(20,0)`; FK payment/order | U(payment_id,order_id); C(amount>0) |
| fulfillments | `order_id UUID`, `reference TEXT`, `status TEXT`, `fulfilled_at`, `carrier TEXT`, `tracking_ref TEXT`; FK orders | U(reference); IDX(order_id,status) |
| fulfillment_items | `fulfillment_id UUID`, `order_item_id UUID`, `quantity NUMERIC(18,3)`; FK fulfillment/order item | U(fulfillment_id,order_item_id); C(quantity>0) |
| returns | `order_id UUID`, `reference TEXT`, `status TEXT`, `reason TEXT`, `requested_at`, `resolved_at`; FK orders | U(reference); IDX(order_id,status) |
| return_items | `return_id UUID`, `order_item_id UUID`, `quantity NUMERIC(18,3)`, `condition TEXT`; FK return/order item | U(return_id,order_item_id); C(quantity>0) |
| refunds | `return_id UUID NULL`, `payment_id UUID`, `reference TEXT`, `amount NUMERIC(20,0)`, `status TEXT`; FK returns/payments | U(reference); C(amount>0); IDX(payment_id,status) |

Pesan percakapan tidak menyimpan credential provider. Identitas dan kontak pelanggan memakai batas retensi dan akses PII yang lebih ketat daripada katalog.

## Persediaan dan procurement

| Tabel | Kolom domain dan hubungan | Batasan / indeks |
|---|---|---|
| stock_locations | `code TEXT`, `name TEXT`, `kind TEXT`, `active BOOLEAN` | U(code); IDX(active,code) |
| stock_adjustments | `reference TEXT`, `product_id UUID`, `location_id UUID`, `delta NUMERIC(18,3)`, `reason TEXT`, `actor_user_id UUID`; FK product/location/user | U(reference); C(delta<>0); IDX(product_id,created_at) |
| stock_transfers | `reference TEXT`, `source_location_id UUID`, `target_location_id UUID`, `status TEXT`, `requested_by UUID`, `completed_at`; FK locations/users | U(reference); C(source<>target); IDX(status,created_at) |
| stock_transfer_items | `transfer_id UUID`, `product_id UUID`, `quantity NUMERIC(18,3)`; FK transfer/product | U(transfer_id,product_id); C(quantity>0) |
| inventory_thresholds | `product_id UUID`, `location_id UUID NULL`, `minimum NUMERIC(18,3)`, `target NUMERIC(18,3)`, `enabled BOOLEAN`; FK product/location | U(product_id,location_id); C(target>=minimum AND minimum>=0) |
| supplier_products | `supplier_id UUID`, `product_id UUID`, `supplier_sku TEXT`, `lead_days INTEGER`, `last_cost NUMERIC(20,0)`; FK supplier/product | U(supplier_id,product_id); C(lead_days>=0 AND last_cost>=0) |
| purchase_requests | `reference TEXT`, `requested_by UUID`, `status TEXT`, `needed_by DATE`, `reason TEXT`; FK users | U(reference); IDX(status,needed_by) |
| goods_receipts | `purchase_order_id UUID`, `reference TEXT`, `received_by UUID`, `status TEXT`, `received_at`; FK purchase order/user | U(reference); IDX(purchase_order_id,received_at) |
| goods_receipt_items | `receipt_id UUID`, `purchase_order_item_id UUID`, `quantity NUMERIC(18,3)`, `unit_cost NUMERIC(20,0)`; FK receipt/PO item | U(receipt_id,purchase_order_item_id); C(quantity>0 AND unit_cost>=0) |
| supplier_obligations | `supplier_id UUID`, `purchase_order_id UUID NULL`, `reference TEXT`, `amount NUMERIC(20,0)`, `due_on DATE`, `status TEXT`; FK supplier/PO | U(reference); C(amount>=0); IDX(status,due_on) |

Saldo per lokasi memerlukan revisi bentuk `stock_balances` sebelum `stock_locations` dipakai operasional. Jangan menganggap saldo tenant-produk aktif sudah punya lokasi. Transfer menyimpan dua sisi ledger dengan referensi tunggal agar satu sisi tidak berdiri sendiri.

## Keuangan, strategi dan analitik

| Tabel | Kolom domain dan hubungan | Batasan / indeks |
|---|---|---|
| financial_categories | `parent_id UUID NULL`, `code TEXT`, `name TEXT`, `direction TEXT`; FK self | U(code); C(direction in income/expense/transfer) |
| expenses | `transaction_id UUID`, `category_id UUID`, `merchant TEXT`, `occurred_on DATE`, `receipt_document_id UUID NULL`; FK financial transaction/category/document | U(transaction_id); IDX(occurred_on) |
| receivables | `customer_id UUID`, `order_id UUID NULL`, `reference TEXT`, `amount NUMERIC(20,0)`, `due_on DATE`, `status TEXT`; FK customer/order | U(reference); C(amount>=0); IDX(status,due_on) |
| payables | `supplier_id UUID`, `purchase_order_id UUID NULL`, `reference TEXT`, `amount NUMERIC(20,0)`, `due_on DATE`, `status TEXT`; FK supplier/PO | U(reference); C(amount>=0); IDX(status,due_on) |
| cost_records | `product_id UUID`, `cost_type TEXT`, `amount NUMERIC(20,0)`, `valid_from DATE`, `valid_to DATE NULL`, `source_ref TEXT`; FK product | IDX(product_id,valid_from); C(amount>=0 AND valid_to>=valid_from) |
| pricing_rules | `product_id UUID`, `rule_type TEXT`, `parameters JSONB`, `valid_from`, `valid_to`, `version INTEGER`; FK product | U(product_id,version); C(version>0) |
| strategic_goals | `code TEXT`, `title TEXT`, `metric TEXT`, `target NUMERIC(20,3)`, `starts_on DATE`, `ends_on DATE`, `status TEXT` | U(code); C(ends_on>=starts_on) |
| strategic_plans | `goal_id UUID`, `version INTEGER`, `title TEXT`, `status TEXT`, `approved_by UUID NULL`, `approved_at`; FK goal/users | U(goal_id,version); IDX(status,updated_at) |
| strategy_milestones | `plan_id UUID`, `code TEXT`, `due_on DATE`, `status TEXT`, `completed_at`; FK plan | U(plan_id,code); IDX(plan_id,due_on) |
| campaigns | `goal_id UUID NULL`, `code TEXT`, `name TEXT`, `budget NUMERIC(20,0)`, `starts_at`, `ends_at`, `status TEXT`; FK goal | U(code); C(budget>=0 AND ends_at>starts_at) |
| campaign_contents | `campaign_id UUID`, `channel TEXT`, `content_type TEXT`, `body TEXT`, `version INTEGER`, `review_status TEXT`; FK campaign | U(campaign_id,channel,version); IDX(review_status) |
| campaign_audiences | `campaign_id UUID`, `segment_id UUID`, `criteria_snapshot JSONB`; FK campaign/segment | U(campaign_id,segment_id) |
| market_observations | `subject TEXT`, `value NUMERIC(20,3)`, `unit TEXT`, `source_url TEXT`, `observed_at`, `confidence NUMERIC(4,3)` | IDX(subject,observed_at DESC); C(confidence between 0 and 1) |
| competitor_records | `code TEXT`, `name TEXT`, `source_ref TEXT`, `observed_at`, `attributes JSONB` | U(code); IDX(observed_at DESC) |
| metric_definitions | `code TEXT`, `version INTEGER`, `formula TEXT`, `unit TEXT`, `grain TEXT`, `active BOOLEAN` | U(code,version); C(version>0) |
| metric_snapshots | `definition_id UUID`, `period_start`, `period_end`, `value NUMERIC(24,6)`, `dimensions JSONB`, `source_watermark`; FK metric definition | U(definition_id,period_start,period_end,dimensions); C(period_end>period_start) |
| business_snapshots | `snapshot_at`, `schema_version TEXT`, `source_watermark`, `facts JSONB`, `checksum BYTEA`, `created_by UUID`; FK users | U(snapshot_at,schema_version); IDX(snapshot_at DESC); immutable |
| business_signals | `signal_type TEXT`, `severity TEXT`, `detected_at`, `evidence JSONB`, `state TEXT`, `resolved_at`; FK snapshot optional | IDX(state,severity,detected_at DESC) |
| business_insights | `signal_id UUID NULL`, `title TEXT`, `explanation TEXT`, `evidence_refs JSONB`, `status TEXT`, `expires_at`; FK signal | IDX(status,created_at DESC) |
| alerts | `user_id UUID NULL`, `signal_id UUID`, `acknowledged_at`, `snoozed_until`; FK users/signals | U(user_id,signal_id); IDX(user_id,acknowledged_at) |

`financial_categories`, `expenses`, `receivables`, `payables`, dan `cost_records` menjelaskan sub-ledger atau klasifikasi yang merujuk ke transaksi otoritatif; tidak membuat saldo keuangan kedua. Snapshot dan metrik menyimpan watermark/sumber agar nilai turunan dapat direproduksi.

## Pengetahuan, agen dan evaluasi

| Tabel | Kolom domain dan hubungan | Batasan / indeks |
|---|---|---|
| knowledge_sources | `source_type TEXT`, `external_ref TEXT`, `display_name TEXT`, `trust_level TEXT`, `status TEXT`; FK creator user | U(source_type,external_ref); IDX(status,updated_at) |
| documents | `source_id UUID`, `title TEXT`, `media_type TEXT`, `storage_key TEXT`, `checksum BYTEA`, `classification TEXT`, `status TEXT`; FK source | U(checksum); IDX(status,created_at) |
| document_versions | `document_id UUID`, `version INTEGER`, `storage_key TEXT`, `checksum BYTEA`, `extracted_at`, `published_at`; FK document | U(document_id,version); C(version>0) |
| document_chunks | `version_id UUID`, `ordinal INTEGER`, `content TEXT`, `token_count INTEGER`, `embedding VECTOR NULL`; FK document version | U(version_id,ordinal); indeks vector hanya setelah query dan ekstensi ditetapkan |
| knowledge_entities | `entity_type TEXT`, `canonical_key TEXT`, `label TEXT`, `attributes JSONB`, `source_version_id UUID NULL`; FK document version | U(entity_type,canonical_key); IDX(entity_type,label) |
| knowledge_relationships | `from_entity_id UUID`, `relation_type TEXT`, `to_entity_id UUID`, `source_version_id UUID`, `confidence NUMERIC(4,3)`; FK entity/version | U(from_entity_id,relation_type,to_entity_id,source_version_id); C(confidence between 0 and 1) |
| memory_records | `subject_user_id UUID`, `memory_type TEXT`, `content JSONB`, `state TEXT`, `valid_from`, `valid_until`, `reviewed_at`; FK users | IDX(subject_user_id,state,valid_until); C(valid_until>=valid_from) |
| memory_evidence | `memory_id UUID`, `source_type TEXT`, `source_id UUID`, `evidence JSONB`, `observed_at`; FK memory | U(memory_id,source_type,source_id); immutable |
| conversation_threads | `user_id UUID`, `title TEXT`, `state TEXT`, `last_message_at`, `retention_until`; FK users | IDX(user_id,last_message_at DESC) |
| agent_steps | `agent_run_id UUID`, `sequence INTEGER`, `node TEXT`, `status TEXT`, `started_at`, `completed_at`, `input_digest BYTEA`, `output JSONB`; FK agent run | U(agent_run_id,sequence); C(sequence>=0) |
| tool_calls | `agent_run_id UUID`, `step_id UUID`, `tool_name TEXT`, `request_digest BYTEA`, `status TEXT`, `approval_id UUID NULL`, `result_ref TEXT NULL`; FK run/step | U(agent_run_id,request_digest); IDX(status,created_at) |
| action_proposals | `created_by UUID`, `action_type TEXT`, `state TEXT`, `current_version INTEGER`, `expires_at`; FK users | IDX(state,expires_at) |
| action_versions | `proposal_id UUID`, `version INTEGER`, `payload JSONB`, `evidence JSONB`, `risk TEXT`, `policy_version TEXT`; FK proposal | U(proposal_id,version); C(version>0) |
| approval_requests | `proposal_id UUID`, `proposal_version INTEGER`, `requested_by UUID`, `approver_role TEXT`, `status TEXT`, `expires_at`; FK proposal/version and user | IDX(status,expires_at); one open per proposal/version |
| approval_decisions | `request_id UUID`, `decided_by UUID`, `decision TEXT`, `reason TEXT`, `decided_at`, `policy_version TEXT`; FK request/user | U(request_id); immutable |
| automation_policies | `code TEXT`, `name TEXT`, `state TEXT`, `current_version INTEGER`, `owner_user_id UUID`; FK user | U(code); C(version>0) |
| policy_versions | `policy_id UUID`, `version INTEGER`, `rules JSONB`, `effective_at`, `created_by UUID`; FK policy/user | U(policy_id,version); immutable |
| execution_attempts | `tool_call_id UUID`, `attempt INTEGER`, `state TEXT`, `started_at`, `finished_at`, `error_code TEXT`, `external_ref TEXT`; FK tool call | U(tool_call_id,attempt); C(attempt>0) |
| execution_evidence | `attempt_id UUID`, `evidence_type TEXT`, `observed_at`, `payload JSONB`, `checksum BYTEA`; FK attempt | IDX(attempt_id,observed_at); append-only |
| expected_outcomes | `proposal_id UUID`, `metric_code TEXT`, `target NUMERIC(24,6)`, `unit TEXT`, `due_at`; FK proposal | U(proposal_id,metric_code) |
| observed_outcomes | `proposal_id UUID`, `metric_code TEXT`, `value NUMERIC(24,6)`, `observed_at`, `source_ref TEXT`; FK proposal | IDX(proposal_id,metric_code,observed_at) |
| feedback_records | `proposal_id UUID NULL`, `user_id UUID`, `feedback_type TEXT`, `rating SMALLINT NULL`, `comment TEXT`, `created_at`; FK proposal/user | C(rating between 1 and 5); IDX(user_id,created_at) |
| evaluation_runs | `subject_type TEXT`, `subject_id UUID`, `evaluator_version TEXT`, `started_at`, `completed_at`, `result JSONB`, `status TEXT` | IDX(subject_type,subject_id,created_at) |
| experience_records | `user_id UUID`, `experience_type TEXT`, `outcome_ref UUID`, `features JSONB`, `recorded_at`; FK user | IDX(user_id,recorded_at DESC); retention limited |
| improvement_hypotheses | `source_evaluation_id UUID`, `statement TEXT`, `status TEXT`, `reviewed_by UUID NULL`, `reviewed_at`; FK evaluation/user | IDX(status,created_at); review required before policy effect |

Checkpoint LangGraph tetap sumber state graph. `conversation_threads` adalah domain percakapan pengguna dan tidak mengganti `agent_runs` atau tabel checkpoint.

## Integrasi, platform dan simulasi

| Tabel | Kolom domain dan hubungan | Batasan / indeks |
|---|---|---|
| integration_connections | `provider TEXT`, `external_account_ref TEXT`, `state TEXT`, `scopes JSONB`, `secret_ref TEXT`, `connected_by UUID`, `expires_at`; FK user | U(provider,external_account_ref); rahasia hanya reference ke vault |
| integration_capabilities | `connection_id UUID`, `capability TEXT`, `enabled BOOLEAN`, `approved_at`, `approved_by UUID`; FK connection/user | U(connection_id,capability) |
| sync_cursors | `connection_id UUID`, `resource TEXT`, `cursor TEXT`, `version BIGINT`, `updated_at`; FK connection | U(connection_id,resource); C(version>=0) |
| import_jobs | `connection_id UUID NULL`, `source_name TEXT`, `file_checksum BYTEA`, `state TEXT`, `started_by UUID`, `summary JSONB`; FK connection/user | U(file_checksum); IDX(state,created_at) |
| import_rows | `job_id UUID`, `row_number INTEGER`, `source_key TEXT`, `payload JSONB`, `validation_errors JSONB`, `state TEXT`, `target_id UUID NULL`; FK job | U(job_id,row_number); IDX(job_id,state) |
| reconciliation_records | `job_id UUID`, `source_key TEXT`, `target_type TEXT`, `target_id UUID`, `decision TEXT`, `decided_by UUID`; FK job/user | U(job_id,source_key); IDX(target_type,target_id) |
| webhook_receipts | `connection_id UUID`, `provider_event_id TEXT`, `payload_digest BYTEA`, `received_at`, `processed_at`, `state TEXT`; FK connection | U(connection_id,provider_event_id); payload sensitif tidak disalin tanpa perlu |
| plans | `code TEXT`, `name TEXT`, `status TEXT`, `effective_from`, `effective_until`, `limits JSONB`; platform-owned | U(code); C(effective_until>=effective_from) |
| subscriptions | `plan_id UUID`, `state TEXT`, `starts_at`, `ends_at`, `external_billing_ref TEXT`; FK plan | U(external_billing_ref); IDX(state,ends_at) |
| entitlements | `subscription_id UUID`, `feature_code TEXT`, `limit_value BIGINT NULL`, `effective_at`, `expires_at`; FK subscription | U(subscription_id,feature_code); C(limit_value>=0) |
| usage_records | `entitlement_id UUID`, `period_start`, `period_end`, `quantity NUMERIC(20,3)`, `source_ref TEXT`; FK entitlement | U(entitlement_id,period_start,source_ref); C(quantity>=0) |
| support_requests | `requester_user_id UUID`, `category TEXT`, `status TEXT`, `incident_code TEXT`, `opened_at`, `closed_at`; FK user | U(incident_code); IDX(status,opened_at) |
| administrative_actions | `actor_user_id UUID`, `action TEXT`, `target_type TEXT`, `target_id UUID`, `reason TEXT`, `request_id UUID`, `occurred_at`; FK user | IDX(target_type,target_id,occurred_at); immutable |
| simulation_scenarios | `base_snapshot_id UUID`, `name TEXT`, `version INTEGER`, `state TEXT`, `created_by UUID`; FK snapshot/user | U(name,version); C(version>0) |
| simulation_parameters | `scenario_id UUID`, `parameter_key TEXT`, `value NUMERIC(24,6)`, `unit TEXT`; FK scenario | U(scenario_id,parameter_key) |
| simulation_results | `scenario_id UUID`, `run_key BYTEA`, `engine_version TEXT`, `result JSONB`, `completed_at`, `status TEXT`; FK scenario | U(scenario_id,run_key); IDX(status,completed_at) |
| experiment_definitions | `scenario_id UUID`, `code TEXT`, `hypothesis TEXT`, `metric_code TEXT`, `state TEXT`; FK scenario | U(code); IDX(state,created_at) |
| experiment_results | `definition_id UUID`, `variant TEXT`, `sample_ref TEXT`, `metric_value NUMERIC(24,6)`, `observed_at`; FK definition | U(definition_id,variant,sample_ref); IDX(definition_id,observed_at) |

Kredensial integrasi tidak disimpan di PostgreSQL biasa. `plans` dan tindakan platform perlu akses administratif terpisah dari RLS tenant; bentuk tenant/global final ditentukan bersama kontrak billing dan operasi platform.

## Relasi yang ditolak atau digabung

| Kandidat | Keputusan | Alasan |
|---|---|---|
| `deletion_requests` | REJECTED_DUPLICATE | Gunakan `privacy_requests` dengan request type deletion |
| `journal_entries`, `journal_lines` | REJECTED_DUPLICATE | Hindari ledger kedua; fondasi memakai `financial_transactions` |
| `workflow_runs` | REJECTED_DUPLICATE | Gunakan `jobs` untuk eksekusi yang ada; graph memakai checkpoint |
| `agent_runs` | REUSE_EXISTING | Sudah terkait tenant dan job |
| `dispatch_outbox` | REUSE_EXISTING | Outbox pengiriman job; tidak menyimpan event domain generik |

[Daftar bagian](README.md)
