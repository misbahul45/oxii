# EXISTING-SCHEMA

Riwayat Alembic tunggal adalah `4a7fb5bcba8f` → `8d0821d0ce43` → `c617a30bf821` → `2a91d8c60f4e`. Alembic mencatat versi sendiri dan LangGraph mengelola checkpoint terpisah.

- [users](DATA-DICTIONARY.md#users)
- [tenants](DATA-DICTIONARY.md#tenants)
- [audit_logs](DATA-DICTIONARY.md#audit_logs)
- [agent_runs](DATA-DICTIONARY.md#agent_runs)
- [alembic_version](DATA-DICTIONARY.md#alembic_version)
- [jobs](DATA-DICTIONARY.md#jobs)
- [dispatch_outbox](DATA-DICTIONARY.md#dispatch_outbox)
- [job_events](DATA-DICTIONARY.md#job_events)
- [checkpoint_migrations](DATA-DICTIONARY.md#checkpoint_migrations)
- [checkpoints](DATA-DICTIONARY.md#checkpoints)
- [checkpoint_blobs](DATA-DICTIONARY.md#checkpoint_blobs)
- [checkpoint_writes](DATA-DICTIONARY.md#checkpoint_writes)

Pendaftaran model melalui `apps/api/oxii/core/database.py`. User memiliki satu tenant dan email unik global. Jangan membuat sistem sesi kedua. Revision `c617a30bf821` sudah diterapkan lokal dan tetap immutable; perubahan berikutnya harus berupa revision aditif.

## Tabel fondasi

Revision `c617a30bf821` menambahkan `business_profiles`, `branches`, `customers`, `products`, `product_prices`, `stock_balances`, `orders`, `order_items`, `stock_reservations`, `stock_moves`, `payments`, `suppliers`, `purchase_orders`, `purchase_order_items`, `financial_accounts`, dan `financial_transactions`. Revision `2a91d8c60f4e` menambahkan RLS ke tepat 16 tabel tersebut. Definisi kolom aktual tersedia pada [kamus data](DATA-DICTIONARY.md).

[Indeks](../INDEX.md)
