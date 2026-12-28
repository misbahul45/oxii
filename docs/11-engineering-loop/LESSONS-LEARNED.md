# LESSONS-LEARNED

| Temuan | Perubahan struktur yang disarankan |
|---|---|
| Container API tidak memiliki Docker CLI | Jalankan Compose dari host; gunakan container hanya untuk test/check. Catat sebagai blocker bila command dijalankan di dalam API. |
| `127.0.0.1` di container menunjuk container itu sendiri | `DATABASE_DIRECT_URL` di Compose memakai host service `postgres`; verifikasi target sebelum migration. |
| Alembic CLI dan pemanggilan programmatic memiliki sumber URL berbeda | CLI menghormati env URL; programmatic menghormati connection/URL Config dari pemanggil. Tes migration memakai koneksi eksplisit. |
| Role lokal superuser melewati RLS | Uji policy dengan role disposable NOBYPASSRLS dan dokumentasikan bahwa ini bukan bukti role produksi. |
| Metadata migration dapat drift dari ORM | Integration test membandingkan kolom, PK, unique, FK dan indexes pada PostgreSQL. |
| Satu item stok dapat direbut transaksi bersamaan | Conditional update menjadikan kondisi stok dan perubahan counter satu statement atomik; dua koneksi menguji pemenang tunggal. |
| Smoke dan E2E menjawab pertanyaan berbeda | Catat hasil terpisah. Restart web menyelesaikan E2E lokal, bukan perubahan source. |
| Cred demo tampil pada artifact URL awal | Jangan salin URL. Hindari menyimpan payload sensitif di laporan. |

Saat pola berulang, encode koreksi dalam constraint, tes, lint, script atau template handoff.

[Daftar bagian](README.md)
