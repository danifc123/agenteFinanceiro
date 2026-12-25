"""Monta um GIF otimizado a partir de quadros f0000.png, f0001.png... (saída do render_frames.js).

Uso: python make_gif.py <pasta-quadros> <saida.gif> <fps> <cores>   (ex.: ... 10 64)
Paleta global (amostra de todos os quadros), sem dither, laço infinito. Quadros idênticos em sequência
são fundidos num só com a duração somada (o GIF fica muito menor nos trechos parados).
Requer Pillow (instale em pasta temporária ou venv local, nunca global).
"""
import glob
import os
import sys

from PIL import Image, ImageChops

d, out, fps, ncol = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
files = sorted(glob.glob(d + "/f*.png"))
imgs = [Image.open(f).convert("RGB") for f in files]
w, h = imgs[0].size
step = max(1, len(imgs) // 14)
sample = imgs[::step]
mont = Image.new("RGB", (w, h * len(sample)))
for i, im in enumerate(sample):
    mont.paste(im, (0, i * h))
pal = mont.quantize(colors=ncol, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
frames, durs = [], []
base = int(1000 / fps)
anterior = None
for im in imgs:
    if anterior is not None and ImageChops.difference(im, anterior).getbbox() is None:
        durs[-1] += base
        continue
    frames.append(im.quantize(palette=pal, dither=Image.Dither.NONE))
    durs.append(base)
    anterior = im
frames[0].save(out, save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=False, disposal=1)
print(os.path.basename(out), len(imgs), "quadros ->", len(frames), "únicos,", os.path.getsize(out) // 1024, "KB")
