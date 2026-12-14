import os
import re
import difflib
import pandas as pd

# Langkah 3: terapkan perubahan UU 1/2026 ke korpus dasar.
# Teks baru diambil dari OCR Vision (butir_vision.csv). Struktur dan kata yang
# hilang karena OCR dicocokkan dengan teks lama dan OCR bawaan PDF (butir_pdf.csv).
# Hasil antara: data/interim/korpus_uu2026.csv, amandemen_uu2026.csv, ulasan_uu2026.txt

korpus = pd.read_csv("data/interim/korpus_dasar.csv")
vision = pd.read_csv("data/interim/butir_vision.csv")
pdf = pd.read_csv("data/interim/butir_pdf.csv")
lama = dict(zip(korpus["pasal_no"], korpus["isi_bersih"]))

# Kesalahan baca yang sudah dicek langsung pada gambar halaman PDF resmi.
# Format: nomor pasal, teks salah, teks benar.
PERBAIKAN_MANUAL = {
    # OCR UU 1/2026 melewatkan huruf "g." dan "j.", membaca "i." dan "l." sebagai "1.". Daftar ini tidak diubah
    # oleh UU 1/2026, jadi huruf dikembalikan sesuai teks UU 1/2023 yang sudah diperiksa.
    120: [
        ("\npengumuman putusan pengadilan;", "\ng. pengumuman putusan pengadilan;"),
        ("\n1. pelarangan permanen", "\ni. pelarangan permanen"),
        ("; dan 1. pembubaran Korporasi.", "; dan\nl. pembubaran Korporasi."),
    ],
}


def perbaiki_pola(teks):
    # kesalahan OCR yang polanya jelas
    teks = re.sub(r"(\w)-[ ]+(\w)", r"\1-\2", teks)
    teks = re.sub(r"/[ ]+(\w)", r"/\1", teks)
    teks = re.sub(r"\(([lI])\)", "(1)", teks)
    teks = re.sub(r"\bl(\d)l\b", r"(\1)", teks)
    teks = re.sub(r"\((\d)1(?=[A-Za-z])", r"(\1) ", teks)
    teks = re.sub(r"\((\d)1(?=[ ,.;])", r"(\1)", teks)
    teks = re.sub(r"(?<!\w)[lI](?=\d)", "1", teks)
    teks = re.sub(r"(?<=\d)[lI](?!\w)", "1", teks)
    teks = re.sub(r"(?<=\d)O", "0", teks)
    teks = re.sub(r"O(?=\d)", "0", teks)
    teks = re.sub(r"(?<!\w)[lI] \(satu\)", "1 (satu)", teks)
    teks = re.sub(r"(?<!\w)[lI](?=/\d)", "1", teks)
    teks = re.sub(r"(?<=[A-Za-z]{3})1\b", "i", teks)
    teks = re.sub(r"\bIl\b", "II", teks)
    return teks


def kunci(token):
    # bentuk pembanding: huruf kecil tanpa tanda baca di ujung
    return re.sub(r"[^\w/()-]", "", token.lower())


def ada_urutan(blok, kumpulan):
    # apakah urutan kata blok ada berurutan di kumpulan kata
    n = len(blok)
    if n == 0:
        return True
    for i in range(len(kumpulan) - n + 1):
        if kumpulan[i:i + n] == blok:
            return True
    return False


# Kosakata dari teks lama, dipakai untuk menilai kata hasil OCR
KOSAKATA = set()
for teks in list(korpus["isi_bersih"]) + list(korpus["penjelasan"].fillna("")):
    KOSAKATA.update(re.findall(r"[a-z]+", teks.lower()))


def inti(token):
    return "".join(re.findall(r"[a-z]+", token.lower()))


def kata_sah(token):
    return inti(token) in KOSAKATA and len(inti(token)) >= 3


def gabung_ocr(t_vis, awal, t_pdf_asli, awal_pdf):
    # gabungkan dua hasil OCR dari teks baru yang sama
    a = [kunci(x) for x in t_vis]
    b = [kunci(x) for x in t_pdf_asli]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    hasil = []
    flag = []
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op in ("equal", "delete"):
            hasil.extend(t_vis[a1:a2])
            flag.extend(awal[a1:a2])
        elif op == "insert":
            for y, fy in zip(t_pdf_asli[b1:b2], awal_pdf[b1:b2]):
                if kata_sah(y) or fy:
                    hasil.append(y)
                    flag.append(fy)
        else:
            if all(kata_sah(x) or not inti(x) for x in t_vis[a1:a2]) or not all(kata_sah(y) for y in t_pdf_asli[b1:b2]):
                hasil.extend(t_vis[a1:a2])
                flag.extend(awal[a1:a2])
            else:
                hasil.extend(t_pdf_asli[b1:b2])
                flag.extend(awal_pdf[b1:b2])
    # buang angka sampah dari tepi halaman
    bersih = [(x, f) for x, f in zip(hasil, flag) if not re.match(r"^\d{5,}$", x)]
    return [x for x, f in bersih], [f for x, f in bersih]


