@FG-20
Feature: meninjau sinyal penurunan omzet

  @BDD-SIG-001 @UF-SIG-001 @positive @e2e @R1 @P0
  Scenario: meninjau sinyal penurunan omzet
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik meninjau sinyal penurunan omzet
    Then peringatan menunjukkan nilai awal dan selisih

  @BDD-SIG-002 @UF-SIG-001 @negative @boundary @R1 @P0
  Scenario: periode pembanding kosong
    Given pemilik mencoba meninjau sinyal penurunan omzet
    And periode pembanding kosong
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-SIG-003 @UF-SIG-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik meninjau sinyal penurunan omzet
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-SIG-004 @UF-SIG-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi meninjau sinyal penurunan omzet diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-SIG-005 @UF-SIG-002 @positive @R1 @P0
  Scenario: mengakui sinyal usaha yang telah ditinjau
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik mengakui sinyal usaha yang telah ditinjau
    Then status, alasan, aktor, dan waktu tinjau tercatat

  @BDD-SIG-006 @UF-SIG-002 @negative @boundary @recovery @R1 @P0
  Scenario: sinyal sudah ditutup atau versi bukti berubah
    Given pemilik mencoba mengakui sinyal usaha yang telah ditinjau
    And sinyal sudah ditutup atau versi bukti berubah
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
