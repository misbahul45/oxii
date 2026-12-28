@FG-12
Feature: mencatat nama dan kode pelanggan

  @BDD-CUS-001 @UF-CUS-001 @positive @e2e @R1 @P0
  Scenario: mencatat nama dan kode pelanggan
    Given staf penjualan memiliki izin dan prasyarat yang valid
    When staf penjualan mencatat nama dan kode pelanggan
    Then kode dapat dicari dalam ruang kerja

  @BDD-CUS-002 @UF-CUS-001 @negative @boundary @R1 @P0
  Scenario: kode pelanggan telah dipakai
    Given staf penjualan mencoba mencatat nama dan kode pelanggan
    And kode pelanggan telah dipakai
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-CUS-003 @UF-CUS-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given staf penjualan tidak berwenang untuk objek atau tenant yang diminta
    When staf penjualan mencatat nama dan kode pelanggan
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-CUS-004 @UF-CUS-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mencatat nama dan kode pelanggan diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-CUS-005 @UF-CUS-002 @positive @R1 @P0
  Scenario: memperbarui kontak pelanggan dengan persetujuan
    Given staf penjualan memiliki izin dan prasyarat yang valid
    When staf penjualan memperbarui kontak pelanggan dengan persetujuan
    Then kontak baru tersimpan dan perubahan sensitif diaudit

  @BDD-CUS-006 @UF-CUS-002 @negative @boundary @recovery @R1 @P0
  Scenario: kontak duplikat atau tidak valid
    Given staf penjualan mencoba memperbarui kontak pelanggan dengan persetujuan
    And kontak duplikat atau tidak valid
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
