"""Aplikasi demo Asisten Hukum KUHP Terkini.

Satu pertanyaan dijawab dua model lewat Ollama:
model dasar (Qwen3-4B-Instruct-2507 asli) dan model hasil fine-tune (kuhp-ft).
RAG bisa dinyalakan atau dimatikan.

Setiap pertanyaan dijawab sendiri-sendiri. Riwayat di panel kiri hanya
tampilan di halaman dan tidak dikirim ke model, sama seperti kondisi
saat evaluasi. Riwayat hilang kalau halaman di-refresh.

Jalankan dari folder proyek:
    .venv/bin/python app/app.py
"""
import base64
import copy
import html
import json
import time
import urllib.request
from pathlib import Path

import gradio as gr
from markdown_it import MarkdownIt

from rag import AKAR, Pencari

FOLDER_APP = Path(__file__).resolve().parent
ALAMAT_OLLAMA = "http://localhost:11434"
MODEL_DASAR = "qwen3:4b-instruct-2507-q4_K_M"
MODEL_FT = "kuhp-ft"
MAKS_JAWABAN = 800

# system prompt yang sama dengan yang dipakai saat pelatihan
with open(AKAR / "data/qa/train.jsonl", encoding="utf-8") as f:
    SISTEM = json.loads(f.readline())["messages"][0]["content"]

# Tiga soal pertama di luar cakupan KUHP, paling jelas bedanya saat RAG menyala.
# Sisanya bisa dijawab dari korpus, coba dengan RAG menyala dan mati.
CONTOH = [
    ("Membela diri", "Saya dituduh melakukan tindak pidana, bagaimana cara membela diri?"),
    ("Sanksi narkotika", "Bagaimana sanksi penyalahgunaan narkotika dalam UU Narkotika?"),
    ("Telat lapor SPT", "Apa sanksi telat lapor SPT?"),
    ("Keadaan darurat", "Apa akibatnya terhadap pemidanaan kalau perbuatan terlarang dilakukan karena keadaan darurat?"),
    ("Pembebasan bersyarat", "Kalau narapidana dapat pembebasan bersyarat saat masih punya sisa hukuman penjara 8 bulan, berapa lama masa percobaannya?"),
    ("Berita bohong", "Kalau membuat berita bohong kena hukuman apa?"),
]

pencari = Pencari()
penerjemah = MarkdownIt("commonmark", {"html": False, "breaks": True})

with open(FOLDER_APP / "style.css", encoding="utf-8") as f:
    CSS = f.read()

with open(FOLDER_APP / "assets/ruang-hukum.jpg", "rb") as f:
    GAMBAR = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()

# Satu pendengar klik untuk semua tombol salin di daftar jawaban
JS_SALIN = """
element.addEventListener('click', (e) => {
  const tombol = e.target.closest('.salin')
  if (!tombol) return
  navigator.clipboard.writeText(tombol.dataset.teks).then(() => {
    tombol.textContent = 'Tersalin'
    setTimeout(() => { tombol.textContent = 'Salin' }, 1500)
  })
})
"""

IKON_TIMBANGAN = (
    '<svg viewBox="0 0 48 48" fill="none" stroke="#102641" stroke-width="2.6" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M24 6v32M14 40h20M10 12h28"/>'
    '<path d="M10 12 3 26a7 7 0 0 0 14 0zM38 12l-7 14a7 7 0 0 0 14 0z"/></svg>'
)


def ollama_hidup():
    try:
        with urllib.request.urlopen(ALAMAT_OLLAMA + "/api/tags", timeout=1.5):
            return True
    except Exception:
        return False


def bar_atas(inisial=None):
    if ollama_hidup():
        status = '<span class="titik"></span>Berjalan secara lokal'
    else:
        status = '<span class="titik mati"></span>Ollama belum terhubung'
    kanan = '<div class="status">' + status + "</div>"
    if inisial:
        kanan += '<div class="pemisah"></div><div class="avatar">' + html.escape(inisial) + "</div>"
    return ('<div class="bar-atas"><div class="merek">' + IKON_TIMBANGAN +
            '<span>Asisten Hukum KUHP</span></div><div class="kanan">' + kanan + "</div></div>")


HTML_AWAL = """
<div class="awal-teks">
  <div class="eyebrow">KUHP UU 1/2023 · PERUBAHAN UU 1/2026</div>
  <h1>Asisten Hukum KUHP Terkini</h1>
  <p class="lead">Ajukan satu pertanyaan dan bandingkan jawaban dari dua model berbasis KUHP terkini.</p>
  <p class="fakta">Korpus berisi 625 pasal KUHP (UU 1/2023), perubahan dari UU 1/2026,
  dan tiga putusan Mahkamah Konstitusi.</p>
  <div class="kartu-model">
    <div><b>Qwen3-4B</b><span>Model dasar</span></div>
    <div><b>Qwen3-4B</b><span>Model fine-tune</span></div>
  </div>
</div>
"""

