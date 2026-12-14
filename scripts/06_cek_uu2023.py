import os
import re
import sys
import difflib
import collections
import pandas as pd
from pypdf import PdfReader

# Langkah 6: bandingkan teks tiap pasal UU 1/2023 di dataset dengan tiga bacaan PDF resmi:
#   1. OCR Apple Vision tanpa koreksi bahasa   (data/ocr/uu-1-2023_vision)
#   2. OCR Apple Vision dengan koreksi bahasa  (data/ocr/uu-1-2023_vision_koreksi)
#   3. teks bawaan PDF                          (data/raw/uu-1-2023.pdf, dilewati jika PDF tidak ada)
#
# Pemakaian:
#   python scripts/06_cek_uu2023.py           memeriksa data/interim/korpus_dasar.csv (setelah koreksi)
#   python scripts/06_cek_uu2023.py mentah    memeriksa CSV mentah ronnieaban (menghasilkan temuan awal)
#
# Hasil: data/interim/hasil_cek_uu2023.csv, satu baris per pasal yang punya temuan.
# Temuan hanyalah petunjuk, tiap temuan masih harus dicek pada gambar halaman PDF.

MENTAH = len(sys.argv) > 1 and sys.argv[1] == "mentah"
FOLDER_OCR = ["data/ocr/uu-1-2023_vision", "data/ocr/uu-1-2023_vision_koreksi"]
PDF = "data/raw/uu-1-2023.pdf"

if MENTAH:
    korpus = pd.read_csv("data/raw/hukum_pidana_ronnieaban.csv")
    korpus["pasal_no"] = korpus["id"]
    korpus["teks"] = korpus["isi"].str.replace("\r\n", "\n")
else:
    korpus = pd.read_csv("data/interim/korpus_dasar.csv")
    korpus["teks"] = korpus["isi_bersih"]


def bersihkan_baris(teks):
    # buang kop halaman, nomor halaman, dan catchword "Pasal 93 ..." di akhir halaman
    hasil = []
    for b in teks.replace("ı", "i").split("\n"):
        b = b.strip()
        if b == "" or b in ("PRESIDEN", "REPUBLIK INDONESIA") or re.match(r"^SK No", b):
            continue
        if re.match(r"^[-_]\s?\d+\s?[-_]$", b) or re.search(r"(\. ?){3}$", b):
            continue
        hasil.append(b)

    # buang judul bab, bagian, dan paragraf beserta baris judulnya
    bersih = []
    lewati = 0
    for b in hasil:
        if re.match(r"^(BAB|BUKU|Bagian|Paragraf|Paragrat|BAВ)\b", b):
            lewati = 2
            continue
        if lewati > 0 and not re.match(r"^(Pasal|\()", b) and len(b) < 90 and not b.endswith((".", ";", ":", ",")):
            lewati -= 1
            continue
        lewati = 0
        bersih.append(b)
    return bersih


def bagi_per_pasal(baris):
    # judul pasal yang gagal terbaca dilewati, isinya ikut pasal sebelumnya
    blok = {}
    sekarang = None
    harapan = 1
    for b in baris:
        m = re.match(r"^Pasal\s?(\d+)$", b)
        if m and harapan <= int(m.group(1)) <= harapan + 3:
            sekarang = int(m.group(1))
            blok[sekarang] = []
            harapan = sekarang + 1
            continue
        if sekarang is not None:
            blok[sekarang].append(b)
    return {no: " ".join(isi) for no, isi in blok.items()}


def baca_folder(folder):
    teks = ""
    for nama in sorted(os.listdir(folder)):
        if nama.endswith(".txt"):
            teks += open(folder + "/" + nama, encoding="utf-8").read() + "\n"
    return bagi_per_pasal(bersihkan_baris(teks))


def baca_pdf(path):
    teks = ""
    for halaman in PdfReader(path).pages[:229]:
        teks += (halaman.extract_text() or "") + "\n"
    return bagi_per_pasal(bersihkan_baris(teks))


sumber = [baca_folder(f) for f in FOLDER_OCR]
if os.path.exists(PDF):
    sumber.append(baca_pdf(PDF))
else:
    print("PDF tidak ditemukan, hanya memakai dua bacaan OCR")
print("jumlah bacaan:", len(sumber))


def kata(t):
    return re.findall(r"\w+", t)


