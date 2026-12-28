# FG-02 · STATE-MACHINES

SM-AUT-001 · Siklus interaksi authentication

```mermaid
stateDiagram-v2
    [*] --> anonymous
    anonymous --> pending_verification: valid
    anonymous --> anonymous: email sudah terdaftar
    pending_verification --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.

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

SM-AUT-005 · Siklus akun

```mermaid
stateDiagram-v2
    [*] --> active
    active --> deactivated: pemilik berwenang dan ownership dipindah
    active --> active: masih pemilik tunggal workspace aktif
    deactivated --> [*]
```
