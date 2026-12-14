import re
import pandas as pd

# Langkah 5: terapkan putusan MK, rapikan format, lalu tulis file akhir.
# Hasil: data/processed/korpus_kuhp.csv dan data/processed/amandemen.csv

korpus = pd.read_csv("data/interim/korpus_uu2026.csv")
amandemen = pd.read_csv("data/interim/amandemen_uu2026.csv")
korpus["perubahan"] = korpus["perubahan"].fillna("")
korpus["catatan"] = ""

# Pasal 1 di dataset sumber memakai huruf kecil, PDF resmi memakai Tindak Pidana
i = korpus.index[korpus["pasal"] == "Pasal 1"][0]
korpus.loc[i, "isi_final"] = korpus.loc[i, "isi_final"].replace("tindak pidana", "Tindak Pidana")

# Pasal yang dihapus oleh UU 1/2026
for pasal in ("Pasal 615", "Pasal 616"):
    i = korpus.index[korpus["pasal"] == pasal][0]
    korpus.loc[i, "isi_final"] = "Dihapus."
    korpus.loc[i, "catatan"] = "Dihapus oleh " + korpus.loc[i, "perubahan"]

# Penjelasan yang diubah UU 1/2026 (teks penjelasan baru belum diterapkan)
for pasal, butir in (("Pasal 48", 4), ("Pasal 433", 39), ("Pasal 458", 42), ("Pasal 466", 43)):
    i = korpus.index[korpus["pasal"] == pasal][0]
    korpus.loc[i, "catatan"] = "Penjelasan diubah oleh UU 1/2026 Pasal VII butir %d, teks penjelasan baru belum diterapkan" % butir
    korpus.loc[i, "perubahan"] = (korpus.loc[i, "perubahan"] + "; " if korpus.loc[i, "perubahan"] else "") + \
        "UU 1/2026 Pasal VII butir %d (penjelasan)" % butir

# Putusan Mahkamah Konstitusi
baris_mk = []

# 27/PUU-XXIV/2026: Pasal 237 huruf c bertentangan dengan UUD 1945, tidak mengikat
i = korpus.index[korpus["pasal"] == "Pasal 237"][0]
sebelum = korpus.loc[i, "isi_final"]
sesudah = re.sub(r"c\. menggunakan lambang negara untuk keperluan selain yang diatur dalam ketentuan Undang-Undang\.",
                 "c. (tidak berlaku, dinyatakan bertentangan dengan UUD 1945 dan tidak mempunyai kekuatan hukum mengikat oleh Putusan MK 27/PUU-XXIV/2026).",
                 sebelum)
assert sesudah != sebelum
korpus.loc[i, "isi_final"] = sesudah
korpus.loc[i, "status"] = "sebagian tidak berlaku"
korpus.loc[i, "perubahan"] = "Putusan MK 27/PUU-XXIV/2026"
korpus.loc[i, "catatan"] = "Huruf c dinyatakan bertentangan dengan UUD 1945 dan tidak mempunyai kekuatan hukum mengikat (diucapkan 12 Agustus 2026)"
baris_mk.append(("Pasal 237", "putusan MK", "Pasal 237 huruf c bertentangan dengan UUD 1945 dan tidak mempunyai kekuatan hukum mengikat", sebelum, sesudah, "Putusan MK 27/PUU-XXIV/2026"))

# 275/PUU-XXIII/2025: Pasal 220 ayat (1) konstitusional bersyarat
i = korpus.index[korpus["pasal"] == "Pasal 220"][0]
sebelum = korpus.loc[i, "isi_final"]
sesudah = sebelum.replace("hanya dapat dituntut berdasarkan aduan.", "hanya dapat dituntut berdasarkan aduan oleh Presiden dan/atau Wakil Presiden.", 1)
assert sesudah != sebelum
korpus.loc[i, "isi_final"] = sesudah
korpus.loc[i, "status"] = "berlaku bersyarat"
korpus.loc[i, "perubahan"] = "Putusan MK 275/PUU-XXIII/2025"
korpus.loc[i, "catatan"] = "Ayat (1) bertentangan dengan UUD 1945 dan tidak mengikat secara bersyarat sepanjang tidak dimaknai seperti teks ayat (1) di atas (diucapkan 12 Agustus 2026)"
baris_mk.append(("Pasal 220", "putusan MK", "Pasal 220 ayat (1) konstitusional bersyarat, aduan Pasal 218 dan 219 oleh Presiden dan/atau Wakil Presiden", sebelum, sesudah, "Putusan MK 275/PUU-XXIII/2025"))

