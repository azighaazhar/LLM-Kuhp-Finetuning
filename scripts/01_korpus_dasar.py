import os
import re
import pandas as pd

# Langkah 1: baca CSV mentah, perbaiki kesalahan terhadap PDF resmi, dan pulihkan nomor ayat yang hilang.
# Hasil: data/interim/korpus_dasar.csv dan data/processed/catatan_koreksi.csv

os.makedirs("data/interim", exist_ok=True)

df = pd.read_csv("data/raw/hukum_pidana_ronnieaban.csv")
df["pasal_no"] = df["pasal"].str.extract(r"(\d+)").astype(int)

# Pastikan urutan pasal 1 sampai 624 lengkap
assert df["pasal_no"].tolist() == list(range(1, 625))
assert df["isi"].notna().all()


def pecah_paragraf(teks):
    bagian = re.split(r"\n\s*\n", teks.strip())
    return [b.strip() for b in bagian if b.strip()]


def ganti_nomor(p, nomor):
    return re.sub(r"^\(\d+\)", "(%d)" % nomor, p)


def tanpa_nomor(p):
    return re.sub(r"^\(\d+\)\s*", "", p)


# Isi Pasal 91 sampai 99 di dataset sumber bergeser dari PDF resmi:
# baris 91 menggabungkan Pasal 91 dan 92, baris 92 sampai 96 berisi Pasal 93 sampai 97,
# baris 97 menggabungkan Pasal 98 dan 99, baris 98 dan 99 mengulang Pasal 100 dan 101.
# Kolom penjelasan di dataset sudah benar, jadi hanya kolom isi yang disusun ulang.
isi_mentah = df.set_index("pasal_no")["isi"].str.replace("\r\n", "\n").to_dict()
p91 = pecah_paragraf(isi_mentah[91])
p97 = pecah_paragraf(isi_mentah[97])
assert len(p91) == 4 and len(p97) == 5
isi_baru = {
    91: tanpa_nomor(p91[0]),
    92: "\n\n".join(ganti_nomor(p, i + 1) for i, p in enumerate(p91[1:])),
    93: isi_mentah[92],
    94: isi_mentah[93],
    95: isi_mentah[94],
    96: isi_mentah[95],
    97: isi_mentah[96],
    98: tanpa_nomor(p97[0]),
    99: "\n\n".join(ganti_nomor(p, i + 1) for i, p in enumerate(p97[1:])).replace("di muka umum", "Di Muka Umum"),
    100: isi_mentah[100],
    101: isi_mentah[101],
}
assert isi_mentah[98] == isi_mentah[100] and isi_mentah[99] == isi_mentah[101]
sebelum_geser = {n: isi_mentah[n] for n in isi_baru}
for n, teks_baru in isi_baru.items():
    df.loc[df["pasal_no"] == n, "isi"] = teks_baru

# Perbaikan lain terhadap PDF resmi UU 1/2023. Setiap perbaikan dicatat di catatan_koreksi.csv.
# Dasar pembandingan: dua kali OCR Apple Vision dan teks OCR bawaan PDF, lalu dicek pada gambar halaman.
df["isi"] = df["isi"].str.replace("\r\n", "\n")
log_perbaikan = []


def ambil(no):
    return df.loc[df["pasal_no"] == no, "isi"].iloc[0]


def simpan(no, teks_baru, alasan, sebelum=None, sesudah=None):
    lama = ambil(no)
    assert teks_baru != lama, no
    df.loc[df["pasal_no"] == no, "isi"] = teks_baru
    log_perbaikan.append({
        "pasal": no,
        "sebelum": (sebelum if sebelum else lama)[:80].replace("\n", " "),
        "sesudah": (sesudah if sesudah else teks_baru)[:80].replace("\n", " "),
        "alasan": alasan,
    })


def ganti(no, lama, baru, alasan, kali=1):
    teks = ambil(no)
    assert teks.count(lama) == kali, (no, lama, teks.count(lama))
    simpan(no, teks.replace(lama, baru), alasan, lama, baru)


