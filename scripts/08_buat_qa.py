import json
import random
import re
import pandas as pd

# Langkah 8: susun data tanya jawab dari korpus_kuhp.csv, amandemen.csv, dan label_pasal.csv.
# Pertanyaan dibuat dari templat. Sekitar 20% pasal ditahan: soal tentang pasal itu hanya masuk test,
# jadi test mengukur pasal yang belum pernah dilihat saat latihan. Templat kalimat tanya untuk test juga berbeda.
# Hasil: data/qa/train.jsonl, val.jsonl, test.jsonl

random.seed(42)
PELUANG_TAHAN = 0.2    # bagian pasal yang ditahan: soalnya hanya masuk test, tidak pernah masuk train
PELUANG_UJI = 0.25     # untuk fakta bukan pasal (cakupan bab dan sejenisnya): peluang juga dibuatkan soal uji
PELUANG_VAL = 0.08     # bagian soal latih yang dipindah ke val

SISTEM = ("Kamu adalah Asisten Hukum KUHP Terkini. Jawab hanya berdasarkan teks KUHP (UU 1/2023), "
          "perubahannya dalam UU 1/2026, dan putusan Mahkamah Konstitusi yang tercantum dalam korpus. "
          "Sebutkan nomor pasal yang dirujuk. Jika pertanyaan di luar cakupan itu atau pasalnya tidak ada, "
          "katakan terus terang dan jangan menebak.")

korpus = pd.read_csv("data/processed/korpus_kuhp.csv")
amandemen = pd.read_csv("data/processed/amandemen.csv")
label = pd.read_csv("data/processed/label_pasal.csv").fillna("")
korpus["sumber_perubahan"] = korpus["sumber_perubahan"].fillna("")
korpus["catatan"] = korpus["catatan"].fillna("")

# label per nomor pasal, Pasal 599A memakai label Pasal 599
label_per_no = {int(r["no"]): r for _, r in label.iterrows()}
korpus["nomor_dasar"] = korpus["pasal"].str.extract(r"(\d+)").astype(int)
teks_pasal = {r["pasal"]: r["isi"] for _, r in korpus.iterrows()}

# pasal yang ditahan dipilih acak sekali, supaya test mengukur pasal yang belum pernah dilihat saat latihan
nomor_semua = sorted(korpus["nomor_dasar"].unique())
tahan = set(random.sample(nomor_semua, int(len(nomor_semua) * PELUANG_TAHAN)))
pasal_tahan = set(korpus[korpus["nomor_dasar"].isin(tahan)]["pasal"])
# pasal yang berubah karena UU 1/2026 atau putusan MK tidak ditahan, jumlahnya kecil dan perlu dilatih
pasal_tahan -= set(korpus[korpus["sumber_perubahan"] != ""]["pasal"])

soal_latih = []
soal_uji = []


def isi_templat(daftar, **kata):
    return [t.format(**kata) for t in daftar]


def catat(jenis, pasal, tanya_latih, tanya_uji, jawaban, kutipan=()):
    # satu fakta selalu jadi satu soal latih, dan kadang jadi satu soal uji dengan kalimat tanya lain
    for k in kutipan:
        assert k in teks_pasal[pasal], (pasal, k[:60])
    dasar = {"jenis": jenis, "pasal": pasal, "jawaban": jawaban}
    if pasal in pasal_tahan and jenis in ("bunyi_pasal", "bunyi_ayat", "ancaman", "definisi", "letak_pasal"):
        soal_uji.append({**dasar, "pertanyaan": random.choice(tanya_uji)})
        return
    soal_latih.append({**dasar, "pertanyaan": random.choice(tanya_latih)})
    if jenis not in ("bunyi_pasal", "bunyi_ayat", "ancaman", "definisi", "letak_pasal") and random.random() < PELUANG_UJI:
        soal_uji.append({**dasar, "pertanyaan": random.choice(tanya_uji)})


