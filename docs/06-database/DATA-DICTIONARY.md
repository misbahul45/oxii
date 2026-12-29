# DATA-DICTIONARY

Snapshot PostgreSQL lokal. Default ORM tidak muncul dalam kolom SQL.

## users

DB-SQL-001 · IDENTITY AND WORKSPACE · FG-02 · 8d0821d0ce43. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| email | VARCHAR(320) | tidak | — |
| password_hash | VARCHAR(512) | tidak | — |
| email_verified_at | TIMESTAMP WITH TIME ZONE | ya | — |
| role | VARCHAR(64) | tidak | — |
| status | VARCHAR(32) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |
| updated_at | TIMESTAMP | tidak | now() |

- FK (tenant_id) → tenants (id)
- INDEX ix_users_email (email)
- INDEX ix_users_tenant_id (tenant_id)
- UNIQUE uq_users_email (email)

## tenants

DB-SQL-002 · IDENTITY AND WORKSPACE · FG-04 · 8d0821d0ce43. PK `id`. Gunakan batas akses pemilik infrastruktur atau identitas induk.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| name | VARCHAR(200) | tidak | — |
| slug | VARCHAR(100) | tidak | — |
| status | VARCHAR(32) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |
| updated_at | TIMESTAMP | tidak | now() |

- UNIQUE uq_tenants_slug (slug)

## business_profiles

DB-SQL-003 · IDENTITY AND WORKSPACE · FG-04 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| name | VARCHAR(200) | tidak | — |
| currency | VARCHAR(200) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id) → tenants (id)
- CHECK `currency::text = 'IDR'::text`
- UNIQUE uq_business_profiles_tenant_id (tenant_id)

## branches

DB-SQL-004 · IDENTITY AND WORKSPACE · FG-04 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| name | VARCHAR(200) | tidak | — |
| code | VARCHAR(200) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id) → tenants (id)
- UNIQUE uq_branches_code (tenant_id,code)

## audit_logs

DB-SQL-014 · GOVERNANCE · FG-36 · 8d0821d0ce43. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| user_id | UUID | ya | — |
| action | VARCHAR(120) | tidak | — |
| resource_type | VARCHAR(100) | tidak | — |
| resource_id | VARCHAR(200) | ya | — |
| metadata | JSONB | ya | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id) → tenants (id)
- FK (user_id) → users (id)
- INDEX ix_audit_logs_tenant_id_created_at (tenant_id,created_at)

## products

DB-SQL-029 · CATALOG · FG-13 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| sku | VARCHAR(200) | tidak | — |
| name | VARCHAR(200) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id) → tenants (id)
- UNIQUE uq_products_identity (tenant_id,id)
- UNIQUE uq_products_sku (tenant_id,sku)

## product_prices

DB-SQL-032 · CATALOG · FG-13 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| product_id | UUID | tidak | — |
| amount | NUMERIC(20, 0) | tidak | — |
| effective_at | TIMESTAMP | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id,product_id) → products (tenant_id,id)
- FK (tenant_id) → tenants (id)
- CHECK `amount >= 0::numeric`
- UNIQUE uq_product_prices_product_id (tenant_id,product_id,effective_at)

## customers

DB-SQL-035 · CUSTOMERS AND SALES · FG-12 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| name | VARCHAR(200) | tidak | — |
| code | VARCHAR(200) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id) → tenants (id)
- UNIQUE uq_customers_code (tenant_id,code)
- UNIQUE uq_customers_identity (tenant_id,id)

## orders

DB-SQL-044 · CUSTOMERS AND SALES · FG-10 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| customer_id | UUID | tidak | — |
| reference | VARCHAR(200) | tidak | — |
| status | VARCHAR(200) | tidak | — |
| fulfilled_at | TIMESTAMP WITH TIME ZONE | ya | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id,customer_id) → customers (tenant_id,id)
- FK (tenant_id) → tenants (id)
- CHECK `status::text = ANY (ARRAY['draft'::character varying, 'confirmed'::character varying, 'cancelled'::character varying, 'fulfilled'::character varying]::text[])`
- INDEX ix_orders_customer_id (tenant_id,customer_id)
- UNIQUE uq_orders_identity (tenant_id,id)
- UNIQUE uq_orders_reference (tenant_id,reference)