def ganti_pertama(no, pola, baru, alasan):
    teks = ambil(no)
    hasil, jumlah = re.subn(pola, baru, teks, count=1)
    assert jumlah == 1, (no, pola)
    simpan(no, hasil, alasan)


def tambah_ayat(no, tambahan, alasan):
    teks = ambil(no)
    simpan(no, teks.rstrip() + "\n\n" + tambahan, alasan, "(tidak ada)", tambahan)


def pidana_di_depan(paragraf, tambahan=""):
    # Teks resmi membuka dengan "Dipidana ..., Setiap Orang yang:", dataset sumber memindahkannya ke akhir
    baris = paragraf.split("\n")
    penutup = baris.pop()
    assert penutup.startswith("dipidana "), penutup
    baris[-1] = baris[-1].rstrip(",") + "."
    ancaman = penutup[len("dipidana "):].rstrip(".")
    pembuka = re.match(r"^(\(\d\) )?(Setiap Orang yang)", baris[0])
    assert pembuka, baris[0]
    baris[0] = baris[0].replace(pembuka.group(0), (pembuka.group(1) or "") + "Dipidana " + tambahan + ancaman + ", " + pembuka.group(2), 1)
    return "\n".join(baris)


ALASAN_URUT = "Kalimat ancaman pidana dipindah ke akhir di dataset sumber, dikembalikan ke urutan PDF resmi UU 1/2023"
for no in (315, 333, 334, 336, 339):
    simpan(no, pidana_di_depan(ambil(no)), ALASAN_URUT)

p337 = pecah_paragraf(ambil(337))
p337[0] = pidana_di_depan(p337[0], "karena melakukan penganiayaan hewan ")
simpan(337, "\n\n".join(p337), ALASAN_URUT)

simpan(338, pidana_di_depan("(1) " + ambil(338)), ALASAN_URUT)
tambah_ayat(338, "(2) Setiap Orang yang menerapkan bioteknologi modern untuk menghasilkan hewan atau produk hewan transgenik yang membahayakan kelestarian sumber daya hewan, kesehatan dan keselamatan masyarakat, dan kelestarian fungsi lingkungan hidup, dipidana dengan pidana penjara paling lama 2 (dua) tahun atau pidana denda paling banyak kategori IV.",
           "Ayat (2) hilang di dataset sumber, ditambahkan dari PDF resmi UU 1/2023")
simpan(340, pidana_di_depan("(1) " + ambil(340)), ALASAN_URUT)
tambah_ayat(340, "(2) Binatang yang ditembak atau ditangkap sebagaimana dimaksud pada ayat (1) dan alat yang digunakan untuk melakukan Tindak Pidana tersebut dapat dirampas untuk negara atau dirampas untuk dimusnahkan.",
           "Ayat (2) hilang di dataset sumber, ditambahkan dari PDF resmi UU 1/2023")