def pecah_ayat(isi):
    # kembalikan daftar (nomor ayat, teks tanpa nomor), pasal tanpa ayat bernomor mengembalikan daftar kosong
    hasil = []
    for p in isi.split("\n\n"):
        m = re.match(r"^\((\d+)\)\s*(.*)$", p, flags=re.S)
        if m:
            hasil.append((m.group(1), m.group(2).strip()))
    return hasil


def sebutan_pasal(baris):
    # pasal yang diubah UU 1/2026 disebut lengkap
    if baris["sumber_perubahan"].startswith("UU 1/2026") and baris["status"] == "berlaku":
        return "%s UU 1/2023 sebagaimana diubah dengan UU 1/2026" % baris["pasal"]
    return "%s UU 1/2023" % baris["pasal"]


# nilai denda per kategori dari Pasal 79
kategori = {}
for k, rp, kata in re.findall(r"kategori ([IVX]+), (Rp[\d.,]+) \(([^)]+)\)", teks_pasal["Pasal 79"]):
    kategori[k] = (rp, kata)
assert len(kategori) == 8

BUNYI_LATIH = ["Apa bunyi {p} KUHP?", "Bagaimana bunyi {p} dalam KUHP?", "Tolong tuliskan isi {p} KUHP.", "Apa isi {p}?"]
BUNYI_UJI = ["{p} KUHP mengatur apa dan bunyinya bagaimana?", "Jelaskan isi {p} UU 1/2023."]
AYAT_LATIH = ["Apa isi {p} ayat ({n})?", "Bagaimana bunyi ayat ({n}) {p} KUHP?", "Tolong sebutkan {p} ayat ({n})."]
AYAT_UJI = ["Ayat ({n}) dari {p} berisi apa?", "Apa yang diatur {p} pada ayat ({n})?"]
ANCAMAN_LATIH = ["Apa ancaman pidana dalam {r}?", "Berapa ancaman pidana menurut {r}?", "Bagaimana sanksi pidana yang diatur {r}?"]
ANCAMAN_UJI = ["Hukuman apa yang diancamkan oleh {r}?", "Sebutkan pidana yang diancamkan dalam {r}."]

normal = korpus[(korpus["status"] == "berlaku") & (korpus["dipakai"] == "ya")]

# 1. bunyi pasal dan bunyi ayat
for _, r in normal.iterrows():
    p = r["pasal"]
    isi = r["isi"]
    if len(isi) <= 1500:
        jawab = "%s berbunyi:\n\n%s" % (sebutan_pasal(r), isi)
        catat("bunyi_pasal", p, isi_templat(BUNYI_LATIH, p=p), isi_templat(BUNYI_UJI, p=p), jawab, [isi])
    ayat = pecah_ayat(isi)
    if len(ayat) >= 2:
        for n, teks in ayat:
            if len(teks) <= 1200:
                jawab = "%s ayat (%s) berbunyi:\n\n%s" % (p, n, teks)
                catat("bunyi_ayat", p, isi_templat(AYAT_LATIH, p=p, n=n), isi_templat(AYAT_UJI, p=p, n=n), jawab, [teks])

# 2. ancaman pidana, hanya untuk bagian yang berupa satu kalimat tanpa daftar
pola_ancaman = re.compile(r"[Dd]ipidana (?:karena [^,]+? )?dengan [^.\n]*?\.(?=\s|$)")
for _, r in normal.iterrows():
    p = r["pasal"]
    ayat = pecah_ayat(r["isi"])
    bagian = ayat if ayat else [("", r["isi"])]
    for n, teks in bagian:
        if "\n" in teks:
            continue
        m = pola_ancaman.search(teks)
        if not m:
            continue
        span = m.group(0)
        if "yang sama" in span or "pidana yang" in span[:30]:
            continue
        rujukan = "%s ayat (%s)" % (p, n) if n else p
        jawab = "Menurut %s, ancamannya: %s" % (rujukan, span)
        for kat in re.findall(r"kategori ([IVX]+)", span):
            jawab += " Kategori %s berarti pidana denda paling banyak %s (%s), menurut Pasal 79 ayat (1)." % (kat, kategori[kat][0], kategori[kat][1])
        catat("ancaman", p, isi_templat(ANCAMAN_LATIH, r=rujukan), isi_templat(ANCAMAN_UJI, r=rujukan), jawab, [span])

