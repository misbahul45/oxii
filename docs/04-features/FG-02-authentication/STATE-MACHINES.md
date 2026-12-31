# FG-02 · STATE-MACHINES

Pendaftaran publik selalu USER. ADMIN diprovisikan secara internal.

SM-AUT-001 · Siklus interaksi authentication

```mermaid
stateDiagram-v2
    [*] --> anonymous
    anonymous --> pending_verification: valid
    anonymous --> anonymous: email sudah terdaftar
    pending_verification --> [*]
```

Status ini menggambarkan alur pengguna. Implementasi registrasi pada branch task menerapkan status `pending_verification` pada tenant dan user sekaligus; keduanya menjadi `active` pada UF-AUT-003.

SM-AUT-002 · Token reset kata sandi

```mermaid
stateDiagram-v2
    [*] --> issued: alamat terverifikasi dan rate limit lolos
    issued --> consumed: token cocok dan belum kedaluwarsa
    issued --> expired: melewati expiry
    issued --> revoked: reset baru atau pembatalan
    consumed --> [*]
    expired --> [*]
    revoked --> [*]
```

SM-AUT-003 · Verifikasi alamat

```mermaid
stateDiagram-v2
    [*] --> pending_verification
    pending_verification --> active: token cocok, sekali pakai, belum kedaluwarsa
    pending_verification --> expired: token kedaluwarsa
    pending_verification --> pending_verification: token salah atau sudah dipakai
```

SM-AUT-004 · Sesi pengguna

```mermaid
stateDiagram-v2
    [*] --> active
    active --> active: login sukses menerbitkan token sesi baru
    active --> revoked: pemilik mengakhiri sesi
    active --> expired: waktu sesi habis
    revoked --> [*]
    expired --> [*]
```

Implementasi menyimpan state ini di tabel `auth_sessions`. `resolve_identity` membaca baris yang masih hidup pada setiap permintaan, sehingga `revoked` dan `expired` benar-benar menolak permintaan berikutnya.

SM-AUT-005 · Siklus akun

```mermaid
stateDiagram-v2
    [*] --> active
    active --> deactivated: pemilik berwenang dan ownership dipindah
    active --> active: masih pemilik tunggal workspace aktif
    deactivated --> [*]
```

Implementasi menolak transisi dengan 409 `ACCOUNT_OWNERSHIP_CONFLICT` bila pemilik aktif tinggal satu, lalu mencabut semua sesi dan token terbuka dengan retensi 30 hari pada audit.

- SM-IDN-001 · requested → verified jika ADMIN hanya melalui provisioning internal, anggota lama tanpa kepemilikan dikarantina. Jika gagal, tolak tanpa efek.

- SM-SES-001 · requested → verified jika Token lama ditolak dan seed berulang tidak membuat bisnis tambahan. Jika gagal, tolak tanpa efek.
