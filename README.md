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
eval/           skrip dan hasil evaluasi
notebook.ipynb  notebook utama (menyusul)
```

Penjelasan tiap file data ada di [data/README.md](data/README.md).

## Status

- [x] Repo dibuat
- [ ] Korpus pasal KUHP
- [ ] Penerapan perubahan UU 1/2026 dan putusan MK
- [ ] Data tanya jawab
- [ ] Fine-tuning dan kurva loss
- [ ] Ekspor GGUF dan Ollama
- [ ] Antarmuka Gradio dan RAG
- [ ] Evaluasi
- [ ] Laporan tutorial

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

Model hasil fine-tune dibuat dari file GGUF. File ini tidak ada di repo karena ukurannya 2,5 GB (tautan unduhan menyusul). File GGUF juga dibuat oleh bagian 10 di `notebook.ipynb`. Letakkan `Qwen3-4B-Instruct-2507.Q4_K_M.gguf` sejajar dengan `app/Modelfile`, lalu jalankan dari folder `app`:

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

Menyusul.

## Sumber data

Daftar sumber dan hash file ada di [data/SOURCES.md](data/SOURCES.md).