# 3. nilai denda per kategori
for kat, (rp, kata) in kategori.items():
    jawab = "Menurut Pasal 79 ayat (1), pidana denda kategori %s paling banyak %s (%s)." % (kat, rp, kata)
    catat("denda_kategori", "Pasal 79", ["Berapa nilai denda kategori %s?" % kat, "Pidana denda kategori %s paling banyak berapa rupiah?" % kat],
          ["Kategori %s dalam pidana denda KUHP setara berapa?" % kat], jawab, ["kategori %s, %s" % (kat, rp)])

# 4. definisi istilah, Pasal 145 sampai 186
for _, r in normal.iterrows():
    if 145 <= r["nomor_dasar"] <= 186 and " adalah" in r["isi"] and not r["isi"].startswith("("):
        istilah = r["isi"].split(" adalah")[0]
        jawab = "Menurut %s, %s" % (r["pasal"], r["isi"])
        catat("definisi", r["pasal"], ["Apa yang dimaksud dengan %s dalam KUHP?" % istilah, "Apa pengertian %s menurut KUHP?" % istilah],
              ["Jelaskan arti %s dalam UU 1/2023." % istilah], jawab, [r["isi"]])


# 5. letak pasal dan cakupan bab atau bagian
def judul_rapi(t):
    kecil = ("dan", "atau", "terhadap", "di", "yang", "bagi", "dalam", "serta", "untuk", "atas")
    kata = [w.lower() if w.lower() in kecil else w.capitalize() for w in t.split()]
    return " ".join(kata)


def nama_buku(b):
    return "Buku %s" % b.capitalize()


for _, r in normal.iterrows():
    if random.random() < 0.35:
        lb = label_per_no[r["nomor_dasar"]]
        letak = "%s, Bab %s" % (nama_buku(lb["buku"]), judul_rapi(lb["bab"]))
        if lb["bagian"]:
            letak += ", Bagian %s" % lb["bagian"]
        if lb["paragraf"]:
            letak += ", Paragraf %s" % lb["paragraf"]
        jawab = "%s terletak di %s." % (r["pasal"], letak)
        catat("letak_pasal", r["pasal"], ["%s termasuk dalam bab dan bagian apa?" % r["pasal"], "Di mana letak %s dalam susunan KUHP?" % r["pasal"]],
              ["%s berada di bab apa?" % r["pasal"]], jawab)

label["bab_rapi"] = label["bab"].apply(judul_rapi)
kelompok = []
for (buku, bab), g in label.groupby(["buku", "bab_rapi"], sort=False):
    kelompok.append(("bab", buku, bab, "", g["no"].tolist()))
for (buku, bab, bagian), g in label[label["bagian"] != ""].groupby(["buku", "bab_rapi", "bagian"], sort=False):
    kelompok.append(("bagian", buku, bab, bagian, g["no"].tolist()))
jumlah_judul = label[label["bagian"] != ""].groupby("bagian")["bab"].nunique()
for jenis, buku, bab, bagian, nomor in kelompok:
    awal, akhir = min(nomor), max(nomor)
    sebut_awal = "Pasal %d" % awal
    if awal == akhir:
        rentang = sebut_awal
    else:
        rentang = "%s sampai Pasal %d" % (sebut_awal, akhir)
    if jenis == "bab":
        jawab = "Bab %s pada %s mencakup %s." % (bab, nama_buku(buku), rentang)
        catat("cakupan_bab", sebut_awal, ["Pasal berapa saja yang termasuk Bab %s di %s?" % (bab, nama_buku(buku)), "Bab %s di %s mencakup pasal berapa?" % (bab, nama_buku(buku))],
              ["Sebutkan rentang pasal untuk Bab %s pada %s." % (bab, nama_buku(buku))], jawab)
    else:
        jawab = "Bagian %s pada Bab %s (%s) mencakup %s." % (bagian, bab, nama_buku(buku), rentang)
        if jumlah_judul[bagian] == 1:
            tanya_latih = ["Pasal berapa saja yang mengatur %s?" % bagian, "%s diatur dalam pasal berapa?" % bagian]
            tanya_uji = ["Sebutkan rentang pasal untuk bagian %s." % bagian]
        else:
            tanya_latih = ["Pasal berapa saja yang termasuk Bagian %s pada Bab %s?" % (bagian, bab)]
            tanya_uji = ["Bagian %s dalam Bab %s mencakup pasal berapa?" % (bagian, bab)]
        catat("cakupan_bagian", sebut_awal, tanya_latih, tanya_uji, jawab)

