@FG-21
Feature: mengajukan perubahan harga beserta alasan

  @BDD-ACT-001 @UF-ACT-001 @positive @e2e @R1 @P0
  Scenario: mengajukan perubahan harga beserta alasan
    Given manajer memiliki izin dan prasyarat yang valid
    When manajer mengajukan perubahan harga beserta alasan
    Then usulan berversi menunggu keputusan tanpa efek eksternal

  @BDD-ACT-002 @UF-ACT-001 @negative @boundary @R1 @P0
  Scenario: harga usulan negatif
    Given manajer mencoba mengajukan perubahan harga beserta alasan
    And harga usulan negatif
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-ACT-003 @UF-ACT-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given manajer tidak berwenang untuk objek atau tenant yang diminta
    When manajer mengajukan perubahan harga beserta alasan
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-ACT-004 @UF-ACT-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mengajukan perubahan harga beserta alasan diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-ACT-005 @UF-ACT-002 @positive @R1 @P0
  Scenario: membatalkan usulan tindakan yang belum disetujui
    Given manajer memiliki izin dan prasyarat yang valid
    When manajer membatalkan usulan tindakan yang belum disetujui
    Then usulan dibatalkan dan tidak dapat masuk antrean eksekusi

  @BDD-ACT-006 @UF-ACT-002 @negative @boundary @recovery @R1 @P0
  Scenario: usulan sudah disetujui atau dijalankan
    Given manajer mencoba membatalkan usulan tindakan yang belum disetujui
    And usulan sudah disetujui atau dijalankan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