# Ayat yang hilang di dataset sumber
AYAT_HILANG = "Ayat hilang di dataset sumber, ditambahkan dari PDF resmi UU 1/2023"
tambah_ayat(30, "(2) Pengaduan yang ditarik kembali tidak dapat diajukan lagi.", AYAT_HILANG)
tambah_ayat(250, "(2) Jika Setiap Orang sebagaimana dimaksud pada ayat (1) melakukan perbuatan tersebut dalam menjalankan profesinya dan pada waktu itu belum lewat 2 (dua) tahun sejak adanya putusan pemidanaan yang telah memperoleh kekuatan hukum tetap karena melakukan Tindak Pidana yang sama, dapat dijatuhi pidana tambahan berupa pencabutan hak sebagaimana dimaksud dalam Pasal 86 huruf f.", AYAT_HILANG)
tambah_ayat(251, "(2) Jika Setiap Orang sebagaimana dimaksud pada ayat (1) melakukan perbuatan tersebut dalam menjalankan profesinya dapat dijatuhi pidana tambahan berupa pencabutan hak sebagaimana dimaksud dalam Pasal 86 huruf f.", AYAT_HILANG)
tambah_ayat(252, "(2) Jika Setiap Orang sebagaimana dimaksud pada ayat (1) melakukan perbuatan tersebut untuk mencari keuntungan atau menjadikan sebagai mata pencaharian atau kebiasaan, pidananya dapat ditambah 1/3 (satu per tiga).", AYAT_HILANG)
tambah_ayat(278, "(2) Dalam hal Tindak Pidana sebagaimana dimaksud pada ayat (1) dilakukan:\na. dalam proses peradilan, dipidana dengan pidana penjara paling lama 7 (tujuh) tahun 6 (enam) Bulan atau pidana denda paling banyak kategori VI; dan\nb. oleh aparat penegak hukum atau petugas pengadilan, dipidana dengan pidana penjara paling lama 9 (sembilan) tahun atau pidana denda paling banyak kategori VI.", AYAT_HILANG)
tambah_ayat(278, "(3) Apabila perbuatan sebagaimana dimaksud pada ayat (2) mengakibatkan seseorang:\na. yang seharusnya bersalah, dinyatakan tidak bersalah;\nb. yang seharusnya tidak bersalah, dinyatakan bersalah; atau\nc. dikenakan pasal yang lebih ringan atau lebih berat dari yang seharusnya,\npidananya dapat ditambah 1/3 (satu per tiga) dari pidana sebagaimana dimaksud pada ayat (2).", AYAT_HILANG)
tambah_ayat(520, "(2) Ketentuan pidana sebagaimana dimaksud dalam Pasal 481 berlaku juga bagi Tindak Pidana sebagaimana dimaksud pada ayat (1).", AYAT_HILANG)

# Pasal 212: tiga ayat digabung dan ayat (3) hilang
ganti(212, "tahun. Dipidana dengan pidana penjara paling lama 15", "tahun.\n\n(2) Dipidana dengan pidana penjara paling lama 15",
      "Ayat (1) dan (2) menyatu tanpa nomor di dataset sumber, dipisah sesuai PDF resmi UU 1/2023")
tambah_ayat(212, "(3) Dipidana dengan pidana mati, pidana penjara seumur hidup, atau pidana penjara paling lama 20 (dua puluh) tahun, jika Setiap Orang sebagaimana dimaksud pada ayat (1) yang:\na. berkhianat untuk kepentingan Musuh, menyerahkan kepada kekuasaan Musuh, menghancurkan atau membuat tidak dapat dipakai lagi suatu tempat atau tempat penjagaan yang diperkuat atau diduduki, suatu alat perhubungan, suatu perbekalan Perang, atau suatu kas Perang, ataupun suatu bagian dari itu atau menghalang-halangi atau menggagalkan suatu usaha tentara yang direncanakan atau diselenggarakan untuk menangkis atau menyerang; atau\nb. menyebabkan atau memudahkan huru-hara, pemberontakan, atau desersi di kalangan tentara.", AYAT_HILANG)

# Pasal 84 dan 85: ayat (2) Pasal 84 di dataset sumber sebenarnya ayat (1) Pasal 85
p84 = pecah_paragraf(ambil(84))
p85 = pecah_paragraf(ambil(85))
assert len(p84) == 2
kerja_sosial = tanpa_nomor(p84[1])
simpan(84, tanpa_nomor(p84[0]), "Ayat (2) Pasal 84 di dataset sumber sebenarnya ayat (1) Pasal 85 pada PDF resmi UU 1/2023")
baru85 = ["(1) " + kerja_sosial] + [ganti_nomor(p, int(re.match(r"^\((\d+)\)", p).group(1)) + 1) for p in p85]
simpan(85, "\n\n".join(baru85), "Nomor ayat Pasal 85 bergeser satu di dataset sumber, ayat (1) kerja sosial dipindah dari Pasal 84")