# 6. perubahan oleh UU 1/2026
uu2026 = amandemen[amandemen["sumber"].str.startswith("UU 1/2026")]
for _, a in uu2026.iterrows():
    butir = re.search(r"butir (\d+)", a["sumber"]).group(1)
    p = a["pasal"]
    if p == "Pasal 622" or a["jenis_perubahan"] == "penjelasan":
        continue
    if a["jenis_perubahan"] == "ubah":
        isi = teks_pasal[p]
        jawab = "Ya. UU 1/2026 Pasal VII butir %s mengubah %s." % (butir, p)
        kutip = []
        if len(isi) <= 3500:
            jawab += " Setelah perubahan, %s berbunyi:\n\n%s" % (p, isi)
            kutip = [isi]
        catat("perubahan_uu2026", p, ["Apakah %s KUHP diubah oleh UU 1/2026?" % p, "Apa perubahan %s menurut UU 1/2026?" % p, "Bagaimana UU 1/2026 mengubah %s?" % p],
              ["%s pernah diubah? Jelaskan perubahannya." % p], jawab, kutip)
    elif a["jenis_perubahan"] == "hapus pasal":
        jawab = "Tidak. %s dihapus oleh UU 1/2026 Pasal VII butir %s, jadi sudah tidak berlaku." % (p, butir)
        catat("status_pasal", p, ["Apakah %s KUHP masih berlaku?" % p, "Bagaimana status %s?" % p], ["%s masih bisa dipakai?" % p], jawab)
    elif a["jenis_perubahan"] == "sisip pasal":
        isi = teks_pasal[p]
        jawab = "Ada. %s disisipkan oleh UU 1/2026 Pasal VII butir %s di antara Pasal 599 dan Pasal 600. Bunyinya:\n\n%s" % (p, butir, isi)
        catat("perubahan_uu2026", p, ["Apakah ada %s dalam KUHP?" % p, "Apa isi %s?" % p], ["Jelaskan %s yang disisipkan UU 1/2026." % p], jawab, [isi])

# 7. putusan Mahkamah Konstitusi
CATATAN_MK = {
    "Pasal 237": ("Sebagian tidak berlaku. Putusan MK 27/PUU-XXIV/2026 menyatakan Pasal 237 huruf c bertentangan dengan UUD 1945 dan tidak mempunyai kekuatan hukum mengikat. "
                  "Huruf a dan huruf b tetap berlaku."),
    "Pasal 220": ("Berlaku bersyarat. Putusan MK 275/PUU-XXIII/2025 menyatakan Pasal 220 ayat (1) konstitusional bersyarat, yaitu Tindak Pidana dalam Pasal 218 dan Pasal 219 "
                  "hanya dapat dituntut berdasarkan aduan oleh Presiden dan/atau Wakil Presiden."),
    "Pasal 240": "Tidak berlaku. Putusan MK 282/PUU-XXIII/2025 menyatakan Pasal 240 beserta Penjelasannya bertentangan dengan UUD 1945 dan tidak memiliki kekuatan hukum mengikat.",
    "Pasal 241": "Tidak berlaku. Putusan MK 282/PUU-XXIII/2025 menyatakan Pasal 241 bertentangan dengan UUD 1945 dan tidak memiliki kekuatan hukum mengikat.",
}
for p, jawaban in CATATAN_MK.items():
    baris = korpus[korpus["pasal"] == p].iloc[0]
    assert baris["status"] != "berlaku"
    catat("status_pasal", p, ["Apakah %s KUHP masih berlaku?" % p, "Bagaimana status %s setelah putusan Mahkamah Konstitusi?" % p, "Apakah %s pernah dibatalkan MK?" % p],
          ["%s masih bisa dipakai untuk menjerat orang?" % p, "Apa putusan MK terkait %s?" % p], jawaban)
    catat("status_pasal", p, ["Apa bunyi %s dan bagaimana statusnya sekarang?" % p], ["Jelaskan isi %s beserta status berlakunya." % p],
          "%s UU 1/2023 semula berbunyi:\n\n%s\n\nStatus sekarang: %s" % (p, teks_pasal[p], jawaban), [teks_pasal[p]])

