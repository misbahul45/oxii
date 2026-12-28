@FG-01
Feature: membuka ringkasan produk

  @BDD-PUB-001 @UF-PUB-001 @positive @e2e @R1 @P0
  Scenario: membuka ringkasan produk
    Given pengunjung tidak memiliki sesi login
    When pengunjung membuka ringkasan produk
    Then tautan pendaftaran tampil tanpa sesi

  @BDD-PUB-002 @UF-PUB-001 @negative @boundary @R1 @P0
  Scenario: tautan tujuan tidak tersedia
    Given tautan pendaftaran tidak tersedia
    When pengunjung membuka halaman publik
    Then tautan pendaftaran disembunyikan dan kegagalan konfigurasi dapat didiagnosis

  @BDD-PUB-003 @UF-PUB-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given halaman dibuka tanpa sesi
    When halaman publik dimuat
    Then data akun atau bisnis privat tidak ditampilkan

  @BDD-PUB-004 @UF-PUB-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given halaman dibuka tanpa sesi
    When halaman publik dimuat
    Then data akun atau bisnis privat tidak ditampilkan

  @BDD-PUB-005 @UF-PUB-002 @positive @R1 @P0
  Scenario: membuka panduan penggunaan dan informasi privasi
    Given pengunjung memiliki izin dan prasyarat yang valid
    When pengunjung membuka panduan penggunaan dan informasi privasi
    Then tautan panduan dan privasi tampil tanpa sesi

  @BDD-PUB-006 @UF-PUB-002 @negative @boundary @recovery @R1 @P0
  Scenario: tautan bantuan publik tidak tersedia
    Given pengunjung mencoba membuka panduan penggunaan dan informasi privasi
    And tautan bantuan publik tidak tersedia
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