## order_items

DB-SQL-045 · CUSTOMERS AND SALES · FG-10 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| order_id | UUID | tidak | — |
| product_id | UUID | tidak | — |
| quantity | NUMERIC(18, 3) | tidak | — |
| unit_price | NUMERIC(20, 0) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id,order_id) → orders (tenant_id,id)
- FK (tenant_id,product_id) → products (tenant_id,id)
- FK (tenant_id) → tenants (id)
- CHECK `quantity > 0::numeric AND unit_price >= 0::numeric`
- INDEX ix_order_items_product_id (tenant_id,product_id)
- UNIQUE uq_order_items_identity (tenant_id,id)
- UNIQUE uq_order_items_order_id (tenant_id,order_id,product_id)

## payments

DB-SQL-047 · CUSTOMERS AND SALES · FG-10 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| order_id | UUID | tidak | — |
| reference | VARCHAR(200) | tidak | — |
| amount | NUMERIC(20, 0) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id,order_id) → orders (tenant_id,id)
- FK (tenant_id) → tenants (id)
- CHECK `amount > 0::numeric`
- INDEX ix_payments_order_id (tenant_id,order_id)
- UNIQUE uq_payments_reference (tenant_id,reference)

## stock_balances

DB-SQL-055 · INVENTORY · FG-14 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| product_id | UUID | tidak | — |
| quantity | NUMERIC(18, 3) | tidak | — |
| reserved | NUMERIC(18, 3) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id,product_id) → products (tenant_id,id)
- FK (tenant_id) → tenants (id)
- CHECK `quantity >= reserved AND reserved >= 0::numeric`
- UNIQUE uq_stock_balances_product_id (tenant_id,product_id)

## stock_moves

DB-SQL-056 · INVENTORY · FG-14 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| product_id | UUID | tidak | — |
| reference | VARCHAR(200) | tidak | — |
| quantity | NUMERIC(18, 3) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id,product_id) → products (tenant_id,id)
- FK (tenant_id) → tenants (id)
- CHECK `quantity <> 0::numeric`
- INDEX ix_stock_moves_product_id (tenant_id,product_id)
- UNIQUE uq_stock_moves_reference (tenant_id,reference)

## stock_reservations

DB-SQL-057 · INVENTORY · FG-14 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| order_item_id | UUID | tidak | — |
| quantity | NUMERIC(18, 3) | tidak | — |
| status | VARCHAR(200) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id,order_item_id) → order_items (tenant_id,id)
- FK (tenant_id) → tenants (id)
- CHECK `quantity > 0::numeric AND (status::text = ANY (ARRAY['active'::character varying, 'released'::character varying, 'consumed'::character varying]::text[]))`
- UNIQUE uq_stock_reservations_order_item_id (tenant_id,order_item_id)

## suppliers

DB-SQL-062 · PROCUREMENT · FG-15 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| code | VARCHAR(200) | tidak | — |
| name | VARCHAR(200) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id) → tenants (id)
- UNIQUE uq_suppliers_code (tenant_id,code)
- UNIQUE uq_suppliers_identity (tenant_id,id)

## purchase_orders

DB-SQL-065 · PROCUREMENT · FG-15 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| supplier_id | UUID | tidak | — |
| reference | VARCHAR(200) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id,supplier_id) → suppliers (tenant_id,id)
- FK (tenant_id) → tenants (id)
- INDEX ix_purchase_orders_supplier_id (tenant_id,supplier_id)
- UNIQUE uq_purchase_orders_identity (tenant_id,id)
- UNIQUE uq_purchase_orders_reference (tenant_id,reference)

## purchase_order_items