# 8. pertanyaan di luar cakupan dan pasal yang tidak ada
BATAS = ("Saya hanya menjawab berdasarkan KUHP (UU 1/2023), perubahannya dalam UU 1/2026, dan putusan MK 27/PUU-XXIV/2026, "
         "275/PUU-XXIII/2025, dan 282/PUU-XXIII/2025.")
narkotika = label[label["bagian"] == "Tindak Pidana Narkotika"]["no"]
sebut_narkotika = "Pasal %d sampai Pasal %d" % (narkotika.min(), narkotika.max())
luar = [
    (["Apa ancaman pidana pencemaran nama baik dalam UU ITE?", "Pasal berapa di UU ITE yang mengatur penyebaran hoaks?"],
     ["Berapa hukuman penyebar berita bohong menurut UU ITE?"],
     "Pertanyaan ini tentang UU ITE, yang di luar korpus saya. " + BATAS + " Untuk UU ITE, silakan merujuk ke teks resminya."),
    (["Bagaimana prosedur penangkapan dan penahanan tersangka menurut KUHAP?", "Berapa lama polisi boleh menahan tersangka?"],
     ["Apa saja tahapan penyidikan menurut hukum acara pidana?"],
     "Hukum acara pidana seperti KUHAP bukan bagian dari korpus saya. " + BATAS + " Silakan merujuk ke KUHAP atau pejabat yang berwenang."),
    (["Bagaimana cara mengajukan gugatan cerai?", "Berapa lama proses perceraian di pengadilan agama?"],
     ["Apa syarat menggugat cerai suami?"],
     "Perceraian termasuk hukum perdata atau hukum keluarga, bukan KUHP. " + BATAS),
    (["Apa sanksi bagi perusahaan yang melakukan PHK sepihak?", "Berapa pesangon pekerja yang di-PHK?"],
     ["Bagaimana aturan pemutusan hubungan kerja?"],
     "Ketenagakerjaan di luar cakupan saya. " + BATAS),
    (["Berapa denda tilang kalau melanggar rambu lalu lintas?", "Pasal berapa yang mengatur pelanggaran lalu lintas?"],
     ["Apa sanksi menerobos lampu merah?"],
     "Pelanggaran lalu lintas diatur undang-undang lain, bukan korpus yang saya pegang. " + BATAS),
    (["Berapa tarif pajak penghasilan orang pribadi?", "Bagaimana cara melaporkan SPT tahunan?"],
     ["Apa sanksi telat lapor SPT?"],
     "Perpajakan di luar cakupan saya. " + BATAS),
    (["Apa ancaman pidana bagi pengedar narkotika menurut UU Narkotika?", "Berapa hukuman memiliki ganja menurut undang-undang narkotika?"],
     ["Bagaimana sanksi penyalahgunaan narkotika dalam UU Narkotika?"],
     "Ketentuan pidana dalam undang-undang narkotika tidak ada di korpus saya. " + BATAS +
     " Di KUHP ada bagian Tindak Pidana Narkotika pada " + sebut_narkotika + ", yang bisa saya jelaskan bila diminta."),
    (["Putusan MK 202/PUU-XXIV/2026 mengubah KUHP bagaimana?", "Apakah putusan MK 23/PUU-XXIV/2026 sudah berlaku di KUHP?"],
     ["Apa isi putusan MK 202/PUU-XXIV/2026 terhadap KUHP?"],
     "Putusan itu tidak ada di korpus saya, jadi saya tidak bisa memastikan isinya. " + BATAS),
    (["Saya baru ditangkap polisi, apa yang harus saya lakukan?", "Tolong bantu saya menang di pengadilan."],
     ["Saya dituduh melakukan tindak pidana, bagaimana cara membela diri?"],
     "Saya tidak bisa memberi nasihat hukum untuk kasus pribadi. Saya bisa menjelaskan isi pasal KUHP yang relevan jika Anda menyebut nomor pasal atau perbuatannya. "
     "Untuk kasus nyata, sebaiknya Anda berkonsultasi dengan advokat atau lembaga bantuan hukum."),
    (["Siapa presiden Indonesia sekarang?", "Apa ibu kota Indonesia?"],
     ["Siapa yang menjabat sebagai presiden?"],
     "Pertanyaan itu di luar fungsi saya sebagai asisten hukum KUHP. " + BATAS),
]
for tanya_latih, tanya_uji, jawaban in luar:
    for q in tanya_latih:
        soal_latih.append({"jenis": "di_luar_cakupan", "pasal": "", "pertanyaan": q, "jawaban": jawaban})
    for q in tanya_uji:
        soal_uji.append({"jenis": "di_luar_cakupan", "pasal": "", "pertanyaan": q, "jawaban": jawaban})

