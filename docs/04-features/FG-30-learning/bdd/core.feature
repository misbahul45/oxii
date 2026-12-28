@FG-30
Feature: mencatat hipotesis dari evaluasi

  @BDD-LRN-001 @UF-LRN-001 @positive @e2e @R1 @P0
  Scenario: mencatat hipotesis dari evaluasi
    Given analis memiliki izin dan prasyarat yang valid
    When analis mencatat hipotesis dari evaluasi
    Then hipotesis menautkan bukti tanpa mengubah kebijakan aktif

  @BDD-LRN-002 @UF-LRN-001 @negative @boundary @R1 @P0
  Scenario: evaluasi belum lengkap
    Given analis mencoba mencatat hipotesis dari evaluasi
    And evaluasi belum lengkap
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-LRN-003 @UF-LRN-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given analis tidak berwenang untuk objek atau tenant yang diminta
    When analis mencatat hipotesis dari evaluasi
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-LRN-004 @UF-LRN-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mencatat hipotesis dari evaluasi diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-LRN-005 @UF-LRN-002 @positive @R1 @P0
  Scenario: meninjau hipotesis perbaikan sebelum diaktifkan
    Given analis memiliki izin dan prasyarat yang valid
    When analis meninjau hipotesis perbaikan sebelum diaktifkan
    Then hipotesis mencatat bukti, peninjau, versi kebijakan, dan keputusan

  @BDD-LRN-006 @UF-LRN-002 @negative @boundary @recovery @R1 @P0
  Scenario: bukti tidak cukup atau perubahan kebijakan belum disetujui
    Given analis mencoba meninjau hipotesis perbaikan sebelum diaktifkan
    And bukti tidak cukup atau perubahan kebijakan belum disetujui
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
