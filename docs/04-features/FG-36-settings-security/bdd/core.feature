@FG-36
Feature: mencabut izin pemrosesan opsional

  @BDD-SEC-001 @UF-SEC-001 @positive @e2e @R1 @P0
  Scenario: mencabut izin pemrosesan opsional
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik mencabut izin pemrosesan opsional
    Then riwayat mencatat pencabutan dan tujuan pemrosesan

  @BDD-SEC-002 @UF-SEC-001 @negative @boundary @R1 @P0
  Scenario: tujuan pemrosesan tidak dikenal
    Given pemilik mencoba mencabut izin pemrosesan opsional
    And tujuan pemrosesan tidak dikenal
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-SEC-003 @UF-SEC-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik mencabut izin pemrosesan opsional
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-SEC-004 @UF-SEC-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mencabut izin pemrosesan opsional diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-SEC-005 @UF-SEC-002 @positive @R1 @P0
  Scenario: mencabut persetujuan pemrosesan AI opsional
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik mencabut persetujuan pemrosesan AI opsional
    Then pemrosesan opsional berikutnya berhenti dan status persetujuan terbaru tercatat

  @BDD-SEC-006 @UF-SEC-002 @negative @boundary @recovery @R1 @P0
  Scenario: peminta bukan pemilik data yang berwenang
    Given pemilik mencoba mencabut persetujuan pemrosesan AI opsional
    And peminta bukan pemilik data yang berwenang
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