HTML_GAMBAR = '<div class="gambar-hukum"><img src="' + GAMBAR + '" alt="Buku KUHP dan timbangan"></div>'

HTML_KAKI = ('<div class="kaki"><span>Didukung oleh Ollama · Qwen3-4B</span>'
             "<span>Asisten berbasis AI</span></div>")


def tanya_ollama(model, pertanyaan):
    isi = {"model": model, "stream": False,
           "options": {"temperature": 0, "num_predict": MAKS_JAWABAN},
           "messages": [{"role": "system", "content": SISTEM},
                        {"role": "user", "content": pertanyaan}]}
    permintaan = urllib.request.Request(ALAMAT_OLLAMA + "/api/chat", json.dumps(isi).encode(),
                                        {"Content-Type": "application/json"})
    mulai_waktu = time.time()
    with urllib.request.urlopen(permintaan, timeout=300) as r:
        jawaban = json.load(r)["message"]["content"].strip()
    return jawaban, round(time.time() - mulai_waktu, 1)


def kartu(judul, sub, kelas, jawaban, detik):
    if jawaban is None:
        isi = '<p class="menunggu">Menunggu giliran...</p>'
        kaki = "<span></span><span></span>"
    elif jawaban == "":
        isi = '<p class="menunggu">Sedang menjawab...</p>'
        kaki = "<span></span><span></span>"
    else:
        isi = penerjemah.render(jawaban)
        kaki = ("<span>" + str(detik).replace(".", ",") + " detik</span>" +
                '<button class="salin" data-teks="' + html.escape(jawaban, quote=True) + '">Salin</button>')
    return ('<div class="kartu ' + kelas + '"><h3>' + judul + '</h3><div class="sub">' + sub +
            '</div><div class="isi">' + isi + '</div><div class="kaki-kartu">' + kaki + "</div></div>")


def html_umpan(nama, giliran):
    if not giliran:
        return '<div class="kosong">Pilih contoh di bawah atau ketik pertanyaanmu.</div>'
    potongan = []
    for g in giliran:
        rag = "RAG nyala" if g["rag"] else "RAG mati"
        info = '<div class="pasal-info"><span>' + rag + "</span>"
        for p in g["pasal"]:
            info += '<span class="chip">' + html.escape(p) + "</span>"
        info += "</div>"
        potongan.append(
            '<div class="giliran"><div class="gelembung">' + html.escape(g["tanya"]) + "</div>" +
            '<div class="salam">Oke ' + html.escape(nama) + ", ini jawaban kedua model.</div>" +
            '<div class="pasangan">' +
            kartu("Model dasar", "Qwen3-4B · Base", "", g["dasar"], g["detik_dasar"]) +
            kartu("Model fine-tune", "Qwen3-4B · Fine-tune", "ft", g["ft"], g["detik_ft"]) +
            "</div>" + info + "</div>")
    return "".join(potongan)


def mulai(nama):
    nama = nama.strip()[:40]
    if nama == "":
        nama = "teman"
    sapaan = ('<div class="sapaan"><h2>Hai, ' + html.escape(nama) + "!</h2>"
              "<p>Tanyakan sesuatu tentang KUHP terkini.</p></div>")
    semua = [{"judul": "", "giliran": []}]
    return (nama, bar_atas(nama[0].upper()), sapaan, semua, 0, html_umpan(nama, []),
            gr.update(visible=False), gr.update(visible=True))


def kirim(pesan, semua, aktif, pakai_rag, nama):
    pesan = pesan.strip()
    semua = copy.deepcopy(semua)
    if pesan == "" or not semua:
        yield html_umpan(nama, semua[aktif]["giliran"] if semua else []), semua, ""
        return
    percakapan = semua[aktif]
    if percakapan["judul"] == "":
        percakapan["judul"] = pesan[:30] + ("..." if len(pesan) > 30 else "")
    kiriman = pesan
    pasal = []
    if pakai_rag:
        urutan = pencari.cari(pesan)
        kiriman = pencari.buat_pesan(pesan, urutan)
        pasal = [pencari.nama_pasal[i] for i in urutan]
    g = {"tanya": pesan, "rag": bool(pakai_rag), "pasal": pasal,
         "dasar": "", "ft": None, "detik_dasar": 0, "detik_ft": 0}
    percakapan["giliran"].append(g)
    yield html_umpan(nama, percakapan["giliran"]), semua, ""
    g["dasar"], g["detik_dasar"] = tanya_ollama(MODEL_DASAR, kiriman)
    g["ft"] = ""
    yield html_umpan(nama, percakapan["giliran"]), semua, ""
    g["ft"], g["detik_ft"] = tanya_ollama(MODEL_FT, kiriman)
    yield html_umpan(nama, percakapan["giliran"]), semua, ""


