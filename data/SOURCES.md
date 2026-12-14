# Sumber data

Hash dihitung dengan `shasum -a 256 namafile`.

## Daftar sumber

File disimpan lokal di `data/raw/` dengan nama pada kolom File. PDF tidak ikut di-commit.

| Sumber | File | URL | SHA-256 | Tanggal unduh | Cadangan (Drive) |
|---|---|---|---|---|---|
| UU 1/2023 (KUHP) | uu-1-2023.pdf | https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023 | 975fc86cfa63204ee21810cb7a99918c3a16b5fd47e58dadd9562c5ff3f1dfa0 | 2026-12-14 | menyusul |
| UU 1/2026 (Penyesuaian Pidana) | uu-1-2026.pdf | https://peraturan.bpk.go.id/Details/337869/uu-no-1-tahun-2026 | 30093fb70627df6a22327bb58a959502634d4efc110cd931291dd135b6eef389 | 2026-12-14 | menyusul |
| Putusan MK 27/PUU-XXIV/2026 (Pasal 237 huruf c) | mk-27-PUU-XXIV-2026.pdf | https://peraturan.bpk.go.id/DownloadUjiMateri/248/putusan_mkri_27_PUU-XXIV_2026.pdf | dee96f68333c4be5dbde41f6e65828c453814503e60f87161e14224215a8508a | 2026-12-14 | menyusul |
| Putusan MK 275/PUU-XXIII/2025 (Pasal 220 ayat 1) | mk-275-PUU-XXIII-2025.pdf | https://peraturan.bpk.go.id/DownloadUjiMateri/249/putusan_mkri_275_PUU-XXIII_2025.pdf | 5cac5f186c1148bc04c1bcb9548253536064bb6dd754cd89f26f8bcdfbd7cd77 | 2026-12-14 | menyusul |
| Putusan MK 282/PUU-XXIII/2025 (Pasal 240 dan 241) | mk-282-PUU-XXIII-2025.pdf | https://www.mkri.id/public/content/persidangan/putusan/putusan_mkri_14867_1787904875.pdf | d904c03d2dab64bdf03f0bdb126b2b09f748e8c4c00bbb4aa9601a511ea7608d | 2026-12-14 | menyusul |
| Putusan MK 50/PUU-XXIV/2026 (tidak dapat diterima, tidak mengubah pasal) | mk-50-PUU-XXIV-2026.pdf | https://s.mkri.id/public/content/persidangan/putusan/putusan_mkri_13989_1773626761.pdf | a8de40dc2fc78b2f964135b6200c3cd061960c26ffbfc95eda768aa22125d9e6 | 2026-12-14 | menyusul |
| Dataset KUHP ronnieaban (CC-BY-4.0) | hukum_pidana_ronnieaban.csv | https://huggingface.co/datasets/ronnieaban/kuhp-2023 | 8f81591a359e070ca51d2fdcc189b0741e33d30bb3deddb087e90d2d944d7f1e | 2026-12-14 | tidak perlu |

Catatan: situs MK (mkri.id) menolak unduhan otomatis tanpa header browser, jadi file putusan 282 paling mudah diunduh lewat browser biasa.

## Kenapa ada CSV dari ronnieaban

PDF resmi UU 1/2023 adalah hasil pindai dengan teks OCR sehingga hasil ekstraksinya banyak salah ketik, misalnya nomor ayat yang terbaca "l2l" dan kata yang rusak. Teks seperti itu tidak layak langsung dipakai untuk data latih dan pencarian pasal.

Karena itu teks dasar diambil dari dataset ronnieaban di Hugging Face, yang sudah berbentuk tabel dengan satu baris per pasal (624 baris, kolom id, pasal, isi, penjelasan). Dataset itu hanya dipakai sebagai bahan teks yang bersih. Kebenarannya tidak diasumsikan, tetapi dicocokkan dengan PDF resmi di atas:

- Urutan Pasal 1 sampai 624 lengkap, tanpa pasal hilang atau ganda.
- Rata-rata 93 persen potongan teks cocok dengan PDF resmi. Enam pasal yang kecocokannya rendah (Pasal 79, 145, 151, 176, 183, 185) disebabkan kesalahan OCR pada PDF atau definisi yang pendek, bukan kesalahan dataset.
- Dataset ini hanya memuat teks asli UU 1/2023. Perubahan UU 1/2026 dan putusan MK tidak ada di dalamnya, sehingga ditambahkan sendiri di `processed/amandemen.csv`.
- Temuan lain, misalnya ayat Pasal 3 yang tidak bernomor, dicatat di `processed/catatan_koreksi.csv`.

Hasil akhirnya adalah `processed/korpus_kuhp.csv`, dengan kolom `sumber` yang menunjukkan asal tiap baris.
