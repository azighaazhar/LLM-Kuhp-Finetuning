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

Menyusul.

## Hasil

Menyusul.

## Sumber data

Daftar sumber dan hash file ada di [data/SOURCES.md](data/SOURCES.md).
