# FG-37 · Dependensi

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## Hard gate

FG-04 tetap menjadi dependensi keras. Bukti berikut memenuhi syarat konteks bisnis untuk `TASK-SUB-001` saja. Status penyedia tetap `IN_REVIEW`. Tugas lain mengikuti blocker masing-masing.

## DEP-BIL-001

Pada `a7f9c33` dan `a466884`, [uji integrasi dua akun](../../../apps/api/tests/integration/test_subscription_business_context.py) menjalankan registrasi, verifikasi, login dan `API-BIZ-001` melalui FastAPI dan PostgreSQL sementara. Jalankan dari `apps/api` di Docker dengan `uv run --locked pytest tests/integration/test_subscription_business_context.py`.

- Dua USER memakai kunci yang sama dan memperoleh bisnis serta pemilik yang berbeda. `owner_user_id` harus cocok dengan `id` akun, `business_id` dengan tenant sesi, `ownership_status=verified` dan `status=ACTIVE`.
- Perubahan profil A menaikkan versi dari 1 ke 2. Profil B tetap identik. Server menolak ID bisnis, tenant dan pemilik yang disisipkan klien dengan `422`.
- Setelah sesi A dicabut, pembacaan identitas, bisnis dan pengulangan POST A menghasilkan `401`. B tetap mendapat profil semula.

SUB harus membaca konteks terkini di server. Jangan memakai profil dari respons pengulangan sebagai bukti izin. Jika sesi, kepemilikan atau isolasi gagal diverifikasi, tolak operasi sebelum membaca hasil tersimpan. Versi profil bisnis berbeda dari versi langganan dan revisi paket.

Pengujian ini tidak membuktikan implementasi [API-SUB-001](CONTRACTS.md#api-sub-001), pembayaran atau penerimaan seluruh FG-04.

TASK `TASK-BIL-001` memakai branch rencana `feat/fg37-task-bil-001-billing` yang belum dibuat. Bukti kosong berarti belum ada verifikasi runtime.
