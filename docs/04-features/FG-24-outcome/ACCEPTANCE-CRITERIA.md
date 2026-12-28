# FG-24 · Kriteria penerimaan

## Alur utama

- **REQ-OUT-001** · analis dapat membandingkan hasil tindakan dengan target; sistem menghasilkan **evaluasi mencatat selisih dan jendela pengukuran** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: jendela pengukuran belum selesai.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-OUT-002 · mencatat umpan balik atas hasil terukur

- analis dapat mencatat umpan balik atas hasil terukur; hasil baca ulang adalah **umpan balik terhubung ke jendela ukur, hasil, dan tindakan asal**.
- Jika jendela ukur masih terbuka atau hasil belum diverifikasi, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
