import os
import re
import pandas as pd
from pypdf import PdfReader

# Langkah 2: baca butir perubahan Pasal VII dari UU 1/2026 memakai dua hasil OCR.
#   a. teks OCR bawaan PDF resmi (dibaca dengan pypdf)
#   b. OCR ulang dari gambar halaman memakai Apple Vision (scripts/02a_ocr_halaman.swift)
# Dua hasil dipakai agar kata yang hilang di salah satunya bisa ditemukan di yang lain.
# Hasil antara: data/interim/butir_pdf.csv dan data/interim/butir_vision.csv

PDF = "data/raw/uu-1-2026.pdf"

if not os.path.exists(PDF):
    raise SystemExit("File %s belum ada. Unduh dari URL di data/SOURCES.md lalu cocokkan hash SHA-256-nya." % PDF)
os.makedirs("data/interim", exist_ok=True)
FOLDER_VISION = "data/ocr/uu-1-2026_vision"


def angka(s):
    s = s.replace("O", "0").replace("o", "0").replace("l", "1").replace("I", "1")
    s = s.replace("t", "1").replace("a", "4")
    return s


def ambil_baris_pdf():
    reader = PdfReader(PDF)
    teks = ""
    for halaman in reader.pages:
        teks += (halaman.extract_text() or "") + "\n"
    return teks.split("\n")


def ambil_baris_vision():
    teks = ""
    for nama in sorted(os.listdir(FOLDER_VISION)):
        if nama.endswith(".txt"):
            teks += open(FOLDER_VISION + "/" + nama, encoding="utf-8").read().replace("\u0131", "i") + "\n"
            teks = re.sub(r"[\u0400-\u04ff]+ ?", "", teks)
    return teks.split("\n")


def potong_pasal_vii(baris):
    mulai = [i for i, b in enumerate(baris) if b.strip() == "Pasal VII"][0]
    akhir = len(baris)
    for i in range(mulai, len(baris)):
        if baris[i].strip().startswith("BAB IV") or baris[i].strip() == "Pasal VIII":
            akhir = i
            break
    return baris[mulai + 1:akhir]


def buang_derau(baris):
    bersih = []
    i = 0
    while i < len(baris):
        b = baris[i].strip()
        if re.match(r"^SK No", b):
            j = i + 1
            while j < len(baris) and j <= i + 6:
                if re.match(r"^[-_]\s?\S{1,3}\s?[-_]$", baris[j].strip()):
                    break
                j += 1
            i = j + 1 if j <= i + 6 and j < len(baris) else i + 1
            continue
        if b in ("PRESIDEN", "REPUBLIK INDONESIA") or re.match(r"^[-_]\s?\d+\s?[-_]$", b):
            i += 1
            continue
        if re.search(r"(\. ?){3}$", b) or re.search(r"\.\.\.$", b) or b == "":
            i += 1
            continue
        bersih.append(b)
        i += 1
    return bersih


def pola_ayat(b):
    return re.match(r"^[\(\[l1I|]\s?([0-9lIOoa]{1,3})\s?[\)\]l1I|]\s?(.*)$", b)


def butir_huruf(b):
    return re.match(r"^([a-z]{1,2}|\d+)\.\s", b)


def susun(isi_baris):
    paragraf = []
    for b in isi_baris:
        m = pola_ayat(b)
        if m and not butir_huruf(b):
            paragraf.append("(%s) %s" % (angka(m.group(1)), m.group(2)))
        elif butir_huruf(b):
            paragraf.append(b)
        elif len(paragraf) == 0:
            paragraf.append(b)
        else:
            if paragraf[-1].endswith("-"):
                paragraf[-1] = paragraf[-1] + b
            else:
                paragraf[-1] = paragraf[-1] + " " + b
    return paragraf


def parse(baris, nama):
    bersih = buang_derau(potong_pasal_vii(baris))
    awal = []
    harapan = 1
    for i, b in enumerate(bersih):
        m = re.match(r"^([0-9lIOo]{1,2})\.\s?(Ketentuan|Ketenluan|Penjelasan|Di\.? antara|Pasa[l1])", b)
        if m and angka(m.group(1)) == str(harapan):
            awal.append(i)
            harapan += 1
    print(nama, "butir ditemukan:", len(awal))
    assert len(awal) == 55

    tabel = []
    for k, a in enumerate(awal):
        b = awal[k + 1] if k + 1 < len(awal) else len(bersih)
        judul = []
        isi = []
        pasal = None
        for baris_blok in bersih[a:b]:
            m = re.match(r"^Pasa[l1I]\s?([0-9lIOo]{1,3}[A-Z]?)$", baris_blok)
            if pasal is None and m:
                x = m.group(1)
                pasal = x[:-1] and angka(x[:-1]) + x[-1] if x[-1].isalpha() and x[-1] not in "OlIo" else angka(x)
                continue
            if pasal is None:
                judul.append(baris_blok)
            else:
                isi.append(baris_blok)
        j = " ".join(judul)
        jenis = "ubah"
        if pasal is None and "dihapus" in j:
            jenis = "hapus pasal"
        if "Penjelasan" in j[:25]:
            jenis = "penjelasan"
        if "disisipkan" in j:
            jenis = "sisip pasal"
        tabel.append({
            "butir": k + 1, "judul": j, "pasal_isi": pasal, "jenis": jenis,
            "paragraf": "\n\n".join(susun(isi)),
        })
    return pd.DataFrame(tabel)


if __name__ == "__main__":
    pdf = parse(ambil_baris_pdf(), "pdf")
    pdf.to_csv("data/interim/butir_pdf.csv", index=False)
    vis = parse(ambil_baris_vision(), "vision")
    vis.to_csv("data/interim/butir_vision.csv", index=False)
    print(vis[["butir", "pasal_isi", "jenis"]].to_string())