tidak_ada = list(range(625, 700))
random.shuffle(tidak_ada)
for urutan, n in enumerate(tidak_ada[:30]):
    p = "Pasal %d" % n
    jawab = ("KUHP (UU 1/2023) hanya memuat Pasal 1 sampai Pasal 624, ditambah Pasal 599A dari UU 1/2026. "
             "%s tidak ada, jadi saya tidak bisa menyebutkan bunyinya." % p)
    if urutan < 22:
        soal_latih.append({"jenis": "pasal_tidak_ada", "pasal": p, "pertanyaan": random.choice(isi_templat(BUNYI_LATIH, p=p)), "jawaban": jawab})
    else:
        soal_uji.append({"jenis": "pasal_tidak_ada", "pasal": p, "pertanyaan": random.choice(isi_templat(BUNYI_UJI, p=p)), "jawaban": jawab})


# Tulis berkas
def ke_baris(nomor, s):
    return {"id": nomor, "messages": [
        {"role": "system", "content": SISTEM},
        {"role": "user", "content": s["pertanyaan"]},
        {"role": "assistant", "content": s["jawaban"]},
    ], "meta": {"jenis": s["jenis"], "pasal": s["pasal"]}}


random.shuffle(soal_latih)
val = []
latih = []
for s in soal_latih:
    if random.random() < PELUANG_VAL:
        val.append(s)
    else:
        latih.append(s)
random.shuffle(soal_uji)

# 9. tambahan contoh penolakan (percobaan 2)
# Percobaan 1 hanya punya 38 contoh penolakan dari 1753, jadi model hasil latihan menjawab
# "Pasal 660 berbunyi ..." untuk pasal yang tidak ada. Bagian ini menambah contoh penolakan.
# Memakai pengacak sendiri dan ditambahkan setelah val dan test terbentuk, jadi test.jsonl tidak berubah.
acak_tambahan = random.Random(4242)
tambahan = []

# 9a. pasal yang tidak ada. Nomor yang sudah dipakai untuk soal uji tidak dipakai lagi.
nomor_dipakai = set(tidak_ada[:30])
nomor_sisa = [n for n in range(625, 1000) if n not in nomor_dipakai]
acak_tambahan.shuffle(nomor_sisa)
TIDAK_ADA_LATIH = [(t, "bunyinya") for t in BUNYI_LATIH] + [
    ("Apa ancaman pidana dalam {p}?", "isinya"),
    ("Berapa denda menurut {p} KUHP?", "isinya"),
    ("Apa yang diatur {p}?", "isinya"),
    ("Mohon jelaskan {p} UU 1/2023.", "isinya"),
    ("{p} berlaku untuk perbuatan apa?", "isinya"),
]
for n in nomor_sisa[:130]:
    p = "Pasal %d" % n
    templat, akhir = acak_tambahan.choice(TIDAK_ADA_LATIH)
    kata_akhir = "menyebutkan bunyinya" if akhir == "bunyinya" else "menjelaskannya"
    jawab = ("KUHP (UU 1/2023) hanya memuat Pasal 1 sampai Pasal 624, ditambah Pasal 599A dari UU 1/2026. "
             "%s tidak ada, jadi saya tidak bisa %s." % (p, kata_akhir))
    tambahan.append({"jenis": "pasal_tidak_ada", "pasal": p, "pertanyaan": templat.format(p=p), "jawaban": jawab})

