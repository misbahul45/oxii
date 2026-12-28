# Pemulihan kegagalan

| Kegagalan | Keadaan yang disimpan | Pemulihan |
|---|---|---|
| validasi/otorisasi gagal | tidak ada mutasi domain | tampilkan error stabil; pengguna memperbaiki input atau meminta akses |
| transaksi DB gagal | rollback penuh | retry hanya untuk konflik/timeout DB yang aman |
| event publish gagal sesudah commit | outbox tetap pending | dispatcher mencoba lagi dengan event ID yang sama |
| worker kehilangan lease | job tidak lagi dimiliki worker lama | reject completion dari token lease usang; worker baru claim sesuai state |
| provider timeout, hasil tidak diketahui | `unknown` plus provider reference | rekonsiliasi sebelum retry |
| model/provider gagal | run status dan checkpoint aman | retry terbatas untuk kegagalan transient, lalu fallback/abstain |
| sumber dicabut saat run | reference status tidak aktif | hentikan pemakaian dan ulangi retrieval dari sumber aktif |
| proposal berubah | versi/hash terbaru | approval lama tidak berlaku |

Setiap recovery menjaga audit trail. Jangan menghapus kegagalan, mengubahnya menjadi sukses, atau mengulang efek luar tanpa reconciliation.

[Daftar bagian](README.md)
