# LLM-Kuhp-Finetuning

Proyek 2 mata kuliah CAK4KBB3 (Local LLM), Telkom University, kelompok 6.

Proyek ini membuat asisten tanya jawab pasal KUHP yang berjalan lokal. Model bahasa kecil di-fine-tune dengan QLoRA, lalu dipasangkan dengan pencarian pasal (RAG) supaya jawabannya mengikuti teks KUHP yang berlaku, termasuk perubahan dari UU 1/2026 dan putusan Mahkamah Konstitusi. Hasilnya dijalankan lewat Ollama dan antarmuka Gradio.

## Anggota

| NIM | Nama |
|---|---|
| 103012300143 | Muhammad Azigha Azhar |
| 103012300181 | Lilia Gita Savitri |
| 103012300460 | Mutiara Syaikha Husnaa |

## Rencana singkat

1. Menyusun korpus pasal KUHP (UU 1/2023) lalu menerapkan perubahan dari UU 1/2026 dan putusan MK.
2. Membuat data tanya jawab dalam format JSONL, dibersihkan dan dibagi menjadi train, val, dan test.
3. Fine-tuning QLoRA dengan Unsloth di Google Colab.
4. Ekspor model ke GGUF dan jalankan dengan Ollama.
5. Antarmuka Gradio dengan RAG (ChromaDB).
6. Evaluasi empat konfigurasi: model dasar, model dasar + RAG, hasil fine-tuning, hasil fine-tuning + RAG.

## Struktur folder

```text
data/
  SOURCES.md    sumber resmi, hash file, dan cadangan (PDF tidak ikut di-commit)
  processed/    korpus dan catatan perubahan pasal
  qa/           train.jsonl, val.jsonl, test.jsonl
scripts/        skrip pengolahan data (dijalankan berurutan)
app/            kode RAG, antarmuka Gradio, Modelfile Ollama
docs/img/       tangkapan layar dan grafik loss
eval/           hasil evaluasi dan log pelatihan (penjelasan di eval/README.md)
notebook.ipynb  notebook pelatihan dan evaluasi, dijalankan di Google Colab (GPU T4)
```

Penjelasan tiap file data ada di [data/README.md](data/README.md).

## Status

- [x] Repo dibuat
- [x] Korpus pasal KUHP
- [x] Penerapan perubahan UU 1/2026 dan putusan MK
- [x] Data tanya jawab
- [x] Fine-tuning dan kurva loss
- [x] Ekspor GGUF dan Ollama
- [x] Antarmuka Gradio dan RAG
- [x] Evaluasi
- [ ] Laporan tugas besar

## Cara menjalankan

Bagian ini untuk menjalankan aplikasi demo di komputer sendiri. Pelatihan model ada di `notebook.ipynb` (dijalankan di Google Colab dengan GPU T4). Aplikasi diuji di macOS dengan Python 3.14.

### 1. Pasang Ollama

Unduh dari https://ollama.com/download lalu buka aplikasinya sekali. Cek dengan:

```bash
ollama --version
```

### 2. Siapkan dua model

Aplikasi membandingkan dua model dengan ukuran dan kuantisasi yang sama.

Model dasar diunduh langsung dari Ollama (sekitar 2,5 GB):

```bash
ollama pull qwen3:4b-instruct-2507-q4_K_M
```

Model hasil fine-tune dibuat dari file GGUF. File ini tidak ada di repo karena ukurannya 2,5 GB. Unduh dari folder Google Drive berikut, yang berisi file `.gguf` dan `Modelfile`: https://drive.google.com/drive/folders/1NqtLP8ZV4MBSPOdKwhHlWAfktUzBZUY4. File GGUF juga dibuat oleh bagian 10 di `notebook.ipynb`. Letakkan `Qwen3-4B-Instruct-2507.Q4_K_M.gguf` sejajar dengan `app/Modelfile`, lalu jalankan dari folder `app`:

```bash
cd app
ollama create kuhp-ft -f Modelfile
cd ..
```

Cek bahwa kedua model sudah terdaftar:

```bash
ollama list
```