DB-SQL-066 · PROCUREMENT · FG-15 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| purchase_order_id | UUID | tidak | — |
| product_id | UUID | tidak | — |
| quantity | NUMERIC(18, 3) | tidak | — |
| unit_price | NUMERIC(20, 0) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id,product_id) → products (tenant_id,id)
- FK (tenant_id,purchase_order_id) → purchase_orders (tenant_id,id)
- FK (tenant_id) → tenants (id)
- CHECK `quantity > 0::numeric AND unit_price >= 0::numeric`
- INDEX ix_purchase_order_items_product_id (tenant_id,product_id)
- UNIQUE uq_purchase_order_items_purchase_order_id (tenant_id,purchase_order_id,product_id)

## financial_accounts

DB-SQL-070 · FINANCE · FG-16 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| code | VARCHAR(200) | tidak | — |
| name | VARCHAR(200) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id) → tenants (id)
- UNIQUE uq_financial_accounts_code (tenant_id,code)
- UNIQUE uq_financial_accounts_identity (tenant_id,id)

## financial_transactions

DB-SQL-072 · FINANCE · FG-16 · c617a30bf821. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| account_id | UUID | tidak | — |
| reference | VARCHAR(200) | tidak | — |
| amount | NUMERIC(20, 0) | tidak | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (tenant_id,account_id) → financial_accounts (tenant_id,id)
- FK (tenant_id) → tenants (id)
- CHECK `amount <> 0::numeric`
- INDEX ix_financial_transactions_account_id (tenant_id,account_id)
- UNIQUE uq_financial_transactions_reference (tenant_id,reference)

## agent_runs

DB-SQL-103 · AGENTIC EXECUTION · FG-23 · 8d0821d0ce43. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| job_id | UUID | tidak | — |
| thread_id | VARCHAR(200) | tidak | — |
| graph_version | VARCHAR(50) | tidak | — |
| status | VARCHAR(32) | tidak | — |
| started_at | TIMESTAMP | tidak | now() |
| completed_at | TIMESTAMP | ya | — |

- FK (job_id) → jobs (id)
- FK (tenant_id) → tenants (id)
- INDEX ix_agent_runs_job_id (job_id)
- INDEX ix_agent_runs_tenant_id (tenant_id)
- UNIQUE uq_agent_runs_thread_id (thread_id)

## alembic_version

DB-SQL-139 · Infrastructure · FG-23 · Alembic. PK `version_num`. Gunakan batas akses pemilik infrastruktur atau identitas induk.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| version_num | VARCHAR(32) | tidak | — |


## jobs

DB-SQL-140 · Infrastructure · FG-23 · 8d0821d0ce43. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| user_id | UUID | tidak | — |
| task | TEXT | tidak | — |
| job_type | VARCHAR(64) | tidak | — |
| status | VARCHAR(32) | tidak | — |
| idempotency_key | VARCHAR(200) | ya | — |
| attempt_count | INTEGER | tidak | — |
| max_attempts | INTEGER | tidak | — |
| execution_token | VARCHAR(128) | ya | — |
| lease_expires_at | TIMESTAMP | ya | — |
| result | JSONB | ya | — |
| error_code | VARCHAR(100) | ya | — |
| error_summary | VARCHAR(1000) | ya | — |
| created_at | TIMESTAMP | tidak | now() |
| updated_at | TIMESTAMP | tidak | now() |
| started_at | TIMESTAMP | ya | — |
| completed_at | TIMESTAMP | ya | — |

- FK (tenant_id) → tenants (id)
- FK (user_id) → users (id)
- CHECK `attempt_count >= 0`
- CHECK `max_attempts >= 1`
- CHECK `status::text = ANY (ARRAY['queued'::character varying, 'dispatching'::character varying, 'running'::character varying, 'awaiting_approval'::character varying, 'retrying'::character varying, 'completed'::character varying, 'failed'::character varying, 'cancelled'::character varying, 'dispatch_failed'::character varying]::text[])`
- INDEX ix_jobs_tenant_id_created_at (tenant_id,created_at)
- INDEX ix_jobs_tenant_id_status (tenant_id,status)
- UNIQUE uq_jobs_tenant_idempotency_key (tenant_id,idempotency_key)

## dispatch_outbox

