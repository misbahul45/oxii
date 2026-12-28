@FG-26
Feature: menerbitkan revisi panduan retur

  @BDD-KNO-001 @UF-KNO-001 @positive @e2e @R1 @P0
  Scenario: menerbitkan revisi panduan retur
    Given editor memiliki izin dan prasyarat yang valid
    When editor menerbitkan revisi panduan retur
    Then pencarian mengutip versi yang diterbitkan

  @BDD-KNO-002 @UF-KNO-001 @negative @boundary @R1 @P0
  Scenario: dokumen sumber kosong
    Given editor mencoba menerbitkan revisi panduan retur
    And dokumen sumber kosong
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-KNO-003 @UF-KNO-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given editor tidak berwenang untuk objek atau tenant yang diminta
    When editor menerbitkan revisi panduan retur
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-KNO-004 @UF-KNO-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menerbitkan revisi panduan retur diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-KNO-005 @UF-KNO-002 @positive @R1 @P0
  Scenario: mengarsipkan versi pengetahuan yang usang
    Given editor memiliki izin dan prasyarat yang valid
    When editor mengarsipkan versi pengetahuan yang usang
    Then versi lama tidak dipakai pada pencarian baru dan tetap dapat diaudit

  @BDD-KNO-006 @UF-KNO-002 @negative @boundary @recovery @R1 @P0
  Scenario: dokumen tidak memiliki versi aktif lain
    Given editor mencoba mengarsipkan versi pengetahuan yang usang
    And dokumen tidak memiliki versi aktif lain
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
