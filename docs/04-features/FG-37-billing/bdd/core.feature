@FG-37
Feature: memeriksa konsumsi kuota bulanan

  @BDD-BIL-001 @UF-BIL-001 @positive @e2e @R1 @P0
  Scenario: memeriksa konsumsi kuota bulanan
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik memeriksa konsumsi kuota bulanan
    Then sisa kuota memakai hak paket periode aktif

  @BDD-BIL-002 @UF-BIL-001 @negative @boundary @R1 @P0
  Scenario: periode langganan tumpang tindih
    Given pemilik mencoba memeriksa konsumsi kuota bulanan
    And periode langganan tumpang tindih
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-BIL-003 @UF-BIL-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik memeriksa konsumsi kuota bulanan
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-BIL-004 @UF-BIL-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi memeriksa konsumsi kuota bulanan diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-BIL-005 @UF-BIL-002 @positive @R1 @P0
  Scenario: menangani kuota paket yang telah tercapai
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik menangani kuota paket yang telah tercapai
    Then aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket

  @BDD-BIL-006 @UF-BIL-002 @negative @boundary @recovery @R1 @P0
  Scenario: meter periode atau hak paket tidak tersedia
    Given pemilik mencoba menangani kuota paket yang telah tercapai
    And meter periode atau hak paket tidak tersedia
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
