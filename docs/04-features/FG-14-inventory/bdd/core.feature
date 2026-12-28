@FG-14
Feature: mencadangkan satu unit stok terakhir

  @BDD-INV-001 @UF-INV-001 @positive @e2e @R1 @P0
  Scenario: mencadangkan satu unit stok terakhir
    Given petugas gudang memiliki izin dan prasyarat yang valid
    When petugas gudang mencadangkan satu unit stok terakhir
    Then stok tersedia nol dan stok fisik tetap satu

  @BDD-INV-002 @UF-INV-001 @negative @boundary @R1 @P0
  Scenario: stok telah dicadangkan pesanan lain
    Given petugas gudang mencoba mencadangkan satu unit stok terakhir
    And stok telah dicadangkan pesanan lain
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-INV-003 @UF-INV-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given petugas gudang tidak berwenang untuk objek atau tenant yang diminta
    When petugas gudang mencadangkan satu unit stok terakhir
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-INV-004 @UF-INV-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mencadangkan satu unit stok terakhir diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-INV-005 @UF-INV-001 @concurrency @idempotency @R1 @P0
  Scenario: dua permintaan bersamaan
    Given dua aktor mengubah versi atau sumber yang sama
    When kedua permintaan diproses bersamaan
    Then tepat satu reservasi berhasil, stok tersedia nol, dan stok fisik tetap satu

  @BDD-INV-006 @UF-INV-002 @positive @R1 @P0
  Scenario: melepas reservasi stok yang tidak lagi diperlukan
    Given petugas gudang memiliki izin dan prasyarat yang valid
    When petugas gudang melepas reservasi stok yang tidak lagi diperlukan
    Then stok tersedia bertambah satu kali dan riwayat pergerakan tetap utuh

  @BDD-INV-007 @UF-INV-002 @negative @boundary @recovery @R1 @P0
  Scenario: reservasi telah dipenuhi atau sudah dilepas
    Given petugas gudang mencoba melepas reservasi stok yang tidak lagi diperlukan
    And reservasi telah dipenuhi atau sudah dilepas
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-INV-008 @UF-INV-003 @positive @R1 @P0
  Scenario: memindahkan stok antar lokasi
    Given petugas gudang memiliki izin dan prasyarat yang valid
    When petugas gudang memindahkan stok antar lokasi
    Then mutasi keluar dan masuk seimbang dalam satu transaksi dan riwayat tetap utuh

  @BDD-INV-009 @UF-INV-003 @negative @boundary @recovery @R1 @P0
  Scenario: lokasi tujuan tidak aktif atau stok tersedia tidak cukup
    Given petugas gudang mencoba memindahkan stok antar lokasi
    And lokasi tujuan tidak aktif atau stok tersedia tidak cukup
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-INV-010 @UF-INV-004 @positive @R1 @P0
  Scenario: merekonsiliasi jumlah fisik dengan saldo stok
    Given petugas gudang memiliki izin dan prasyarat yang valid
    When petugas gudang merekonsiliasi jumlah fisik dengan saldo stok
    Then selisih menghasilkan adjustment terlacak tanpa menghapus riwayat pergerakan

  @BDD-INV-011 @UF-INV-004 @negative @boundary @recovery @R1 @P0
  Scenario: hitung fisik belum disetujui atau saldo berubah sejak pembacaan
    Given petugas gudang mencoba merekonsiliasi jumlah fisik dengan saldo stok
    And hitung fisik belum disetujui atau saldo berubah sejak pembacaan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