def terapkan(teks_lama, teks_vision, teks_pdf):
    pasangan = re.findall(r"(\S+)(\s*)", teks_lama)
    t_lama = [p[0] for p in pasangan]
    sep_lama = [p[1] for p in pasangan]
    t_vis = []
    awal_ayat = []   # True jika kata itu pembuka ayat bernomor
    for para in perbaiki_pola(teks_vision).split("\n\n"):
        kata = re.findall(r"\S+", para)
        for j, x in enumerate(kata):
            t_vis.append(x)
            awal_ayat.append(j == 0 and re.match(r"^\(\d+\)$", x) is not None)
    t_pdf_asli = []
    awal_pdf = []
    for para in perbaiki_pola(teks_pdf).split("\n\n"):
        kata = re.findall(r"\S+", para)
        for j, x in enumerate(kata):
            t_pdf_asli.append(x)
            awal_pdf.append(j == 0 and re.match(r"^\(\d+\)$", x) is not None)
    t_vis, awal_ayat = gabung_ocr(t_vis, awal_ayat, t_pdf_asli, awal_pdf)
    t_pdf = [kunci(x) for x in t_pdf_asli]
    token_pdf = set(t_pdf_asli)

    sm = difflib.SequenceMatcher(None, [kunci(x) for x in t_lama], [kunci(x) for x in t_vis], autojunk=False)
    hasil = []   # pasangan (token, pemisah)
    beda = []
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op == "equal":
            panjang = b2 - b1
            for urut_ke, (x, i, j) in enumerate(zip(t_vis[b1:b2], range(a1, a2), range(b1, b2))):
                dekat_perubahan = urut_ke < 3 or urut_ke >= panjang - 3
                huruf_sama = re.sub(r"\W", "", x) == re.sub(r"\W", "", t_lama[i])
                if re.match(r"^[a-zA-Z]\.$", x):
                    x = t_lama[i]
                elif huruf_sama and (not dekat_perubahan or x not in token_pdf):
                    # tanda baca OCR kurang andal, ikuti teks lama kecuali dekat bagian yang berubah
                    x = t_lama[i]
                hasil.append((x, sep_lama[i], awal_ayat[j]))
        elif op == "delete":
            blok = [kunci(x) for x in t_lama[a1:a2]]
            # kata baru dipulihkan hanya jika kata di sekitarnya juga cocok urutannya
            konteks = blok
            if a1 > 0:
                konteks = [kunci(t_lama[a1 - 1])] + konteks
            if a2 < len(t_lama):
                konteks = konteks + [kunci(t_lama[a2])]
            posisi = int(b1 / max(len(t_vis), 1) * len(t_pdf))
            if ada_urutan(konteks, t_pdf[max(0, posisi - 30):posisi + 30]):
                for i in range(a1, a2):
                    hasil.append((t_lama[i], sep_lama[i], False))
                beda.append(("dipulihkan dari OCR PDF", " ".join(t_lama[a1:a2]), ""))
            else:
                beda.append(("buang", " ".join(t_lama[a1:a2]), ""))
        else:
            blok_lama = [kunci(x) for x in t_lama[a1:a2]] if op == "replace" else []
            mirip = False
            ada_angka = any(re.search(r"\d", x) or re.match(r"^[IVX]+\W*$", x) for x in t_lama[a1:a2])
            if op == "replace" and (a2 - a1) == (b2 - b1) and not ada_angka:
                mirip = all(difflib.SequenceMatcher(None, x, kunci(y)).ratio() >= 0.75
                            for x, y in zip(blok_lama, t_vis[b1:b2]))
            if mirip and ada_urutan(blok_lama, t_pdf):
                # beda kecil saja, kata lama dipertahankan
                for i in range(a1, a2):
                    hasil.append((t_lama[i], sep_lama[i], False))
                beda.append(("kata lama dipertahankan", " ".join(t_lama[a1:a2]), " ".join(t_vis[b1:b2])))
            else:
                for x, j in zip(t_vis[b1:b2], range(b1, b2)):
                    hasil.append((x, " ", awal_ayat[j]))
                beda.append(("ganti" if op == "replace" else "tambah", " ".join(t_lama[a1:a2]), " ".join(t_vis[b1:b2])))

    # susun teks: ayat bernomor membuka paragraf baru, butir huruf membuka baris baru
    teks = ""
    for idx, (x, sep, pembuka) in enumerate(hasil):
        if idx == 0:
            teks = x
            continue
        sebelum, sep_sebelum, _ = hasil[idx - 1]
        butir = re.match(r"^[a-z]{1,2}\.$", x) and sebelum.lower() != "huruf" and \
            re.search(r"(:|;|\batau|\bdan|dan/atau)$", sebelum)
        if pembuka:
            jarak = "\n\n"
        elif butir:
            jarak = "\n"
        elif "\n" in sep_sebelum and re.search(r"[,.;:]$", sebelum):
            jarak = "\n\n" if "\n\n" in sep_sebelum else "\n"
        else:
            jarak = " "
        teks += jarak + x
    return teks.strip(), beda