def percakapan_baru(semua, aktif, nama):
    semua = copy.deepcopy(semua)
    if not semua[aktif]["giliran"]:
        return semua, aktif, html_umpan(nama, [])
    semua.append({"judul": "", "giliran": []})
    return semua, len(semua) - 1, html_umpan(nama, [])


def buat_pilihan(nomor):
    def pilih():
        return nomor
    return pilih


def buat_isian(teks):
    def isi():
        return teks
    return isi


def tampil_riwayat(semua, aktif, nama):
    return html_umpan(nama, semua[aktif]["giliran"])


with gr.Blocks(title="Asisten Hukum KUHP Terkini") as demo:
    nama_pengguna = gr.State("")
    semua_percakapan = gr.State([])
    indeks_aktif = gr.State(0)

    # Layar awal: form di kiri, gambar di kanan
    with gr.Column(visible=True) as layar_awal:
        bar_awal = gr.HTML(bar_atas())
        with gr.Row(elem_id="awal-baris"):
            with gr.Column(scale=5):
                gr.HTML(HTML_AWAL)
                kotak_nama = gr.Textbox(label="Nama Anda", placeholder="Masukkan nama Anda", max_lines=1)
                tombol_mulai = gr.Button("Mulai percakapan  →", variant="primary", elem_id="tombol-mulai")
            with gr.Column(scale=6):
                gr.HTML(HTML_GAMBAR)
        gr.HTML(HTML_KAKI)

    # Layar chat: riwayat di kiri, jawaban dua kartu di kanan
    with gr.Column(visible=False) as layar_chat:
        bar_chat = gr.HTML()
        with gr.Row(elem_id="badan"):
            with gr.Column(elem_id="samping", scale=0):
                tombol_baru = gr.Button("+  Percakapan baru", variant="primary", elem_id="tombol-baru")
                gr.HTML('<div class="judul-samping">Riwayat percakapan</div>')

                @gr.render(inputs=[semua_percakapan, indeks_aktif])
                def daftar_riwayat(semua, aktif):
                    for i, c in enumerate(semua):
                        kelas = ["riwayat-item"] + (["aktif"] if i == aktif else [])
                        tombol = gr.Button(c["judul"] or "Percakapan baru", elem_classes=kelas)
                        tombol.click(buat_pilihan(i), None, indeks_aktif).then(
                            tampil_riwayat, [semua_percakapan, indeks_aktif, nama_pengguna], umpan)

                gr.HTML('<div class="kaki-samping">Didukung oleh Ollama</div>')
            with gr.Column(elem_id="utama", scale=1):
                with gr.Row():
                    sapaan_html = gr.HTML()
                    rag = gr.Checkbox(label="Pakai RAG", info="Ambil teks pasal", value=True, elem_id="rag-toggle")
                umpan = gr.HTML(html_umpan("", []), elem_id="umpan", js_on_load=JS_SALIN, autoscroll=True)
                gr.HTML('<div class="contoh-judul">Contoh pertanyaan</div>')
                tombol_contoh = []
                with gr.Row(elem_id="baris-contoh"):
                    for label, teks in CONTOH:
                        tombol_contoh.append((gr.Button(label, elem_classes=["chip-contoh"], size="sm"), teks))
                with gr.Row(elem_id="baris-tanya"):
                    kotak = gr.Textbox(show_label=False, placeholder="Ketik pertanyaan tentang KUHP...",
                                       lines=1, max_lines=3, scale=6)
                    tombol_tanya = gr.Button("↑  Tanyakan", variant="primary", scale=1)
                gr.HTML('<div class="peringatan">Asisten berbasis AI. Verifikasi jawaban dengan sumber hukum resmi.</div>')

    for tombol, teks in tombol_contoh:
        tombol.click(buat_isian(teks), None, kotak)

    demo.load(lambda: bar_atas(), None, bar_awal)
    keluaran_mulai = [nama_pengguna, bar_chat, sapaan_html, semua_percakapan, indeks_aktif, umpan,
                      layar_awal, layar_chat]
    tombol_mulai.click(mulai, kotak_nama, keluaran_mulai)
    kotak_nama.submit(mulai, kotak_nama, keluaran_mulai)

    masukan_kirim = [kotak, semua_percakapan, indeks_aktif, rag, nama_pengguna]
    keluaran_kirim = [umpan, semua_percakapan, kotak]
    tombol_tanya.click(kirim, masukan_kirim, keluaran_kirim)
    kotak.submit(kirim, masukan_kirim, keluaran_kirim)
    tombol_baru.click(percakapan_baru, [semua_percakapan, indeks_aktif, nama_pengguna],
                      [semua_percakapan, indeks_aktif, umpan])

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", css=CSS)
