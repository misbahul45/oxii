@FG-32
Feature: memeriksa baris impor SKU

  @BDD-SYN-001 @UF-SYN-001 @positive @e2e @R1 @P0
  Scenario: memeriksa baris impor SKU
    Given operator memiliki izin dan prasyarat yang valid
    When operator memeriksa baris impor SKU
    Then pratinjau memisahkan konflik sebelum penerapan

  @BDD-SYN-002 @UF-SYN-001 @negative @boundary @R1 @P0
  Scenario: kolom SKU hilang
    Given operator mencoba memeriksa baris impor SKU
    And kolom SKU hilang
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-SYN-003 @UF-SYN-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given operator tidak berwenang untuk objek atau tenant yang diminta
    When operator memeriksa baris impor SKU
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-SYN-004 @UF-SYN-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi memeriksa baris impor SKU diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-SYN-005 @UF-SYN-001 @concurrency @idempotency @R1 @P0
  Scenario: dua permintaan bersamaan
    Given dua aktor mengubah versi atau sumber yang sama
    When kedua permintaan diproses bersamaan
    Then satu SKU aktif dibuat dan baris lain dilaporkan sebagai konflik duplikat

  @BDD-SYN-006 @UF-SYN-002 @positive @R1 @P0
  Scenario: mengonfirmasi impor sebagian setelah pratinjau
    Given operator memiliki izin dan prasyarat yang valid
    When operator mengonfirmasi impor sebagian setelah pratinjau
    Then baris valid diterapkan dan baris gagal tetap tersedia untuk diperbaiki

  @BDD-SYN-007 @UF-SYN-002 @negative @boundary @recovery @R1 @P0
  Scenario: pemetaan berubah setelah pratinjau atau ada konflik duplikat
    Given operator mencoba mengonfirmasi impor sebagian setelah pratinjau
    And pemetaan berubah setelah pratinjau atau ada konflik duplikat
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
