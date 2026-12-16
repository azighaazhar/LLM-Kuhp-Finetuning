# Evaluasi

Berkas di folder ini adalah keluaran satu kali run penuh `notebook.ipynb` di Google Colab (GPU T4). Cara tiap angka dihitung ada di bagian 5 notebook (Evaluasi).

## Isi folder

| Berkas | Isi |
|---|---|
| `hasil_evaluasi.csv` | 800 baris: 200 soal dikali 4 konfigurasi, lengkap dengan jawaban model dan nilai tiap soal |
| `ringkasan_evaluasi.csv` | Rata-rata tiap metrik per konfigurasi |
| `ringkasan_per_kelompok.csv` | Rata-rata per kelompok soal (manual dan otomatis) |
| `ringkasan_per_jenis.csv` | Rata-rata `isi_tercakup` per jenis soal |
| `log_pelatihan.csv` | Loss latih dan loss validasi per langkah pelatihan |
| `info_pelatihan.json` | Pengaturan dan ukuran pelatihan (GPU, LoRA, epoch, waktu, memori) |

Kurva loss ada di [../docs/img/kurva_loss.png](../docs/img/kurva_loss.png).

## Soal evaluasi

Dua ratus soal dari `data/qa/test.jsonl`, dipilih dengan seed tetap:

- 100 soal manual (`kelompok = manual`, id `te-m-xxxx`), ditulis tangan oleh anggota kelompok dengan bahasa sehari-hari.
- 100 soal otomatis (`kelompok = otomatis`), dibuat dari templat oleh `scripts/08_buat_qa.py`, maksimal 10 per jenis soal.

Dari 200 soal itu, 18 soal harus ditolak (10 di luar cakupan dan 8 pasal yang tidak ada) dan 182 soal bisa dijawab dari korpus.

## Konfigurasi

| Nama | Model | RAG |
|---|---|---|
| `dasar` | Qwen3-4B-Instruct-2507 asli | tidak |
| `dasar_rag` | Qwen3-4B-Instruct-2507 asli | ya |
| `finetune` | Hasil fine-tune QLoRA | tidak |
| `finetune_rag` | Hasil fine-tune QLoRA | ya |

System prompt, panjang jawaban maksimum (800 token), dan pengambilan jawaban (greedy) sama untuk keempatnya. Pada konfigurasi RAG, tiga pasal teratas dimasukkan ke pertanyaan.

## Arti kolom nilai

| Kolom | Arti |
|---|---|
| `pasal_benar` | 1 bila jawaban menyebut nomor pasal acuan, 0 bila tidak. Hanya untuk soal yang punya pasal acuan |
| `angka_benar` | Bagian angka kunci pada jawaban acuan (tahun, kategori denda, nomor) yang muncul di jawaban model. Hanya untuk soal yang bisa dijawab |
| `isi_tercakup` | Bagian kata pada jawaban acuan yang muncul di jawaban model. Hanya untuk soal yang bisa dijawab, dan condong ke jawaban panjang |
| `menolak_benar` | Pada soal yang harus ditolak: 1 bila model menolak. Kosong pada soal lain |
| `menolak_keliru` | Pada soal yang bisa dijawab: 1 bila model menolak. Kosong pada soal lain. Makin kecil makin baik |
| `pasal_karangan` | 1 bila jawaban menyebut nomor pasal yang tidak ada di korpus dan tidak disebut di pertanyaan |
| `pasal_terambil` | Pasal yang diambil pencarian RAG (kosong tanpa RAG) |
| `rag_kena` | 1 bila pasal acuan ikut terambil oleh pencarian RAG. Hanya pada konfigurasi RAG dan soal yang punya pasal acuan |

Penolakan dinilai dari 250 karakter pertama jawaban, dengan daftar kata penolakan (misalnya "tidak ada", "di luar", dan "tidak dapat") yang tertulis di notebook.

## Catatan membaca angka

- Selisih `menolak_benar` berasal dari 18 soal, jadi satu soal berarti 5,6 poin persen.
- `isi_tercakup` tidak menilai kebenaran isi. Jawaban yang panjang dan menyebut banyak kata acuan bisa mendapat nilai tinggi walaupun ada bagian yang keliru.
- Jawaban dihasilkan dengan decoding greedy, jadi menjalankan ulang pada model dan data yang sama pada dasarnya memberi jawaban yang sama.