# Salah ketik dan salah angka
SALAH_ANGKA = "Salah angka di dataset sumber, tiga sumber OCR dan gambar PDF resmi UU 1/2023 menunjukkan kategori yang benar"
ganti(121, "15 (lima belas) tahun, pidana denda paling banyak untuk Korporasi adalah kategori VI;", "15 (lima belas) tahun, pidana denda paling banyak untuk Korporasi adalah kategori VII;", SALAH_ANGKA)
for no in (244, 271, 348, 427):
    ganti(no, "kategori II.", "kategori III.", SALAH_ANGKA)
for no in (428, 605):
    ganti_pertama(no, r"kategori II\b", "kategori III", SALAH_ANGKA)
SALAH_KATA = "Salah ketik atau kata berbeda di dataset sumber, mengikuti PDF resmi UU 1/2023"
ganti(234, "3 (tria) tahun", "3 (tiga) tahun", SALAH_KATA)
ganti(47, "kendoli", "kendali", SALAH_KATA)
ganti(275, "melampaui kewenangan yang diizinkan", "melampaui wewenang yang diizinkan", SALAH_KATA)
ganti(292, "kepadanya bahwa identitas", "kepadanya identitas", SALAH_KATA)
ganti(206, "rahasia negara sebagaimana dimaksud dalam Pasal 205", "rahasia negara sebagaimana yang dimaksud dalam Pasal 205", SALAH_KATA)
ganti(520, "hak atas tanggungan tas Barang tersebut", "hak tanggungan atas Barang tersebut", SALAH_KATA)

# Huruf kapital istilah yang didefinisikan
KAPITAL = "Huruf kapital istilah yang didefinisikan berbeda dari PDF resmi UU 1/2023"
ganti(1, "tindak pidana", "Tindak Pidana", KAPITAL)
ganti(3, "tindak pidana", "Tindak Pidana", KAPITAL, kali=3)
ganti(20, "melakukan kekerasan, menggunakan ancaman kekerasan", "melakukan Kekerasan, menggunakan Ancaman Kekerasan", KAPITAL)
for no, jumlah_bulan, jumlah_hari in ((72, 1, 0), (73, 2, 0), (82, 3, 1), (84, 1, 0), (85, 2, 2), (68, 0, 1), (100, 0, 1)):
    teks = ambil(no)
    baru = teks
    if jumlah_bulan:
        assert len(re.findall(r"\) bulan\b", baru)) == jumlah_bulan, (no, "bulan")
        baru = re.sub(r"\) bulan\b", ") Bulan", baru)
    if jumlah_hari:
        assert len(re.findall(r"(\) |per )hari\b", baru)) == jumlah_hari, (no, "hari")
        baru = re.sub(r"(\) |per )hari\b", r"\1Hari", baru)
    simpan(no, baru, KAPITAL)


def butir_daftar(p):
    # baris daftar seperti "a. ..." atau "1. ..." bukan ayat
    return re.match(r"^([a-z]|\d+)\.\s", p) is not None


def punya_nomor(p):
    return re.match(r"^\(\d+[a-z]?\)", p) is not None


# Pasal yang semua nomor ayatnya hilang dan ayatnya hanya dipisah satu baris baru di dataset sumber.
# Nilainya nomor baris (mulai dari 0) yang menjadi awal tiap ayat, ditentukan dari PDF resmi UU 1/2023
# dan dicocokkan dengan kalimat "sebagaimana dimaksud pada ayat (n)" di dalam pasal itu.
AWAL_AYAT = {
    528: [0, 1], 531: [0, 1], 532: [0, 3], 539: [0, 1], 543: [0, 1], 546: [0, 1],
    553: [0, 3], 554: [0, 1], 556: [0, 4], 562: [0, 1], 569: [0, 1], 574: [0, 3],
    575: [0, 1, 2], 576: [0, 1, 2], 577: [0, 1, 2, 3], 578: [0, 1, 2, 3], 579: [0, 3],
    580: [0, 7], 584: [0, 1, 2], 588: [0, 4], 589: [0, 1, 2], 590: [0, 1, 2],
    592: [0, 1], 607: [0, 4, 31],
}
ALASAN_AYAT = "Nomor ayat hilang di dataset sumber karena ayat hanya dipisah satu baris baru, dipulihkan sesuai PDF resmi UU 1/2023"
log_ayat = []
for no, awal in AWAL_AYAT.items():
    i = df.index[df["pasal_no"] == no][0]
    baris_teks = df.loc[i, "isi"].replace("\r\n", "\n").strip().split("\n")
    assert not any(re.match(r"^\(\d+\)", b) for b in baris_teks), no
    blok_ayat = []
    for urut, b in enumerate(baris_teks):
        if urut in awal:
            blok_ayat.append("(%d) %s" % (awal.index(urut) + 1, b))
        else:
            blok_ayat[-1] += "\n" + b
    baru = "\n\n".join(blok_ayat)
    log_ayat.append({"pasal": no, "sebelum": baris_teks[0][:80], "sesudah": baru[:80].replace("\n", " "), "alasan": ALASAN_AYAT})
    df.loc[i, "isi"] = baru

