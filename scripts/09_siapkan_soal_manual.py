import json
import random
import pandas as pd

# Langkah 9: siapkan lembar kerja untuk soal uji yang ditulis tangan oleh anggota kelompok.
# Pasal diambil dari pasal yang ditahan (hanya ada di test.jsonl), jadi tidak bocor ke data latih.
# Hasil: data/qa/soal_manual.csv (kolom pertanyaan dan jawaban_acuan diisi anggota kelompok)

random.seed(7)
JUMLAH = 100
PENULIS = ["Azigha", "Lilia", "Mutiara"]

import os
if os.path.exists("data/qa/soal_manual.csv"):
    print("data/qa/soal_manual.csv sudah berisi soal yang diisi, skrip ini tidak dijalankan lagi")
    raise SystemExit(0)

korpus = pd.read_csv("data/processed/korpus_kuhp.csv")
label = pd.read_csv("data/processed/label_pasal.csv").fillna("")
bab_per_no = dict(zip(label["no"], label["bab"]))

tahan = set()
for baris in open("data/qa/test.jsonl", encoding="utf-8"):
    d = json.loads(baris)
    if d["meta"]["jenis"] in ("bunyi_pasal", "bunyi_ayat", "ancaman", "definisi", "letak_pasal"):
        tahan.add(d["meta"]["pasal"])

kandidat = korpus[korpus["pasal"].isin(tahan) & (korpus["isi"].str.len() <= 1500)].copy()
kandidat["nomor"] = kandidat["pasal"].str.extract(r"(\d+)").astype(int)
kandidat["bab"] = kandidat["nomor"].map(bab_per_no)
kandidat = kandidat.sample(frac=1, random_state=7).head(JUMLAH)
# urut per bab supaya tiap orang mendapat campuran topik, lalu bagi bergantian
kandidat = kandidat.sort_values(["bab", "nomor"]).reset_index(drop=True)
kandidat["penulis"] = [PENULIS[i % 3] for i in range(len(kandidat))]
kandidat = kandidat.sort_values(["penulis", "nomor"])

hasil = pd.DataFrame({
    "penulis": kandidat["penulis"],
    "pasal": kandidat["pasal"],
    "bab": kandidat["bab"].str.capitalize(),
    "isi_pasal": kandidat["isi"],
    "pertanyaan": "",
    "jawaban_acuan": "",
    "diperiksa_oleh": "",
})
hasil.to_csv("data/qa/soal_manual.csv", index=False, encoding="utf-8-sig")
print(len(hasil), "pasal")
print(hasil["penulis"].value_counts().to_string())
