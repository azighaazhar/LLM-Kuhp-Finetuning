# Data

Penjelasan isi folder data.

## SOURCES.md

Catatan sumber data: URL resmi, hash SHA-256, tanggal unduh, dan tautan cadangan. File PDF tidak di-commit, cukup diunduh ulang dari URL lalu dicocokkan dengan hash.

## processed/

| File | Isi | Jumlah baris |
|---|---|---|
| korpus_uu2023.csv | UU 1/2023 setelah koreksi dataset sumber dan sebelum perubahan UU 1/2026. Bandingkan dengan `raw/hukum_pidana_ronnieaban.csv` untuk melihat hasil koreksi | 624 |
| korpus_kuhp.csv | Teks pasal KUHP yang berlaku setelah UU 1/2026 dan putusan MK, satu baris per pasal, dengan kolom status, sumber perubahan, dan catatan (pasal panjang dipecah per ayat saat pembuatan data tanya jawab dan indeks RAG) | 625 |
| label_pasal.csv | Letak tiap pasal dalam buku, bab, bagian, dan paragraf, diambil dari judul di PDF resmi | 624 |
| amandemen.csv | Perubahan dari UU 1/2026 (55 butir Pasal VII) dan putusan MK, dengan teks sebelum dan sesudah | 59 |
| catatan_koreksi.csv | Koreksi pada dataset sumber terhadap PDF resmi UU 1/2023, dengan kolom pasal, sebelum, sesudah, alasan | 96 |

## qa/

| File | Isi | Jumlah baris |
|---|---|---|
| train.jsonl | Data latih | 1798 |
| val.jsonl | Data validasi | 155 |
| test.jsonl | Data uji, memuat pasal yang tidak ada di train, ditambah 100 soal manual (jenis `manual`, id `te-m-xxxx`) | 513 |
| soal_manual.csv | 100 soal uji yang ditulis tangan anggota kelompok, tiap soal diperiksa anggota lain. Pasalnya dari pasal yang ditahan. Gabungan tiga berkas di `soal_manual/` (`scripts/09` menyiapkan lembar kosong, `scripts/10` menggabungkan) | 100 |
| soal_manual/ | Tiga berkas asli per anggota, masukan untuk `scripts/10` | 33 sampai 34 baris |

Format tiap baris:

```json
{"id": "tr-0001",
 "messages": [
  {"role": "system", "content": "..."},
  {"role": "user", "content": "..."},
  {"role": "assistant", "content": "..."}],
 "meta": {"jenis": "bunyi_pasal", "pasal": "Pasal 12"}}
```

Kolom `meta` hanya untuk analisis dan dibuang saat pelatihan.

Jenis soal: bunyi pasal, bunyi ayat, ancaman pidana, nilai denda per kategori, definisi istilah, letak pasal dalam bab, cakupan bab dan bagian, perubahan UU 1/2026, status pasal (dihapus atau terkena putusan MK), pertanyaan di luar cakupan, dan pasal yang tidak ada.

Sekitar 20% pasal ditahan: soal tentang pasal itu hanya ada di `test.jsonl`. Pasal yang berubah karena UU 1/2026 atau putusan MK tidak ditahan. Dibuat oleh `scripts/08_buat_qa.py` dengan seed tetap, jadi hasilnya sama bila dijalankan ulang. Isi jawaban di korpus dicocokkan ulang dengan teks pasal saat dibuat (skrip berhenti bila tidak cocok).

Data latih dibuat dalam dua tahap. Percobaan 1 (1614 latih dan 139 validasi) hanya memuat 38 contoh penolakan (20 pasal yang tidak ada dan 18 pertanyaan di luar cakupan). Hasil evaluasinya menunjukkan model fine-tune menjawab "Pasal 660 berbunyi ..." untuk pasal yang tidak ada. Percobaan 2 menambah 200 contoh penolakan di akhir `scripts/08_buat_qa.py` (130 pasal yang tidak ada, nomor 625 sampai 999 di luar nomor yang dipakai di test, dan 70 pertanyaan di luar cakupan dari topik lama dan baru), sehingga contoh penolakan menjadi sekitar 12% data latih. Bagian tambahan memakai pengacak sendiri, jadi `test.jsonl` tidak berubah dan soal evaluasi kedua percobaan sama persis.

## ocr/

Teks hasil OCR Apple Vision per halaman PDF resmi (satu file per halaman). Folder `_vision` tanpa koreksi bahasa, `_vision_koreksi` dengan koreksi bahasa. Dipakai oleh `scripts/02`, `04`, dan `06`, jadi pemeriksaan bisa diulang tanpa menjalankan OCR.

## interim/

Hasil antara saat pengolahan. Folder ini diabaikan git dan bisa dibuat ulang dari skrip.

## Alur pengolahan