koreksi = []
isi_bersih = []

for _, baris in df.iterrows():
    teks = baris["isi"].replace("\r\n", "\n").strip()
    paragraf = pecah_paragraf(teks)
    utama = [p for p in paragraf if not butir_daftar(p)]
    ada_nomor = [p for p in utama if punya_nomor(p)]

    baru = teks
    alasan = ""

    if len(ada_nomor) == 0 and len(utama) > 1:
        # nomor ayat hilang semua, beri nomor sesuai urutan
        nomor = 1
        hasil = []
        for p in paragraf:
            if butir_daftar(p):
                hasil.append(p)
            else:
                hasil.append("(%d) %s" % (nomor, p))
                nomor += 1
        baru = "\n\n".join(hasil)
        alasan = "Nomor ayat hilang di dataset sumber, dipulihkan sesuai urutan dan cocok dengan PDF resmi UU 1/2023"
    elif len(ada_nomor) > 0 and not punya_nomor(utama[0]):
        # ayat (1) kehilangan nomornya
        baru = "(1) " + teks
        alasan = "Nomor ayat (1) hilang di dataset sumber, cocok dengan PDF resmi UU 1/2023"

    if alasan != "":
        koreksi.append({
            "pasal": baris["pasal_no"],
            "sebelum": teks[:80].replace("\n", " "),
            "sesudah": baru[:80].replace("\n", " "),
            "alasan": alasan,
        })
    isi_bersih.append(baru)

koreksi.extend(log_perbaikan)
koreksi.extend(log_ayat)

# Catat pasal yang isinya digeser
for n in sorted(isi_baru):
    if isi_baru[n] != sebelum_geser[n]:
        koreksi.append({
            "pasal": n,
            "sebelum": sebelum_geser[n][:80].replace("\n", " "),
            "sesudah": isi_baru[n][:80].replace("\n", " "),
            "alasan": "Isi Pasal 91 sampai 99 di dataset sumber bergeser dan tergabung, disusun ulang sesuai PDF resmi UU 1/2023",
        })

df["isi_bersih"] = isi_bersih

# Pasal 622 hanya daftar UU yang dicabut, tidak dipakai untuk tanya jawab
df["dipakai"] = "ya"
df.loc[df["pasal_no"] == 622, "dipakai"] = "tidak"

df.to_csv("data/interim/korpus_dasar.csv", index=False)

# Salinan rapi UU 1/2023 setelah koreksi dan sebelum perubahan UU 1/2026, untuk dibandingkan dengan dataset mentah
rapi = df[["pasal_no", "pasal", "isi_bersih", "penjelasan", "dipakai"]].copy()
rapi.columns = ["no", "pasal", "isi", "penjelasan", "dipakai"]
rapi.to_csv("data/processed/korpus_uu2023.csv", index=False)
pd.DataFrame(koreksi).to_csv("data/processed/catatan_koreksi.csv", index=False)

print("jumlah pasal:", len(df))
print("jumlah koreksi:", len(koreksi))
print("pasal dikoreksi:", [k["pasal"] for k in koreksi])