### 3. Pasang paket Python

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r app/requirements.txt
```

### 4. Jalankan aplikasi

```bash
python app/app.py
```

Buka http://127.0.0.1:7860, isi nama, lalu ajukan pertanyaan. Kotak centang RAG mengatur apakah teks pasal diambil dan disisipkan ke pertanyaan.

Catatan:

- Saat pertama dijalankan, model embedding `intfloat/multilingual-e5-small` (sekitar 470 MB) diunduh dan indeks pasal dibuat di `app/chroma_db`. Proses ini hanya terjadi sekali.
- Jawaban pertama lebih lama karena Ollama memuat model ke memori.
- Setiap pertanyaan dijawab sendiri. Riwayat chat hanya tampilan dan tidak dikirim ke model.

### Jika ada masalah

| Gejala | Penyebab dan perbaikan |
|---|---|
| Error koneksi ke `localhost:11434` | Ollama belum berjalan. Buka aplikasi Ollama. |
| Error `model not found` | Model belum dibuat atau diunduh. Jalankan `ollama list` dan ulangi langkah 2. |
| `ollama create` tidak menemukan file | File `.gguf` harus berada di folder yang sama dengan `Modelfile`. |
| Port 7860 terpakai | Hentikan aplikasi yang lain, atau ubah `server_port` di `demo.launch` pada `app/app.py`. |

## Hasil

Semua angka di bawah berasal dari satu kali run penuh `notebook.ipynb` di Google Colab (output tiap sel tersimpan di notebook). Berkas mentahnya ada di [eval/](eval/).

### Pelatihan

| Pengaturan | Nilai |
|---|---|
| Model dasar | Qwen3-4B-Instruct-2507 |
| Metode | QLoRA dengan Unsloth, 4-bit |
| LoRA | rank 32, alpha 32, dropout 0 (66.060.288 parameter terlatih, 1,6157%) |
| Data | 1798 contoh latih, 155 contoh validasi |
| Pelatihan | 3 epoch, 681 langkah, learning rate 2e-4, batch efektif 8 |
| GPU | Tesla T4, memori puncak 10,0 GB dari 14,6 GB |
| Waktu | 28,15 menit |
| Loss latih akhir (rata-rata) | 0,4224 |
| Loss validasi | 0,704 pada langkah 50 menjadi 0,395 pada langkah 650 |

![Kurva loss](docs/img/kurva_loss.png)

Loss validasi turun lalu mendatar. Ada satu kenaikan kecil di langkah 500 (0,4126 menjadi 0,4156) sebelum turun lagi. Loss latih di epoch ketiga lebih rendah daripada loss validasi, tanda overfitting ringan. Log lengkap ada di [eval/log_pelatihan.csv](eval/log_pelatihan.csv).

### Evaluasi

Dua ratus soal dari data uji: 100 soal ditulis tangan oleh anggota kelompok dan 100 soal dibuat dari templat. Empat konfigurasi dijalankan dengan pengaturan yang sama dan jawaban deterministik (greedy).

| Konfigurasi | pasal_benar | angka_benar | isi_tercakup | menolak_benar | menolak_keliru | pasal_karangan |
|---|---|---|---|---|---|---|
| Model dasar | 0,297 | 0,261 | 0,417 | 0,833 | 0,599 | 0,020 |
| Model dasar + RAG | 0,863 | 0,822 | 0,785 | 0,667 | 0,154 | 0,000 |
| Fine-tune | 0,297 | 0,253 | 0,429 | 1,000 | 0,192 | 0,010 |
| Fine-tune + RAG | 0,841 | 0,750 | 0,738 | 0,944 | 0,077 | 0,000 |

Pencarian pasal pada RAG mengambil pasal yang benar di 85,2% soal yang punya pasal acuan. Arti tiap kolom ada di [eval/README.md](eval/README.md).

Yang terlihat dari angka:

- RAG menaikkan ketepatan pasal dari sekitar 0,30 menjadi 0,84 sampai 0,86. Model sekecil ini tidak menghafal nomor dan isi pasal, jadi tanpa RAG jawabannya sering salah.
- Fine-tuning mengubah perilaku menolak. Untuk soal yang memang harus ditolak (pasal yang tidak ada dan di luar cakupan), model dasar + RAG menolak 0,667 dan fine-tune + RAG 0,944. Pada soal yang bisa dijawab, fine-tune + RAG salah menolak hanya 0,077 dibandingkan 0,154 pada model dasar + RAG.
- Fine-tune + RAG paling baik pada dua sisi penolakan sekaligus, sedangkan ketepatan pasalnya setara dengan model dasar + RAG.

Keterbatasan:

- Hanya 18 dari 200 soal yang harus ditolak (10 di luar cakupan dan 8 pasal tidak ada), jadi selisih pada `menolak_benar` berasal dari sampel kecil.
- `isi_tercakup` mengukur kata acuan yang muncul di jawaban, sehingga condong ke jawaban panjang. Fine-tune + RAG sedikit di bawah model dasar + RAG (0,738 dan 0,785) karena jawabannya lebih ringkas.
- Tanpa RAG, model sering menolak atau salah pada soal yang sebenarnya bisa dijawab (0,599 pada model dasar dan 0,192 pada fine-tune).
- Pencarian pasal memakai kemiripan makna. Kata sehari-hari yang tidak ada di undang-undang bisa membuat pasal yang relevan tidak terambil, misalnya "hoax" padahal pasalnya memakai "berita bohong".
- Aplikasi ini bukan nasihat hukum. Jawabannya perlu dicek ke sumber resmi.

## Sumber data

Daftar sumber dan hash file ada di [data/SOURCES.md](data/SOURCES.md).
