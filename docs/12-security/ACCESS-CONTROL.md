# Kontrol akses

Otorisasi menggabungkan actor yang terautentikasi, membership aktif, tenant aktif, resource ownership, action, state, dan policy version. Authentication saja tidak cukup untuk mengizinkan mutasi.

| Aksi | Owner | Manager | Operator | Analyst | Approver | Support admin |
|---|---:|---:|---:|---:|---:|---:|
| baca data operasi tenant | ya | sesuai scope | sesuai scope | metrik yang diizinkan | proposal dan bukti yang ditugaskan | hanya data yang disetujui |
| ubah katalog/order/stok | ya | sesuai scope | sesuai tugas | tidak | tidak | tidak |
| ubah policy atau member | ya | tidak kecuali delegasi eksplisit | tidak | tidak | tidak | tidak |
| buat proposal | ya | ya | sesuai capability | hipotesis saja | tidak | tidak |
| approve/reject | owner jika policy | jika policy | tidak untuk aksi sendiri | tidak | hanya ditugaskan | tidak |
| eksekusi aksi | service setelah approval | service setelah approval | service setelah approval | tidak | tidak | tidak |
| akses dukungan lintas tenant | tidak otomatis | tidak | tidak | tidak | tidak | scope/expiry + owner approval |

Role table adalah rancangan minimum. Product owner menetapkan delegation dan separation of duties final sebelum implementasi. Semua response menyaring data sesuai resource ownership. Denial menggunakan error contract yang tidak mengungkap keberadaan objek tenant lain.

[Agent permission](AGENT-PERMISSIONS.md) · [kontrak](../07-contracts/AUTHORIZATION.md)

[Daftar bagian](README.md)