def cari_pasal(judul):
    return re.findall(r"Pasa[l1]\s?(\d+[A-Z]?)", judul.replace("O", "0"))


baris_amandemen = []
ulasan = []
korpus_baru = korpus.copy()
korpus_baru["status"] = "berlaku"
korpus_baru["perubahan"] = ""
korpus_baru["isi_final"] = korpus_baru["isi_bersih"]

for k in range(55):
    v = vision.iloc[k]
    e = pdf.iloc[k]
    n = int(v["butir"])
    sumber = "UU 1/2026 Pasal VII butir %d" % n
    pasal = cari_pasal(v["judul"]) if pd.isna(v["pasal_isi"]) else [str(v["pasal_isi"])]
    pasal_teks = pasal[0] if v["jenis"] in ("penjelasan", "hapus pasal") else pasal[-1]

    if v["jenis"] == "ubah" and int(re.match(r"\d+", pasal_teks).group(0)) == 622:
        baris_amandemen.append({
            "butir": n, "pasal": "Pasal 622", "jenis": "ubah (tidak diterapkan)",
            "ringkasan": "Daftar undang-undang yang dicabut, tidak dipakai untuk tanya jawab",
            "teks_sebelum": "", "teks_sesudah": "", "sumber": sumber,
        })
        ulasan.append("=== Butir %d, Pasal 622 dilewati (daftar UU yang dicabut)" % n)
    elif v["jenis"] == "ubah":
        no = int(re.match(r"\d+", pasal_teks).group(0))
        final, beda = terapkan(lama[no], str(v["paragraf"]), str(e["paragraf"]))
        for salah, benar in PERBAIKAN_MANUAL.get(no, []):
            assert salah in final, (no, salah)
            final = final.replace(salah, benar)
        idx = korpus_baru.index[korpus_baru["pasal_no"] == no][0]
        korpus_baru.loc[idx, "isi_final"] = final
        korpus_baru.loc[idx, "perubahan"] = sumber
        baris_amandemen.append({
            "butir": n, "pasal": "Pasal " + pasal_teks, "jenis": "ubah",
            "ringkasan": v["judul"][:200], "teks_sebelum": lama[no], "teks_sesudah": final,
            "sumber": sumber,
        })
        ulasan.append("=== Butir %d, Pasal %s (ubah)\nJudul: %s" % (n, pasal_teks, v["judul"][:160]))
        for jenis_beda, x, y in beda:
            ulasan.append("  %s | lama: %s | baru: %s" % (jenis_beda, x[:200], y[:200]))
        ulasan.append("  TEKS AKHIR: " + final.replace("\n", " / "))
    elif v["jenis"] == "sisip pasal":
        final = str(v["paragraf"])
        baris_baru = {
            "pasal_no": 599, "pasal": "Pasal " + pasal_teks, "isi": final, "penjelasan": "",
            "isi_bersih": final, "dipakai": "ya", "status": "berlaku",
            "perubahan": sumber, "isi_final": final,
        }
        korpus_baru = pd.concat([korpus_baru, pd.DataFrame([baris_baru])], ignore_index=True)
        baris_amandemen.append({
            "butir": n, "pasal": "Pasal " + pasal_teks, "jenis": "sisip pasal",
            "ringkasan": v["judul"][:200], "teks_sebelum": "", "teks_sesudah": final, "sumber": sumber,
        })
        ulasan.append("=== Butir %d, Pasal %s disisipkan\n  TEKS AKHIR: %s" % (n, pasal_teks, final.replace("\n", " / ")))
    elif v["jenis"] == "hapus pasal":
        no = int(pasal_teks)
        idx = korpus_baru.index[korpus_baru["pasal_no"] == no][0]
        korpus_baru.loc[idx, "status"] = "dihapus"
        korpus_baru.loc[idx, "perubahan"] = sumber
        baris_amandemen.append({
            "butir": n, "pasal": "Pasal " + pasal_teks, "jenis": "hapus pasal",
            "ringkasan": v["judul"][:200], "teks_sebelum": lama[no], "teks_sesudah": "Dihapus.",
            "sumber": sumber,
        })
        ulasan.append("=== Butir %d, Pasal %s dihapus" % (n, pasal_teks))
    else:
        baris_amandemen.append({
            "butir": n, "pasal": "Pasal " + pasal_teks, "jenis": "penjelasan",
            "ringkasan": v["judul"][:200], "teks_sebelum": "", "teks_sesudah": "", "sumber": sumber,
        })
        ulasan.append("=== Butir %d, hanya penjelasan Pasal %s" % (n, pasal_teks))

os.makedirs("data/interim", exist_ok=True)
pd.DataFrame(baris_amandemen).to_csv("data/interim/amandemen_uu2026.csv", index=False)
korpus_baru.to_csv("data/interim/korpus_uu2026.csv", index=False)
open("data/interim/ulasan_uu2026.txt", "w", encoding="utf-8").write("\n".join(ulasan))
print("butir diproses:", len(baris_amandemen))
print("baris korpus:", len(korpus_baru))