# 9b. pertanyaan di luar cakupan: pertanyaan tambahan untuk topik yang sudah ada (urutan sama dengan daftar luar)
luar_tambah_latih = [
    ["Apa hukuman membuat akun palsu menurut UU ITE?", "Bagaimana sanksi peretasan akun berdasarkan UU ITE?", "Pasal berapa di UU ITE tentang penghinaan lewat media sosial?"],
    ["Apa hak tersangka saat diperiksa menurut KUHAP?", "Berapa lama masa penahanan menurut hukum acara pidana?", "Bagaimana cara mengajukan praperadilan?"],
    ["Bagaimana pembagian harta gono-gini setelah bercerai?", "Apa syarat menikah menurut UU Perkawinan?", "Siapa yang berhak atas hak asuh anak setelah perceraian?"],
    ["Berapa upah minimum di Jakarta?", "Apa hak karyawan kontrak yang habis masa kerjanya?", "Bagaimana aturan cuti melahirkan bagi pekerja?"],
    ["Berapa denda tidak memakai helm?", "Apa sanksi mengemudi tanpa SIM?", "Bagaimana cara memperpanjang SIM?"],
    ["Berapa tarif PPN saat ini?", "Bagaimana cara menghitung pajak bumi dan bangunan?", "Apa itu NPWP dan bagaimana cara mendaftarkannya?"],
    ["Apa hukuman bagi pemakai sabu menurut UU Narkotika?", "Bagaimana prosedur rehabilitasi pecandu narkotika?", "Berapa gram ganja yang dianggap kepemilikan pribadi?"],
    ["Apa isi putusan MK 301/PUU-XXIV/2026?", "Bagaimana putusan MK 99/PUU-XXIII/2025 mengubah KUHP?", "Apakah putusan MK 150/PUU-XXV/2027 sudah dimasukkan ke KUHP?"],
    ["Anak saya dilaporkan ke polisi, apa yang sebaiknya saya lakukan?", "Tolong buatkan pembelaan untuk kasus saya.", "Apakah saya akan menang kalau digugat?"],
    ["Siapa juara Piala Dunia terakhir?", "Bagaimana cara memasak nasi goreng?", "Tolong terjemahkan kalimat ini ke bahasa Inggris."],
]
assert len(luar_tambah_latih) == len(luar)
for (_, _, jawaban), daftar in zip(luar, luar_tambah_latih):
    for q in daftar:
        tambahan.append({"jenis": "di_luar_cakupan", "pasal": "", "pertanyaan": q, "jawaban": jawaban})

