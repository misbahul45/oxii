# Unggahan privat melalui Next.js

Di Settings, pilih satu berkas lalu tekan **Unggah berkas**. Komponen web lain dapat memanggil [uploadFile](../../apps/web/src/features/uploads/components/upload-api.ts) dengan objek `File` dan sinyal pembatalan opsional.

## Konfigurasi

Simpan `UPLOADTHING_TOKEN` di `apps/web/.env.local`. Muat ulang server web setelah mengubah konfigurasi. Jangan gunakan awalan `NEXT_PUBLIC_`.

Untuk paket gratis, tetapkan `UPLOAD_ENCRYPTION_KEY` berupa 32 byte acak dalam 64 karakter heksadesimal. Gunakan kunci terpisah per lingkungan dan simpan cadangannya. OXII mengenkripsi isi dengan AES-256-GCM sebelum mengunggahnya sebagai lampiran bernama acak. Objek di UploadThing dapat diakses publik dalam bentuk terenkripsi. Nama asli hanya ada di tiket terenkripsi. Server mengikat tiket dan isi ke tenant serta pengguna aktif. Kehilangan kunci membuat berkas tidak dapat dibaca.

Tanpa kunci enkripsi, server meminta ACL privat UploadThing yang membutuhkan paket berbayar. Jika penyedia menolak, server tidak mencoba ulang dengan akses publik.

## HTTP

[POST /bff/uploads](../../apps/web/src/app/bff/uploads/route.ts) menerima `multipart/form-data` dari origin web dengan cookie sesi. Server mencocokkan pengguna dan tenant dengan `GET /api/v1/auth/me` sebelum membaca isi berkas. Kirim satu field `file` berisi 1 sampai 4.194.304 byte. Batas tambahan untuk pembungkus multipart adalah 65.536 byte. Browser mengatur boundary secara otomatis.

Respons 201 berisi `data.key`, `data.name`, `data.size` dalam byte, `data.url` dan `request_id`. Tautan unduh berlaku 10 menit. Dalam mode terenkripsi, `GET /bff/uploads?ticket=…` memeriksa sesi dan identitas pengunggah sebelum membuka lampiran. Dalam mode ACL privat, pemegang URL bertanda tangan dapat mengunduh langsung. Jangan mencatat URL tersebut. Kedaluwarsa tautan tidak menghapus berkas. Belum ada daftar berkas atau mekanisme pembaruan tautan.

Respons galat memakai `error.code`, `error.message` dan `request_id`. Status 400 berarti formulir tidak valid, 401 atau 403 berarti akses ditolak, 413 berarti terlalu besar, 415 berarti tipe permintaan salah, 503 berarti token belum tersedia, dan 502 dapat berarti layanan penyimpanan atau pembuatan tautan gagal. Jangan mengulang POST otomatis. Jika respons hilang setelah penyimpanan, percobaan baru dapat membuat salinan.

Berkas diperlakukan sebagai lampiran, tanpa eksekusi atau interpretasi isinya. Rute ini tidak membuat dokumen bisnis, memicu OCR, atau menerbitkan event [FG-25](../04-features/FG-25-multimodal/DEPENDENCIES.md).