DB-SQL-141 · Infrastructure · FG-23 · 8d0821d0ce43. PK `id`. Gunakan batas akses pemilik infrastruktur atau identitas induk.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| job_id | UUID | tidak | — |
| event_type | VARCHAR(100) | tidak | — |
| payload | JSONB | ya | — |
| status | VARCHAR(32) | tidak | — |
| attempt_count | INTEGER | tidak | — |
| created_at | TIMESTAMP | tidak | now() |
| dispatched_at | TIMESTAMP | ya | — |

- FK (job_id) → jobs (id)
- CHECK `status::text = ANY (ARRAY['pending'::character varying, 'dispatched'::character varying, 'failed'::character varying]::text[])`
- INDEX ix_dispatch_outbox_job_id (job_id)
- INDEX ix_dispatch_outbox_status_created_at (status,created_at)

## job_events

DB-SQL-142 · Infrastructure · FG-23 · 8d0821d0ce43. PK `id`. Batasi pembacaan dan penulisan dengan tenant_id.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| job_id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| event_type | VARCHAR(100) | tidak | — |
| workflow_node | VARCHAR(100) | ya | — |
| message | VARCHAR(500) | ya | — |
| payload | JSONB | ya | — |
| created_at | TIMESTAMP | tidak | now() |

- FK (job_id) → jobs (id)
- FK (tenant_id) → tenants (id)
- INDEX ix_job_events_job_id_created_at (job_id,created_at)

## checkpoint_migrations

DB-SQL-143 · LangGraph · FG-23 · LangGraph. PK `v`. Gunakan batas akses pemilik infrastruktur atau identitas induk.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| v | INTEGER | tidak | — |


## checkpoints

DB-SQL-144 · LangGraph · FG-23 · LangGraph. PK `thread_id,checkpoint_ns,checkpoint_id`. Gunakan batas akses pemilik infrastruktur atau identitas induk.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| thread_id | TEXT | tidak | — |
| checkpoint_ns | TEXT | tidak | ''::text |
| checkpoint_id | TEXT | tidak | — |
| parent_checkpoint_id | TEXT | ya | — |
| type | TEXT | ya | — |
| checkpoint | JSONB | tidak | — |
| metadata | JSONB | tidak | '{}'::jsonb |

- INDEX checkpoints_thread_id_idx (thread_id)

## checkpoint_blobs

DB-SQL-145 · LangGraph · FG-23 · LangGraph. PK `thread_id,checkpoint_ns,channel,version`. Gunakan batas akses pemilik infrastruktur atau identitas induk.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| thread_id | TEXT | tidak | — |
| checkpoint_ns | TEXT | tidak | ''::text |
| channel | TEXT | tidak | — |
| version | TEXT | tidak | — |
| type | TEXT | tidak | — |
| blob | BYTEA | ya | — |

- INDEX checkpoint_blobs_thread_id_idx (thread_id)

## checkpoint_writes

DB-SQL-146 · LangGraph · FG-23 · LangGraph. PK `thread_id,checkpoint_ns,checkpoint_id,task_id,idx`. Gunakan batas akses pemilik infrastruktur atau identitas induk.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| thread_id | TEXT | tidak | — |
| checkpoint_ns | TEXT | tidak | ''::text |
| checkpoint_id | TEXT | tidak | — |
| task_id | TEXT | tidak | — |
| idx | INTEGER | tidak | — |
| channel | TEXT | tidak | — |
| type | TEXT | ya | — |
| blob | BYTEA | tidak | — |
| task_path | TEXT | tidak | ''::text |

- INDEX checkpoint_writes_thread_id_idx (thread_id)


## auth_tokens

DB-SQL-147 · IDENTITY AND WORKSPACE · FG-02 · b7f1c4d92e30. PK `id`.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| user_id | UUID | tidak | — |
| purpose | VARCHAR(32) | tidak | — |
| token_hash | VARCHAR(64) | tidak | — |
| expires_at | TIMESTAMP WITH TIME ZONE | tidak | — |
| consumed_at | TIMESTAMP WITH TIME ZONE | ya | — |
| revoked_at | TIMESTAMP WITH TIME ZONE | ya | — |
| created_at | TIMESTAMP WITH TIME ZONE | tidak | now() |

