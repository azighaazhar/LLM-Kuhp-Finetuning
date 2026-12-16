"""Pencarian pasal untuk RAG.

Cara kerjanya sama dengan sel retrieval di notebook.ipynb:
pasal yang disebut langsung di pertanyaan diambil lebih dulu,
sisanya dicari dari kemiripan makna memakai multilingual-e5-small.
Vektor pasal disimpan di ChromaDB (folder app/chroma_db).
"""
import re
from pathlib import Path

import chromadb
import pandas as pd
from sentence_transformers import SentenceTransformer

AKAR = Path(__file__).resolve().parent.parent
FOLDER_CHROMA = Path(__file__).resolve().parent / "chroma_db"
JUMLAH_TERAMBIL = 3
BATAS_KONTEKS = 2500  # karakter per pasal yang dimasukkan ke prompt


class Pencari:
    def __init__(self):
        korpus = pd.read_csv(AKAR / "data/processed/korpus_kuhp.csv", dtype=str).fillna("")
        label = pd.read_csv(AKAR / "data/processed/label_pasal.csv", dtype=str).fillna("")

        # letak pasal: kunci berupa nomor pasal (angka saja)
        letak = {}
        for _, b in label.iterrows():
            bagian = ["Buku " + b["buku"], "Bab " + b["bab"]]
            if b["bagian"] != "":
                bagian.append("Bagian " + b["bagian"])
            if b["paragraf"] != "":
                bagian.append("Paragraf " + b["paragraf"])
            letak[b["no"]] = ", ".join(bagian)

        self.dokumen = []
        self.nama_pasal = []
        self.indeks_pasal = {}
        for i, b in korpus.iterrows():
            angka = re.findall(r"\d+", b["pasal"])[0]
            teks = b["pasal"]
            if angka in letak:
                teks = teks + " (" + letak[angka] + ")"
            teks = teks + ". Status: " + b["status"] + "."
            if b["catatan"] != "":
                teks = teks + " Catatan: " + b["catatan"] + "."
            teks = teks + " " + b["isi"]
            self.dokumen.append(teks)
            self.nama_pasal.append(b["pasal"])
            self.indeks_pasal[b["pasal"]] = i

        self.pengembed = SentenceTransformer("intfloat/multilingual-e5-small", device="cpu")
        self.pengembed.max_seq_length = 512

        klien = chromadb.PersistentClient(path=str(FOLDER_CHROMA))
        self.koleksi = klien.get_or_create_collection("kuhp", metadata={"hnsw:space": "cosine"})
        if self.koleksi.count() != len(self.dokumen):
            klien.delete_collection("kuhp")
            self.koleksi = klien.create_collection("kuhp", metadata={"hnsw:space": "cosine"})
            vektor = self.pengembed.encode(["passage: " + d for d in self.dokumen],
                                           normalize_embeddings=True, batch_size=32,
                                           show_progress_bar=False)
            ids = [str(i) for i in range(len(self.dokumen))]
            for awal in range(0, len(ids), 200):
                self.koleksi.add(ids=ids[awal:awal + 200],
                                 embeddings=vektor[awal:awal + 200].tolist())

    def cari(self, pertanyaan, k=JUMLAH_TERAMBIL):
        hasil = []
        for nomor in re.findall(r"[Pp]asal (\d+[A-Z]?)", pertanyaan):
            nama = "Pasal " + nomor
            if nama in self.indeks_pasal and self.indeks_pasal[nama] not in hasil:
                hasil.append(self.indeks_pasal[nama])
        q = self.pengembed.encode(["query: " + pertanyaan], normalize_embeddings=True)[0]
        jawab = self.koleksi.query(query_embeddings=[q.tolist()], n_results=k + len(hasil))
        for id_teks in jawab["ids"][0]:
            if len(hasil) >= k:
                break
            if int(id_teks) not in hasil:
                hasil.append(int(id_teks))
        return hasil[:k]

    def buat_pesan(self, pertanyaan, urutan):
        potongan = [self.dokumen[i][:BATAS_KONTEKS] for i in urutan]
        return "Konteks dari korpus KUHP:\n\n" + "\n\n".join(potongan) + "\n\nPertanyaan: " + pertanyaan
