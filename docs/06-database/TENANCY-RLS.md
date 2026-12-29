# TENANCY-RLS

RLS aktif pada tabel operasional fondasi yang baru. Tabel runtime lama tetap tidak berubah karena belum punya jalur konteks tenant transaksi.

## Cakupan aktif

Revisi `2a91d8c60f4e` mengaktifkan Row-Level Security dan membuat satu kebijakan `tenant_isolation` untuk masing-masing tabel berikut: `business_profiles`, `branches`, `customers`, `products`, `product_prices`, `stock_balances`, `orders`, `order_items`, `stock_reservations`, `stock_moves`, `payments`, `suppliers`, `purchase_orders`, `purchase_order_items`, `financial_accounts`, dan `financial_transactions`.

Revisi `c236ed9b7a01` menerapkan kebijakan yang sama pada `workspace_records`. Tabel `auth_*` tetap di luar cakupan RLS.

Kebijakan memakai kondisi yang sama untuk `USING` dan `WITH CHECK`:

```sql
tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid
```

Nilai kosong atau belum disetel menjadi `NULL`, sehingga pembacaan tidak mengembalikan baris dan penulisan tidak lolos pemeriksaan kebijakan. Nilai UUID malformed menimbulkan error dan transaksi gagal. Konteks harus dipasang sebagai `SET LOCAL app.tenant_id = ...` atau `set_config(..., true)` di transaksi yang sama dengan query.

## Penilaian isolasi

- Foreign key gabungan mencegah relasi lintas tenant sekalipun pemanggil mencoba mengirim ID tenant lain.
- RLS membatasi `SELECT`, `UPDATE`, dan `DELETE` melalui `USING`; `INSERT` dan nilai baru `UPDATE` dibatasi `WITH CHECK`.
- RLS tidak dipaksa ke pemilik tabel. Pemilik, superuser, dan role `BYPASSRLS` dapat melewatinya. Role runtime harus non-owner dan tanpa `BYPASSRLS` agar RLS menjadi lapisan isolasi nyata.
- Role lokal `oxii` terukur sebagai superuser/BYPASSRLS. Karena itu uji dengan role sementara `NOBYPASSRLS` membuktikan perilaku kebijakan, bukan profil keamanan koneksi runtime lokal.
- `app.tenant_id` adalah konteks dari aplikasi, bukan identitas database yang ditandatangani. Role aplikasi yang memegang kredensial tetap dapat memilih GUC lain; otorisasi aplikasi wajib menetapkan tenant yang benar sebelum query.
- Tabel `tenants`, `users`, `audit_logs`, `jobs`, `dispatch_outbox`, `job_events`, `agent_runs`, dan checkpoint sengaja tidak berubah. Kebijakan baru tidak boleh mengganggu autentikasi, worker, atau checkpointer yang belum mengatur konteks tenant.

## Kontrak integrasi yang masih diperlukan

Jalur workspace lokal memakai `open_context` untuk memasang konteks tenant dari sesi pada transaksi yang sama. Database Engineer dan Technical Lead perlu memverifikasi setiap jalur lain memakai role terbatas sebelum akses produksi. Jangan memakai `SET` sesi biasa pada koneksi pool. Jalur worker perlu tenant eksplisit dari job yang sudah diverifikasi. Dukungan admin atau support memerlukan grant eksplisit dan jejak audit; jangan menambahkan bypass generik.

Uji disposable mencakup baca, insert, update, perubahan `tenant_id`, delete, konteks kosong, metadata kebijakan, serta penggunaan ulang koneksi setelah rollback. Uji tidak mengklaim verifikasi role produksi.

[Daftar bagian](README.md)