# 282/PUU-XXIII/2025: Pasal 240 dan Penjelasannya serta Pasal 241 tidak mengikat
for pasal in ("Pasal 240", "Pasal 241"):
    i = korpus.index[korpus["pasal"] == pasal][0]
    sebelum = korpus.loc[i, "isi_final"]
    korpus.loc[i, "status"] = "tidak berlaku"
    korpus.loc[i, "perubahan"] = "Putusan MK 282/PUU-XXIII/2025"
    korpus.loc[i, "catatan"] = "Dinyatakan bertentangan dengan UUD 1945 dan tidak memiliki kekuatan hukum mengikat (diucapkan 28 Agustus 2026)"
    baris_mk.append((pasal, "putusan MK", pasal + " bertentangan dengan UUD 1945 dan tidak memiliki kekuatan hukum mengikat", sebelum, "Tidak berlaku.", "Putusan MK 282/PUU-XXIII/2025"))

# Pasal 622 tidak dipakai untuk tanya jawab
korpus.loc[korpus["pasal_no"] == 622, "catatan"] = "Daftar undang-undang yang dicabut, tidak dipakai untuk tanya jawab"

# Rapikan format: butir huruf dan angka pada baris sendiri tanpa baris kosong di antaranya
korpus["isi_final"] = korpus["isi_final"].str.replace(r"\n\n(?=([a-z]{1,2}|\d+)\. )", "\n", regex=True)
# Ayat yang hanya dipisah satu baris baru diberi baris kosong supaya konsisten
korpus["isi_final"] = korpus["isi_final"].str.replace(r"(?<!\n)\n(?=\(\d+[a-z]?\) )", "\n\n", regex=True)
korpus["isi_final"] = korpus["isi_final"].str.strip()

# Urutkan, Pasal 599A tepat setelah Pasal 599
korpus["urut"] = korpus["pasal_no"] * 10
korpus.loc[korpus["pasal"] == "Pasal 599A", "urut"] = 5995
korpus = korpus.sort_values("urut").reset_index(drop=True)

hasil = korpus[["pasal_no", "pasal", "isi_final", "penjelasan", "status", "perubahan", "catatan", "dipakai"]].copy()
hasil.columns = ["no", "pasal", "isi", "penjelasan", "status", "sumber_perubahan", "catatan", "dipakai"]
hasil.loc[hasil["dipakai"].eq("ya") & hasil["status"].isin(["dihapus"]), "dipakai"] = "tidak"
hasil.to_csv("data/processed/korpus_kuhp.csv", index=False)

# Tabel perubahan
tabel = amandemen.rename(columns={"jenis": "jenis_perubahan"})
tabel = tabel[["sumber", "pasal", "jenis_perubahan", "ringkasan", "teks_sebelum", "teks_sesudah"]]
mk = pd.DataFrame(baris_mk, columns=["pasal", "jenis_perubahan", "ringkasan", "teks_sebelum", "teks_sesudah", "sumber"])
tabel = pd.concat([tabel, mk[["sumber", "pasal", "jenis_perubahan", "ringkasan", "teks_sebelum", "teks_sesudah"]]], ignore_index=True)
tabel.to_csv("data/processed/amandemen.csv", index=False)

print("baris korpus:", len(hasil))
print("baris perubahan:", len(tabel))
print(hasil["status"].value_counts().to_string())