def pola_angka(t):
    # angka bertanda kurung seperti "6 (enam)" dan nomor kategori denda
    t = re.sub(r"\bIl\b", "II", t)
    t = re.sub(r"\bVill\b", "VIII", t)
    kategori = [x.upper() for x in re.findall(r"kategori\s+([IVXivx]+)\b", t)]
    angka = [a + " " + b.strip() for a, b in re.findall(r"(\d+)\s*\(([a-z ]+)\)", t)]
    return kategori, angka


kosakata = set(w.lower() for w in kata(" ".join(korpus["teks"])))
LEWATI = (146, 622)   # 146: judul hilang di OCR, 622: daftar undang-undang yang dicabut

hasil = []
for _, baris in korpus.iterrows():
    no = int(baris["pasal_no"])
    if no in LEWATI:
        continue
    k_asli = kata(baris["teks"])
    k = [x.lower() for x in k_asli]
    temuan = {"pasal_no": no, "kata_tak_didukung": "", "teks_ocr_tambahan": "", "selisih_angka": "", "selisih_kapital": ""}

    # A. kata di dataset yang tidak cocok dengan satu pun bacaan
    didukung = []
    for s in sumber:
        o = [x.lower() for x in kata(s.get(no, ""))]
        sm = difflib.SequenceMatcher(None, k, o, autojunk=False)
        ok = set()
        for a, b, ukuran in sm.get_matching_blocks():
            ok.update(range(a, a + ukuran))
        didukung.append(ok)
    tidak = []
    for i in range(len(k)):
        if all(i not in ok for ok in didukung) and len(k[i]) > 1 and not k[i].isdigit():
            tidak.append(k_asli[i])
    temuan["kata_tak_didukung"] = " ".join(tidak)

    # B. teks OCR yang tidak ada di dataset (ayat atau kalimat yang hilang), dipakai bacaan pertama
    o_asli = kata(sumber[0].get(no, ""))
    o = [x.lower() for x in o_asli]
    sm = difflib.SequenceMatcher(None, k, o, autojunk=False)
    tambahan = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op in ("insert", "replace") and j2 - j1 >= 4:
            tambahan.append(" ".join(o_asli[j1:j2])[:150])
        elif op in ("insert", "replace") and j2 - j1 < 4:
            if all(w in kosakata and len(w) > 2 and not w.isdigit() for w in o[j1:j2]):
                tambahan.append(" ".join(o_asli[max(0, j1 - 2):j2 + 1]))
    temuan["teks_ocr_tambahan"] = " | ".join(tambahan)

    # C. angka kategori denda dan angka bertanda kurung yang berbeda dari dua bacaan OCR
    pk = pola_angka(baris["teks"])
    beda = []
    po = [pola_angka(s.get(no, "")) for s in sumber[:2]]
    for urutan, nama in ((0, "kategori"), (1, "angka")):
        if pk[urutan] != po[0][urutan] and pk[urutan] != po[1][urutan]:
            beda.append("%s dataset=%s ocr=%s" % (nama, pk[urutan], po[0][urutan]))
    temuan["selisih_angka"] = "; ".join(beda)

    # D. perbedaan huruf kapital pada kata yang sama (istilah yang didefinisikan seperti Bulan, Hari, Tindak Pidana)
    suara = collections.defaultdict(list)
    for s in sumber:
        oa = kata(s.get(no, ""))
        sm = difflib.SequenceMatcher(None, k, [x.lower() for x in oa], autojunk=False)
        for a, b, ukuran in sm.get_matching_blocks():
            for i in range(ukuran):
                if k_asli[a + i] != oa[b + i] and len(k_asli[a + i]) > 2:
                    suara[a + i].append(oa[b + i])
    kapital = []
    for i, v in suara.items():
        if len(v) >= 2 and len(set(v)) == 1:
            kapital.append("%s>%s" % (k_asli[i], v[0]))
    temuan["selisih_kapital"] = " ".join(kapital)

    if any(temuan[x] != "" for x in ("kata_tak_didukung", "teks_ocr_tambahan", "selisih_angka", "selisih_kapital")):
        hasil.append(temuan)

tabel = pd.DataFrame(hasil)
os.makedirs("data/interim", exist_ok=True)
tabel.to_csv("data/interim/hasil_cek_uu2023.csv", index=False)
print("pasal diperiksa:", len(korpus) - len(LEWATI))
print("pasal dengan temuan:", len(tabel))
for kolom in ("kata_tak_didukung", "teks_ocr_tambahan", "selisih_angka", "selisih_kapital"):
    print(kolom, ":", int((tabel[kolom] != "").sum()), "pasal")
print("Hasil lengkap di data/interim/hasil_cek_uu2023.csv")
