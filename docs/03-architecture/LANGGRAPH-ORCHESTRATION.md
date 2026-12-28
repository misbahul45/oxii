# Orkestrasi LangGraph

Graf orkestrasi memakai typed state dan node dengan satu tanggung jawab. Pola dasar adalah `validate → retrieve → plan → evaluate → respond_or_propose`. Cabang deterministik memutuskan apakah ada bukti cukup, apakah tool baca dibutuhkan, dan apakah handoff manusia diperlukan.

Checkpoint menyimpan status yang diperlukan untuk resume pada run ID dan tenant yang sama. Sebelum resume, graph memeriksa bahwa membership, sumber, approval, dan versi masih berlaku. Revoke atau perubahan material menghentikan run lama.

| Kondisi | Transisi |
|---|---|
| input tidak valid / tidak berizin | terminal `rejected` tanpa tool |
| bukti tidak cukup | `abstain` atau `human_review` |
| output model tidak lolos schema | satu perbaikan terbatas lalu `failed` |
| tool baca timeout | retry terukur jika aman, lalu error terkontrol |
| perlu aksi | buat proposal, interrupt untuk approval |
| approval berubah/kedaluwarsa | `stale` dan minta versi baru |
| cancel sebelum eksekusi | terminal `cancelled` |

Jangan masukkan panggilan provider atau transaksi domain ke node besar yang tidak dapat diuji terpisah. Batas retry, checkpoint backend, dan persistensi state adalah keputusan runtime yang harus tetap sesuai konfigurasi aktual.

[Daftar bagian](README.md)
