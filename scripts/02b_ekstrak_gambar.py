import io
import os
import sys
from pypdf import PdfReader
from PIL import Image

# Simpan halaman PDF hasil pindai sebagai gambar PNG untuk OCR.
# Pemakaian: python scripts/02b_ekstrak_gambar.py file.pdf halaman_awal halaman_akhir folder_tujuan

pdf, awal, akhir, tujuan = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
os.makedirs(tujuan, exist_ok=True)
reader = PdfReader(pdf)
for i in range(awal - 1, min(akhir, len(reader.pages))):
    gambar = reader.pages[i].images[0]
    Image.open(io.BytesIO(gambar.data)).convert("L").save("%s/p%03d.png" % (tujuan, i + 1))
print("selesai")
