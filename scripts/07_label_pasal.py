import os
import re
import pandas as pd

# Langkah 7: beri label buku, bab, bagian, dan paragraf pada tiap pasal.
# Judul diambil dari teks OCR UU 1/2023 (data/ocr/uu-1-2023_vision), karena PDF resmi memuat judul tersebut
# sedangkan dataset ronnieaban tidak.
# Hasil: data/processed/label_pasal.csv

FOLDER = "data/ocr/uu-1-2023_vision"

# OCR kadang membaca huruf Latin sebagai huruf Cyrillic yang mirip
HURUF_MIRIP = str.maketrans("АВЕКМНОРСТХаеорсх", "ABEKMHOPCTXaeopcx")

baris = []
for nama in sorted(os.listdir(FOLDER)):
    if not nama.endswith(".txt"):
        continue
    for b in open(FOLDER + "/" + nama, encoding="utf-8").read().replace("ı", "i").translate(HURUF_MIRIP).split("\n"):
        b = b.strip()
        if b == "" or b in ("PRESIDEN", "REPUBLIK INDONESIA") or re.match(r"^SK No", b):
            continue
        if re.match(r"^[-_]\s?\d+\s?[-_]$", b) or re.search(r"(\. ?){2,}$", b):
            continue
        baris.append(b)

# Kata penanda, termasuk salah baca OCR seperti BAВ dan Paragrat
penanda = re.compile(r"^(BUKU|BAB|Bagian|Paragra[fti]|Paragrai)\s+(.+)$")

judul = {"buku": "", "bab": "", "bagian": "", "paragraf": ""}
hasil = []
harapan = 1
i = 0
while i < len(baris):
    b = baris[i]
    m = re.match(r"^Pasal\s?(\d+)$", b)
    if m and harapan <= int(m.group(1)) <= harapan + 3:
        no = int(m.group(1))
        harapan = no + 1
        hasil.append({"no": no, **judul})
        i += 1
        continue
    p = penanda.match(b)
    if p and not re.match(r"^(Pasal|\()", b):
        jenis = p.group(1)
        sisa = p.group(2)
        # judul ada di baris berikutnya sampai bertemu Pasal, ayat, atau penanda lain
        j = i + 1
        teks_judul = []
        while j < len(baris) and not re.match(r"^(Pasal\s?\d+|\(\d+\)|BUKU|BAB\s|Bagian\s|Paragra[fti]\s)", baris[j]) and len(teks_judul) < 4:
            if (baris[j][:1].isupper() or (teks_judul and teks_judul[-1].endswith(","))) and not baris[j].endswith((".", ";", ":")):
                teks_judul.append(baris[j])
                j += 1
            else:
                break
        # nomor bab sering salah baca, jadi hanya judulnya yang disimpan
        isi_judul = sisa if jenis == "BUKU" else " ".join(teks_judul)
        if jenis == "BAB":
            judul["bab"] = isi_judul
            judul["bagian"] = ""
            judul["paragraf"] = ""
        elif jenis == "BUKU":
            judul["buku"] = sisa
            judul["bab"] = ""
            judul["bagian"] = ""
            judul["paragraf"] = ""
        elif jenis == "Bagian":
            judul["bagian"] = isi_judul
            judul["paragraf"] = ""
        else:
            judul["paragraf"] = isi_judul
        i = j
        continue
    i += 1

tabel = pd.DataFrame(hasil).drop_duplicates("no")
# pasal yang judulnya gagal terbaca di OCR memakai label pasal sebelumnya
tabel = tabel.set_index("no").reindex(range(1, 625)).ffill().reset_index()
tabel.to_csv("data/processed/label_pasal.csv", index=False)
print("pasal berlabel:", len(tabel))
print(tabel["bab"].nunique(), "bab,", tabel["bagian"].nunique(), "bagian")
