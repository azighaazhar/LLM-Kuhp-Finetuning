import json
import re
import pandas as pd

# Langkah 10: gabungkan soal uji tulisan tangan anggota kelompok ke data/qa.
# Masukan: tiga file di data/qa/soal_manual/ (satu per anggota, pasalnya dari pasal yang ditahan)
# Keluaran: data/qa/soal_manual.csv (gabungan) dan tambahan baris jenis "manual" di data/qa/test.jsonl
# Aman dijalankan berulang, baris manual lama di test.jsonl dibuang dulu. Jalankan setelah skrip 08.

BERKAS = {
    "soal_azigha.csv": ("Azigha", "Lilia Gita"),
    "soal_lilia_gita.csv": ("Lilia", "Mutiara"),
    "soal_mutiara_syaikha.csv": ("Mutiara", "Azigha"),
}
SISTEM_BARIS = None

korpus = pd.read_csv("data/processed/korpus_kuhp.csv", dtype=str).fillna("")
isi_pasal = dict(zip(korpus["pasal"], korpus["isi"]))

tabel = []
masalah = []
for nama, (penulis, pemeriksa) in BERKAS.items():
    d = pd.read_csv("data/qa/soal_manual/" + nama, dtype=str).fillna("")
    for i, r in d.iterrows():
        kode = "%s baris %d (%s)" % (nama, i + 1, r["pasal"])
        if r["penulis"] != penulis:
            masalah.append(kode + ": penulis tidak sesuai")
        if r["diperiksa_oleh"].strip() != pemeriksa:
            masalah.append(kode + ": pemeriksa harus %s, tertulis '%s'" % (pemeriksa, r["diperiksa_oleh"]))
        if r["pertanyaan"].strip() == "" or r["jawaban_acuan"].strip() == "":
            masalah.append(kode + ": pertanyaan atau jawaban kosong")
        nomor = r["pasal"].split()[1]
        if not re.search(r"Pasal " + nomor + r"\b", r["jawaban_acuan"]):
            masalah.append(kode + ": jawaban tidak menyebut nomor pasal")
        if r["pasal"] not in isi_pasal:
            masalah.append(kode + ": pasal tidak ada di korpus")
        tabel.append({
            "penulis": penulis,
            "pasal": r["pasal"],
            "bab": r["bab"],
            "isi_pasal": isi_pasal.get(r["pasal"], ""),
            "pertanyaan": r["pertanyaan"].strip(),
            "jawaban_acuan": r["jawaban_acuan"].strip(),
            "diperiksa_oleh": pemeriksa,
        })

tabel = pd.DataFrame(tabel)
if tabel["pasal"].duplicated().any():
    masalah.append("ada pasal ganda: %s" % tabel[tabel["pasal"].duplicated()]["pasal"].tolist())
if len(tabel) != 100:
    masalah.append("jumlah soal %d, seharusnya 100" % len(tabel))

# pasal manual tidak boleh ada di data latih
latih = set()
for nama in ("train", "val"):
    for baris in open("data/qa/%s.jsonl" % nama, encoding="utf-8"):
        d = json.loads(baris)
        if d["meta"]["jenis"] in ("bunyi_pasal", "bunyi_ayat", "ancaman", "definisi", "letak_pasal"):
            latih.add(d["meta"]["pasal"])
bocor = sorted(set(tabel["pasal"]) & latih)
if bocor:
    masalah.append("pasal manual juga ada di data latih: %s" % bocor)

if masalah:
    print("TIDAK DIGABUNG, ada %d masalah:" % len(masalah))
    for m in masalah:
        print(" -", m)
    raise SystemExit(1)

tabel.to_csv("data/qa/soal_manual.csv", index=False, encoding="utf-8")

# sistem prompt sama dengan data lain
test = [json.loads(b) for b in open("data/qa/test.jsonl", encoding="utf-8")]
test = [d for d in test if d["meta"]["jenis"] != "manual"]
sistem = test[0]["messages"][0]["content"]
for i, r in tabel.iterrows():
    test.append({
        "id": "te-m-%04d" % (i + 1),
        "messages": [
            {"role": "system", "content": sistem},
            {"role": "user", "content": r["pertanyaan"]},
            {"role": "assistant", "content": r["jawaban_acuan"]},
        ],
        "meta": {"jenis": "manual", "pasal": r["pasal"], "penulis": r["penulis"]},
    })
with open("data/qa/test.jsonl", "w", encoding="utf-8") as f:
    for d in test:
        f.write(json.dumps(d, ensure_ascii=False) + "\n")

print("digabung:", len(tabel), "soal manual, total test.jsonl:", len(test))
