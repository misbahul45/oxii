# Pengujian basis data

Jalankan bun run test:integration dalam API Docker. tests/test_foundation.py memeriksa upgrade, batas tenant, SKU ganda, saldo, presisi dan downgrade terisolasi.

Tes DB berada di `apps/api/tests/test_foundation.py` dan ditandai `integration`. Lihat [hasil pengujian](DATABASE-VERIFICATION.md) untuk cakupan terbaru. Jalankan dalam container API dengan variabel `DATABASE_DIRECT_URL` yang menunjuk PostgreSQL development. Tes menolak host di luar `postgres`, `localhost`, atau `127.0.0.1`, serta nama database/pengguna yang bukan `oxii`.

Kasus mencakup:

- Migrasi ke head dan siklus downgrade/upgrade di schema acak yang terisolasi.
- Keselarasan nama tabel, kolom dan nullability antara metadata SQLAlchemy dan schema hasil migrasi.
- Tenant-scoped uniqueness, FK tenant gabungan, status dan batas numerik.
- Inventaris metadata RLS dan kebijakan pada 16 tabel operasional dan `workspace_records`. Uji juga menolak penulisan lintas tenant pada `workspace_records`. Perilaku baca/insert/update/delete, larangan pemindahan tenant, konteks kosong, serta rollback dan reuse koneksi diuji pada tabel representatif `products` dengan role tes `NOBYPASSRLS` non-owner; ini belum menjadi uji perilaku per tabel.
- Dua transaksi PostgreSQL bersamaan yang mencoba mencadangkan unit terakhir.

Kasus berikut **belum tercakup sebagai perilaku database** karena objeknya masih `DESIGN_ONLY`: klaim dan replay `idempotency_keys`, commit atomik event domain ke `outbox_events` beserta deduplikasi consumer, dan pengikatan keputusan approval ke versi usulan/policy yang disetujui. Tambahkan pengujian constraint serta konkurensi untuk masing-masing saat migrasi terkait dibuat. Tes fondasi yang ada tidak membuktikan jaminan tersebut.

Fixture schema dihapus hanya setelah tes dan tidak menyentuh schema aplikasi. Role uji diberi akses hanya ke schema fixture, lalu grant dicabut dan role dihapus. Role `oxii` lokal adalah superuser sehingga tidak dapat dipakai untuk membuktikan enforcement RLS.

Tes berjalan lewat Docker sesuai protokol repositori. Jangan mengganti dengan SQLite atau tes mock ketika PostgreSQL tidak tersedia. Catat Docker blocker secara eksplisit.

[Rencana pengujian database](../08-testing/database/README.md) · [hasil verifikasi](DATABASE-VERIFICATION.md)
