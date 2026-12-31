# Versioning kontrak

OpenAPI menjaga versi HTTP melalui `/api/v1`. Tambah field optional dan perilaku backward-compatible terlebih dahulu. Perubahan makna field, penghapusan, enum removal, atau perubahan status/side effect adalah breaking.

Karena web dan API dirilis terpisah, pertahankan kompatibilitas selama caller lama hidup. Urutannya: tambah server contract, generate klien, migrasikan caller, ukur pemakaian lama, lalu hapus hanya setelah kedua aplikasi dan external consumers berada pada versi aman. Endpoint workspace dan team yang retired tidak boleh tetap memberi permissions lama selama masa transisi.

Event memakai versi schema di nama event. Tool schema dan agent workflow membawa version pada registry/evaluation. Checkpoint lama hanya dilanjutkan jika graph dapat membaca state version itu; selainnya hentikan dan minta run baru.

Jalankan `bun run generate:api`, lalu `bun run generate:api -- --verify`.

[Daftar bagian](README.md)