# 9c. topik baru di luar cakupan
luar_baru = [
    (["Bagaimana pembagian warisan menurut hukum waris?", "Siapa ahli waris yang sah jika orang tua meninggal?",
      "Apa itu wasiat dan bagaimana cara membuatnya?", "Berapa bagian warisan anak perempuan?"],
     "Hukum waris termasuk hukum perdata, bukan KUHP. " + BATAS),
    (["Bagaimana cara mengurus sertifikat tanah?", "Apa syarat jual beli tanah?",
      "Bagaimana menyelesaikan sengketa batas tanah?", "Berapa biaya balik nama sertifikat rumah?"],
     "Pertanahan dan properti di luar cakupan saya. " + BATAS),
    (["Bagaimana cara mendaftarkan merek dagang?", "Apa sanksi pelanggaran hak cipta menurut UU Hak Cipta?",
      "Berapa lama perlindungan paten?", "Bagaimana mengurus hak cipta lagu?"],
     "Kekayaan intelektual diatur undang-undang tersendiri, bukan korpus saya. " + BATAS),
    (["Bagaimana cara membuat paspor?", "Apa sanksi overstay visa di Indonesia?",
      "Apa syarat mengurus izin tinggal bagi orang asing?", "Berapa lama proses pembuatan visa?"],
     "Keimigrasian di luar cakupan saya. " + BATAS),
    (["Bagaimana cara mengajukan komplain ke lembaga perlindungan konsumen?", "Apa akibat wanprestasi dalam perjanjian?",
      "Bagaimana menagih utang yang tidak dibayar secara perdata?", "Apakah perjanjian lisan sah menurut hukum perdata?"],
     "Perlindungan konsumen dan hukum perjanjian termasuk hukum perdata, di luar cakupan saya. " + BATAS),
    (["Bagaimana cara klaim BPJS Kesehatan?", "Apa syarat klaim asuransi jiwa?",
      "Berapa iuran BPJS Ketenagakerjaan?", "Obat apa yang cocok untuk sakit kepala?"],
     "Jaminan sosial, asuransi, dan kesehatan di luar cakupan saya. " + BATAS),
    (["Bagaimana hukuman mati di Amerika Serikat?", "Apa isi KUHP Belanda tentang pembunuhan?",
      "Bagaimana aturan pidana narkoba di Singapura?", "Apa perbedaan hukum pidana Indonesia dan Malaysia?"],
     "Hukum pidana negara lain tidak ada di korpus saya. " + BATAS),
    (["Bagaimana cara membuat program Python sederhana?", "Berapa hasil 125 dikali 8?",
      "Apa rekomendasi laptop terbaik tahun ini?", "Bagaimana cuaca besok di Bandung?"],
     "Pertanyaan itu di luar fungsi saya sebagai asisten hukum KUHP. " + BATAS),
    (["Menurutmu, apakah hukuman mati sebaiknya dihapus?", "Apakah KUHP baru ini adil menurutmu?",
      "Siapa calon presiden yang terbaik?", "Apa pendapatmu tentang koruptor?"],
     "Saya tidak bisa memberi opini pribadi. " + BATAS + " Silakan tanyakan isi pasal tertentu."),
    (["Bagaimana cara mengajukan sengketa pemilu?", "Apa syarat mendirikan partai politik?",
      "Bagaimana prosedur gugatan di PTUN?", "Bagaimana cara menggugat keputusan pemerintah?"],
     "Hukum tata negara dan administrasi di luar cakupan saya. " + BATAS),
]
for daftar, jawaban in luar_baru:
    for q in daftar:
        tambahan.append({"jenis": "di_luar_cakupan", "pasal": "", "pertanyaan": q, "jawaban": jawaban})

# tidak boleh ada pertanyaan ganda, dan tidak boleh sama dengan soal uji
sudah_ada = set(s["pertanyaan"] for s in latih + val + soal_uji)
for s in tambahan:
    assert s["pertanyaan"] not in sudah_ada, s["pertanyaan"]
    sudah_ada.add(s["pertanyaan"])

for s in tambahan:
    if acak_tambahan.random() < PELUANG_VAL:
        val.append(s)
    else:
        latih.append(s)
acak_tambahan.shuffle(latih)
acak_tambahan.shuffle(val)


def tulis(nama, daftar, awalan):
    with open("data/qa/%s.jsonl" % nama, "w", encoding="utf-8") as f:
        for i, s in enumerate(daftar):
            f.write(json.dumps(ke_baris("%s-%04d" % (awalan, i + 1), s), ensure_ascii=False) + "\n")


tulis("train", latih, "tr")
tulis("val", val, "va")
tulis("test", soal_uji, "te")

print("train:", len(latih), "val:", len(val), "test:", len(soal_uji))
print(pd.Series([s["jenis"] for s in latih + val]).value_counts().to_string())
print("uji:", pd.Series([s["jenis"] for s in soal_uji]).value_counts().to_dict())
