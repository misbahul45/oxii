@FG-09
Feature: menyusun kampanye dengan batas biaya

  @BDD-CAM-001 @UF-CAM-001 @positive @e2e @R1 @P0
  Scenario: menyusun kampanye dengan batas biaya
    Given pemasar memiliki izin dan prasyarat yang valid
    When pemasar menyusun kampanye dengan batas biaya
    Then draf memuat sasaran tanpa mengirim pesan

  @BDD-CAM-002 @UF-CAM-001 @negative @boundary @R1 @P0
  Scenario: biaya melebihi batas
    Given pemasar mencoba menyusun kampanye dengan batas biaya
    And biaya melebihi batas
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-CAM-003 @UF-CAM-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemasar tidak berwenang untuk objek atau tenant yang diminta
    When pemasar menyusun kampanye dengan batas biaya
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-CAM-004 @UF-CAM-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menyusun kampanye dengan batas biaya diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-CAM-005 @UF-CAM-002 @positive @R1 @P0
  Scenario: menyetujui kampanye sebelum penjadwalan
    Given pemasar memiliki izin dan prasyarat yang valid
    When pemasar menyetujui kampanye sebelum penjadwalan
    Then kampanye hanya dijadwalkan setelah tinjauan dan pemeriksaan anggaran

  @BDD-CAM-006 @UF-CAM-002 @negative @boundary @recovery @R1 @P0
  Scenario: anggaran terlampaui atau konten belum ditinjau
    Given pemasar mencoba menyetujui kampanye sebelum penjadwalan
    And anggaran terlampaui atau konten belum ditinjau
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
