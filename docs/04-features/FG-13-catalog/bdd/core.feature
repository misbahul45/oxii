@FG-13
Feature: mendaftarkan SKU dan nama produk

  @BDD-PRD-001 @UF-PRD-001 @positive @e2e @R1 @P0
  Scenario: mendaftarkan SKU dan nama produk
    Given pengelola katalog memiliki izin dan prasyarat yang valid
    When pengelola katalog mendaftarkan SKU dan nama produk
    Then produk muncul tepat sekali saat dicari lewat SKU

  @BDD-PRD-002 @UF-PRD-001 @negative @boundary @R1 @P0
  Scenario: SKU sudah digunakan
    Given pengelola katalog mencoba mendaftarkan SKU dan nama produk
    And SKU sudah digunakan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-PRD-003 @UF-PRD-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pengelola katalog tidak berwenang untuk objek atau tenant yang diminta
    When pengelola katalog mendaftarkan SKU dan nama produk
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-PRD-004 @UF-PRD-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mendaftarkan SKU dan nama produk diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-PRD-005 @UF-PRD-002 @positive @R1 @P0
  Scenario: mengarsipkan produk tanpa menghapus riwayat
    Given pengelola katalog memiliki izin dan prasyarat yang valid
    When pengelola katalog mengarsipkan produk tanpa menghapus riwayat
    Then produk tidak tersedia untuk pesanan baru dan tetap ada di riwayat

  @BDD-PRD-006 @UF-PRD-002 @negative @boundary @recovery @R1 @P0
  Scenario: pesanan terbuka atau reservasi masih merujuk produk
    Given pengelola katalog mencoba mengarsipkan produk tanpa menghapus riwayat
    And pesanan terbuka atau reservasi masih merujuk produk
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
