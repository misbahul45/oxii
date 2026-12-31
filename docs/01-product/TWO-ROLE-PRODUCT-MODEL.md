# Model produk dua peran (kanonik)

Dokumen ini adalah spesifikasi produk kanonik untuk arsitektur **Two-Role Single-Business SaaS**. Dokumen ini mensuperses setiap persyaratan produk lama yang bertentangan, termasuk matriks peran multi-peran di [USER-ROLES.md](USER-ROLES.md). Aturan engineering, integritas data, dan kontribusi repository tetap berlaku.

## 1. Dua peran aplikasi

Satu-satunya peran akun aplikasi yang valid adalah:

```text
enum AccountRole {
    ADMIN
    USER
}
```

Seluruh peran manusia lain dalam model lama (Owner, Business Manager, Store Manager, Cashier, Sales Staff, Inventory Staff, Procurement Staff, Marketing Staff, Finance Staff, Analyst, Auditor, Operator, Viewer, Workspace Administrator, dan peran bisnis legacy lainnya) dihapus dari model otorisasi produk aktif.

Kategori berikut **bukan** peran aplikasi dan tidak boleh dipakai sebagai alternatif nama peran:

- Plan langganan adalah produk komersial.
- Agent AI adalah komponen perangkat lunak.
- Worker background adalah identitas layanan.
- PM, D1, D2, D3 adalah penugasan engineering.
- Pelanggan dan karyawan yang tersimpan sebagai record bisnis adalah entitas domain.

Peran database PostgreSQL, role runtime, identitas OAuth, dan principal infrastruktur tidak ikut dihapus dalam refactor ini.

## 2. Satu bisnis per USER

Invarian produk:

```text
Satu akun USER
    -> Satu bisnis
    -> Satu batas data bisnis yang terisolasi
    -> Satu hubungan langganan aktif
    -> Satu konteks AI yang dipersonalisasi
```

USER tidak pernah diminta untuk:

- Membuat banyak workspace.
- Memilih atau mengganti workspace aktif.
- Bergabung ke workspace lain.
- Mengundang anggota tim.
- Menetapkan peran bisnis.
- Mengonfigurasi izin karyawan.
- Meminta akses ke bisnis lain.
- Memilih bisnis mana yang dikelola setelah login.

USER boleh memiliki nol profil bisnis yang selesai saat awal onboarding. Setelah provisioning selesai, tepat satu bisnis menjadi milik USER tersebut. Akun ADMIN boleh ada tanpa bisnis. Invarian ini ditegakkan di database dan backend, termasuk pada request registrasi/onboarding yang berjalan bersamaan, bukan hanya di frontend.

## 3. Isolasi data pelanggan tetap dijaga

Perilaku multi-workspace dihapus dari pengalaman produk, tetapi arsitektur multi-tenant internal tetap dipertahankan untuk mengisolasi pelanggan SaaS yang independen. `tenant_id` dapat tetap dipakai secara internal sebagai batas kepemilikan bisnis tunggal; tidak perlu rename mekanis seluruh identifier tenant. Frontend memakai terminologi "Bisnis Saya" / "Profil Bisnis". Identifier tenant internal tetap menjadi detail implementasi. Client tidak pernah dipercaya: `tenant_id`, `workspace_id`, `business_id`, slug, maupun header yang dikirim klien bukan bukti otorisasi. Kepemilikan bisnis selalu diselesaikan dari akun terautentikasi dan data server-side yang terverifikasi.

## 4. USER memiliki otoritas penuh atas bisnisnya

USER memiliki otoritas penuh untuk mengoperasikan seluruh modul bisnis yang tersedia untuk bisnisnya, termasuk Business Profile, Conversational Onboarding, Adaptive Command Center, AI Copilot, Business Strategy, Market Intelligence, Marketing Studio, Sales, Customer Management, Customer Inbox, Product Catalog, Inventory, Procurement, Finance, Pricing, Analytics, Business Digital Twin, What-If Sandbox, Proactive Intelligence, Action Center, AI Approvals, Controlled Execution, Outcome Verification, Multimodal Processing, Knowledge Base, Knowledge Graph, AI Memory, Personalization, Continuous Learning, Integration Hub, Import dan Synchronization, Automation Policy, Notifications, Account Security, Subscription dan Billing, serta Customer Support.

Tidak ada pembatasan berbasis peran antar modul bisnis untuk akun USER. Entitlement langganan boleh mengendalikan akses komersial dan konsumsi resource. Untuk implementasi awal, sediakan langganan development full-access yang dapat dikonfigurasi agar setiap modul bisnis yang diimplementasikan dapat diuji end-to-end. Pembatasan fitur berbayar tidak boleh diperkenalkan sembarangan tanpa konfigurasi produk yang disetujui.

## 5. Model langganan

OXII adalah sistem operasi bisnis AI berbasis langganan untuk operator UMKM perorangan. Pisahkan dengan jelas: identitas akun, status akun, kepemilikan bisnis, status langganan, plan, entitlement, pemakaian resource, otorisasi operasional, dan kebijakan eksekusi AI. Semua ini tidak boleh digabung menjadi satu enum peran.

- Plan yang didukung sebagai fixture development: Trial, Starter, Professional, Business. Nama dan harga final mengikuti konfigurasi produk yang disetujui; dokumentasi tidak boleh mengarang harga komersial.
- Siklus langganan: `TRIALING`, `PENDING_PAYMENT`, `ACTIVE`, `PAST_DUE`, `GRACE_PERIOD`, `CANCELED`, `EXPIRED` (adaptasi dengan state machine terverifikasi yang sudah ada bila relevan).
- Satu bisnis tidak boleh memiliki dua periode langganan aktif yang tumpang tindih; notifikasi pembayaran duplikat atau terlambat tidak boleh mengaktifkan/memperpanjang/mendinggrade langganan dua kali.
- Langganan kedaluwarsa tidak menghapus data bisnis; tetap ada akses ke login, pemulihan akun, manajemen langganan, riwayat tagihan, dukungan, dan ekspor data sesuai kebijakan.
- Pembayaran bisnis (penjualan pelanggan) tidak boleh dicampur dengan domain pembayaran SaaS (tagihan langganan).

## 6. Batas ADMIN

ADMIN mengelola platform OXII: pengguna terdaftar, langganan, plan, pembayaran, pemakaian, dukungan, konfigurasi platform, dan kesehatan operasional. ADMIN tidak pernah secara otomatis menjadi pemilik bisnis pelanggan, tidak dapat membaca data privat pelanggan lewat dashboard biasa, tidak dapat mengeksekusi aksi AI pelanggan, dan tidak menjadi bypass RLS tanpa batas. Pendaftaran publik selalu membuat USER dan tidak pernah bisa membuat ADMIN.

## 7. Alur produk

Pengguna baru: landing publik -> register (USER) -> verifikasi email -> login -> provisioning otomatis satu bisnis -> onboarding percakapan -> Command Center. Pengguna kembali: login -> resolusi bisnis otomatis -> lanjutkan onboarding bila belum selesai -> Command Center. ADMIN: login -> Admin Dashboard. Tidak ada lagi workspace picker, role picker saat signup, atau UI undangan tim di produk aktif.

## 8. Dokumen terkait

- [Arsitektur dua peran](../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md)
- [Model domain dua peran](../02-domain/TWO-ROLE-DOMAIN-MODEL.md)
- [Spesifikasi migrasi database](../06-database/TWO-ROLE-MIGRATION-SPEC.md)
- [Peran lama yang disuperses](USER-ROLES.md)

[Daftar bagian](README.md)