- FK (tenant_id) → tenants (id)
- FK (user_id) → users (id)
- INDEX ix_auth_tokens_expires_at (expires_at)
- INDEX ix_auth_tokens_user_id_purpose (user_id,purpose)
- UNIQUE uq_auth_tokens_token_hash (token_hash)

## auth_email_deliveries

DB-SQL-148 · IDENTITY AND WORKSPACE · FG-02 · b7f1c4d92e30. PK `id`.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| user_id | UUID | tidak | — |
| token_id | UUID | tidak | — |
| purpose | VARCHAR(32) | tidak | — |
| recipient | VARCHAR(320) | tidak | — |
| status | VARCHAR(16) | tidak | — |
| attempts | INTEGER | tidak | — |
| next_attempt_at | TIMESTAMP WITH TIME ZONE | tidak | — |
| last_error | VARCHAR(64) | ya | — |
| created_at | TIMESTAMP WITH TIME ZONE | tidak | now() |
| updated_at | TIMESTAMP WITH TIME ZONE | tidak | now() |

- FK (tenant_id) → tenants (id)
- FK (token_id) → auth_tokens (id)
- FK (user_id) → users (id)
- INDEX ix_auth_email_deliveries_status_next_attempt_at (status,next_attempt_at)

## auth_idempotency_records

DB-SQL-149 · IDENTITY AND WORKSPACE · FG-02 · b7f1c4d92e30. PK `id`.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| idempotency_key | VARCHAR(200) | tidak | — |
| operation | VARCHAR(32) | tidak | — |
| request_hash | VARCHAR(64) | tidak | — |
| outcome | VARCHAR(64) | tidak | — |
| user_id | UUID | ya | — |
| tenant_id | UUID | ya | — |
| created_at | TIMESTAMP WITH TIME ZONE | tidak | now() |
| expires_at | TIMESTAMP WITH TIME ZONE | tidak | — |

- FK (tenant_id) → tenants (id)
- FK (user_id) → users (id)
- INDEX ix_auth_idempotency_records_expires_at (expires_at)
- UNIQUE uq_auth_idempotency_records_idempotency_key (idempotency_key)

## auth_sessions

DB-SQL-150 · IDENTITY AND WORKSPACE · FG-02 · b7f1c4d92e30. PK `id`.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| id | UUID | tidak | — |
| tenant_id | UUID | tidak | — |
| user_id | UUID | tidak | — |
| created_at | TIMESTAMP WITH TIME ZONE | tidak | now() |
| expires_at | TIMESTAMP WITH TIME ZONE | tidak | — |
| revoked_at | TIMESTAMP WITH TIME ZONE | ya | — |
| revoked_reason | VARCHAR(64) | ya | — |

- FK (tenant_id) → tenants (id)
- FK (user_id) → users (id)
- INDEX ix_auth_sessions_expires_at (expires_at)
- INDEX ix_auth_sessions_user_id (user_id)

## auth_rate_limit_buckets

DB-SQL-151 · IDENTITY AND WORKSPACE · FG-02 · b7f1c4d92e30. PK `bucket`.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| bucket | VARCHAR(128) | tidak | — |
| window_started_at | TIMESTAMP WITH TIME ZONE | tidak | — |
| hits | INTEGER | tidak | — |
| expires_at | TIMESTAMP WITH TIME ZONE | tidak | — |

- INDEX ix_auth_rate_limit_buckets_expires_at (expires_at)

## workspace_records

DB-SQL-152 · IDENTITY AND WORKSPACE · FG-04 · c236ed9b7a01. PK `tenant_id, kind, id`.

| Kolom | Tipe | NULL | Default SQL |
|---|---|---|---|
| tenant_id | UUID | tidak | — |
| kind | VARCHAR(64) | tidak | — |
| id | UUID | tidak | — |
| payload | JSONB | tidak | — |

- FK (tenant_id) → tenants (id)

[Indeks](../INDEX.md)