1. Ambil teks pasal dari sumber, periksa urutan pasal, duplikat, dan teks kosong.
2. Buang pasal peralihan yang tidak relevan untuk tanya jawab, pecah pasal panjang per ayat.
3. Terapkan perubahan UU 1/2026 dan putusan MK, catat tiap koreksi di `catatan_koreksi.csv`.
4. Beri label buku, bab, dan bagian pada tiap pasal (`scripts/07_label_pasal.py`).
5. Susun pertanyaan dan jawaban dari templat, lalu cocokkan kutipan pasal dengan korpus (`scripts/08_buat_qa.py`).
6. Periksa sampel 100 soal data latih secara manual, tambahkan 100 soal uji tulisan tangan anggota kelompok yang diperiksa silang (`scripts/10_gabung_soal_manual.py`, dijalankan setelah skrip 08).

## Cara teks diperiksa

Tahapan data: `raw/hukum_pidana_ronnieaban.csv` (mentah), lalu `processed/korpus_uu2023.csv` (setelah koreksi), lalu `processed/korpus_kuhp.csv` (setelah UU 1/2026 dan putusan MK).

Urutan menjalankan dari klon bersih, dari folder utama repo:

```bash
pip install -r requirements.txt
# unduh data/raw/uu-1-2023.pdf dan data/raw/uu-1-2026.pdf dari URL di SOURCES.md, cocokkan hash-nya
python scripts/01_korpus_dasar.py
python scripts/02_parse_uu2026.py
python scripts/03_terapkan_uu2026.py
python scripts/04_cek_uu2026.py
python scripts/05_korpus_final.py
python scripts/06_cek_uu2023.py
python scripts/07_label_pasal.py
python scripts/08_buat_qa.py
python scripts/10_gabung_soal_manual.py
```

Hasilnya sama persis dengan berkas yang sudah ada di repo. Hasil OCR sudah disimpan di `ocr/`, jadi `02b_ekstrak_gambar.py` dan `02a_ocr_halaman.swift` hanya perlu dijalankan kalau ingin mengulang OCR dari PDF (butuh macOS, argumen `koreksi` untuk versi dengan koreksi bahasa). `scripts/09` hanya menyiapkan lembar soal kosong dan tidak perlu dijalankan lagi.

PDF resmi berupa hasil pindai, dan teks bawaan PDF memuat banyak salah baca. Karena itu tiap halaman dibaca ulang dengan OCR Apple Vision (`scripts/02a_ocr_halaman.swift`, hanya jalan di macOS), sekali tanpa dan sekali dengan koreksi bahasa. Dengan teks bawaan PDF jumlahnya tiga bacaan per halaman.

- UU 1/2023: `scripts/06_cek_uu2023.py` membandingkan tiap pasal dengan tiga bacaan PDF (dua OCR dan teks bawaan PDF). Yang dicari: kata yang tidak didukung bacaan mana pun, ayat atau kalimat yang hilang, angka kategori denda yang berbeda, dan huruf kapital istilah yang berbeda. Dijalankan dengan argumen `mentah`, skrip ini menemukan 94 pasal bermasalah pada dataset ronnieaban. Setelah koreksi tersisa 55 temuan, semuanya sudah dicek pada gambar halaman dan ternyata salah baca OCR (bukan kesalahan korpus). Temuan yang benar diperbaiki di `scripts/01_korpus_dasar.py`.
- UU 1/2026: `scripts/02_parse_uu2026.py` dan `scripts/03_terapkan_uu2026.py` membaca 55 butir perubahan dan menerapkannya pada teks UU 1/2023. `scripts/04_cek_uu2026.py` membandingkan hasilnya dengan tiga bacaan OCR.
- Putusan MK 27/PUU-XXIV/2026, 275/PUU-XXIII/2025, dan 282/PUU-XXIII/2025 diterapkan di `scripts/05_korpus_final.py` sesuai amar putusan.

Temuan utama pada dataset sumber: isi Pasal 91 sampai 99 bergeser dan tergabung, beberapa ayat hilang (Pasal 30, 212, 250 sampai 252, 278, 338, 340, 520), nomor ayat hilang di 43 pasal (19 pasal pada pemeriksaan awal dan 24 pasal di Pasal 528 sampai 607 yang ayatnya hanya dipisah satu baris baru), ancaman pidana dipindah ke akhir kalimat di 8 pasal, dan 7 angka kategori denda salah. Semuanya tercatat di `processed/catatan_koreksi.csv`. Dari teks UU 1/2026 ditemukan satu kesalahan baca OCR pada label daftar Pasal 120 (huruf g dan j hilang, i dan l terbaca sebagai angka 1), dikoreksi di `PERBAIKAN_MANUAL` pada `scripts/03_terapkan_uu2026.py`.

Batas pemeriksaan: kata yang terlewat oleh ketiga bacaan sekaligus tidak akan terdeteksi, dan gambar halaman hanya dicek untuk pasal yang ditandai selisih. Teks penjelasan pasal dari dataset sumber tidak diverifikasi dan tidak dipakai untuk tanya jawab. Putusan MK 202/PUU-XXIV/2026 dan 23/PUU-XXIV/2026 belum diterapkan.

## Lisensi sumber

Dataset KUHP dari ronnieaban (CC-BY-4.0) dipakai sebagai dasar teks UU 1/2023 dan diverifikasi terhadap dokumen resmi. Atribusi lengkap ada di `SOURCES.md`.
