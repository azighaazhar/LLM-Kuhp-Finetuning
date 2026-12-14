import re
import sys
import importlib
import pandas as pd

# Pemeriksaan silang: bandingkan kata pada teks akhir dengan tiga hasil OCR
# (bawaan PDF, Vision, Vision dengan koreksi bahasa).
# Kata yang hanya ada di salah satu pihak ditampilkan untuk diperiksa manual.

sys.path.append("scripts")
parser = importlib.import_module("02_parse_uu2026")
parser.FOLDER_VISION = "data/ocr/uu-1-2026_vision_koreksi"
vision2 = parser.parse(parser.ambil_baris_vision(), "vision2")

korpus = pd.read_csv("data/interim/korpus_uu2026.csv")
vision = pd.read_csv("data/interim/butir_vision.csv")
pdf = pd.read_csv("data/interim/butir_pdf.csv")


def kata(teks):
    return re.findall(r"[a-z0-9]+", str(teks).lower())


for k in range(55):
    v = vision.iloc[k]
    if v["jenis"] != "ubah":
        continue
    no = int(re.match(r"\d+", str(v["pasal_isi"])).group(0))
    if no == 622:
        continue
    akhir = set(kata(korpus.loc[korpus["pasal_no"] == no, "isi_final"].iloc[0]))
    semua = set(kata(v["paragraf"])) | set(kata(pdf.iloc[k]["paragraf"])) | set(kata(vision2.iloc[k]["paragraf"]))
    hanya_akhir = sorted(akhir - semua)
    for nama, sumber in (("vision", v["paragraf"]), ("vision2", vision2.iloc[k]["paragraf"])):
        hanya_ocr = sorted(set(kata(sumber)) - akhir)
        if hanya_ocr:
            print("Pasal %d | hanya di OCR %s: %s" % (no, nama, hanya_ocr))
    if hanya_akhir:
        print("Pasal %d | hanya di teks akhir: %s" % (no, hanya_akhir))


# Pemeriksaan urutan: kata pada teks akhir yang tidak cocok posisinya
# dengan ketiga hasil OCR sekaligus ditampilkan beserta kalimat sekitarnya.
import difflib


def urut(teks):
    return re.findall(r"[a-z0-9/]+", str(teks).lower())


print("--- pemeriksaan urutan kata")
for k in range(55):
    v = vision.iloc[k]
    if v["jenis"] != "ubah":
        continue
    no = int(re.match(r"\d+", str(v["pasal_isi"])).group(0))
    if no == 622:
        continue
    akhir = urut(korpus.loc[korpus["pasal_no"] == no, "isi_final"].iloc[0])
    buruk = None
    for sumber in (v["paragraf"], pdf.iloc[k]["paragraf"], vision2.iloc[k]["paragraf"]):
        sm = difflib.SequenceMatcher(None, akhir, urut(sumber), autojunk=False)
        salah = set()
        for op, a1, a2, b1, b2 in sm.get_opcodes():
            if op in ("replace", "delete"):
                salah.update(range(a1, a2))
        buruk = salah if buruk is None else buruk & salah
    if buruk:
        letak = sorted(buruk)
        print("Pasal %d | kata mencurigakan: %s" % (no, [" ".join(akhir[max(0, i - 2):i + 3]) for i in letak][:8]))
