#!/usr/bin/env python3
"""Tratamento com IA para fotos tiradas em casa (cabide na parede, chão, tapete).

O script fotos/tratar_fotos.py funciona bem para os prints do Google Fotos,
em que a peça já está num quadrado claro. Fotos reais têm parede, piso e
cabide, e peças brancas em parede branca somem com o corte por cor. Aqui o
fundo sai com um modelo de recorte (BiRefNet, via rembg).

Para cada foto:
  1. corrige a rotação (EXIF + giro manual da lista em giros.json);
  2. tira o fundo com o modelo (vira transparente);
  3. descarta pedacinhos soltos (menos de 3% da maior parte);
  4. recorta justo na peça, com uma folga de 3%, maior lado 720 px;
  5. salva em WebP com fundo transparente.

Pode ler fotos soltas de uma pasta ou o pacote que o app gera em
"Enviar fotos para tratamento" (profile/photoExport). No modo pacote, a saída
é o JSON que o app lê em "Aplicar fotos tratadas" (profile/photoImport):
  { "<id da peça>": { "old": "<foto atual>", "type": "image/webp", "b64": "..." } }

Exemplos:
  pip install -r fotos/requirements-ia.txt
  python fotos/tratar_fotos_ia.py pasta  --entrada originais/ --saida tratadas/ --girar fotos/giros.json
  python fotos/tratar_fotos_ia.py pacote --entrada export.json --saida import.json --girar fotos/giros.json

giros.json: { "<id da peça ou nome do arquivo sem extensão>": 90 }, graus no
sentido horário (90, 180 ou 270).

O modelo birefnet-general usa uns 4 GB de memória em fotos grandes. Se o
processo for encerrado por falta de memória, rode com --uma-por-vez, que
trata cada foto num processo separado.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

EXTENSOES = {".jpg", ".jpeg", ".png", ".webp"}
MODELO = "birefnet-general"


def girar(img: Image.Image, graus: int) -> Image.Image:
    graus %= 360
    return img.rotate(-graus, expand=True) if graus else img


def limpar(cut: Image.Image, minimo: float = 0.03) -> Image.Image:
    """Mantém só as partes grandes da máscara (tira manchas soltas do fundo)."""
    arr = np.array(cut)
    m = arr[..., 3] > 128
    rot, n = ndimage.label(m)
    if n > 1:
        areas = ndimage.sum(m, rot, range(1, n + 1))
        manter = [i + 1 for i, a in enumerate(areas) if a >= minimo * areas.max()]
        keep = ndimage.binary_dilation(np.isin(rot, manter), iterations=3)
        arr[..., 3] = np.where(keep, arr[..., 3], 0)
    return Image.fromarray(arr)


def recortar(cut: Image.Image, folga: float = 0.03, lado_max: int = 720) -> Image.Image:
    bb = cut.getbbox()
    if bb:
        x0, y0, x1, y1 = bb
        p = int(folga * max(x1 - x0, y1 - y0))
        cut = cut.crop((max(0, x0 - p), max(0, y0 - p), min(cut.width, x1 + p), min(cut.height, y1 + p)))
    cut.thumbnail((lado_max, lado_max))
    return cut


def tratar(img: Image.Image, sessao, giro: int = 0) -> Image.Image:
    from rembg import remove
    img = girar(ImageOps.exif_transpose(img).convert("RGB"), giro)
    cut = remove(img, session=sessao, post_process_mask=True)
    return recortar(limpar(cut))


def webp(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=88, method=6)
    return buf.getvalue()


def sessao(modelo: str):
    from rembg import new_session
    return new_session(modelo)


def cmd_pasta(a, giros):
    s = sessao(a.modelo)
    saida = Path(a.saida)
    saida.mkdir(parents=True, exist_ok=True)
    for f in sorted(Path(a.entrada).iterdir()):
        if f.suffix.lower() not in EXTENSOES:
            continue
        destino = saida / (f.stem + ".webp")
        if a.pular_prontas and destino.exists():
            continue
        if a.uma_por_vez:
            subprocess.run([sys.executable, __file__, "uma", "--entrada", str(f), "--saida", str(destino),
                            "--giro", str(giros.get(f.stem, 0)), "--modelo", a.modelo], check=True)
        else:
            destino.write_bytes(webp(tratar(Image.open(f), s, giros.get(f.stem, 0))))
        print(f.name, "->", destino.name, flush=True)


def cmd_uma(a):
    Path(a.saida).write_bytes(webp(tratar(Image.open(a.entrada), sessao(a.modelo), a.giro)))


def cmd_pacote(a, giros):
    dados = json.loads(Path(a.entrada).read_text())
    s = sessao(a.modelo)
    saida = {}
    for pid, it in dados.items():
        img = Image.open(io.BytesIO(base64.b64decode(it["b64"])))
        out = webp(tratar(img, s, giros.get(pid, 0)))
        saida[pid] = {"old": it["photo"], "type": "image/webp", "b64": base64.b64encode(out).decode()}
        print(pid, flush=True)
    Path(a.saida).write_text(json.dumps(saida))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", choices=["pasta", "pacote", "uma"])
    ap.add_argument("--entrada", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--girar", help="JSON com giros manuais, em graus no sentido horário")
    ap.add_argument("--giro", type=int, default=0, help=argparse.SUPPRESS)
    ap.add_argument("--modelo", default=MODELO, help="modelo do rembg (padrão: birefnet-general)")
    ap.add_argument("--uma-por-vez", action="store_true", help="um processo por foto, para economizar memória")
    ap.add_argument("--pular-prontas", action="store_true", help="não refaz fotos que já estão na saída")
    a = ap.parse_args()
    giros = json.loads(Path(a.girar).read_text()) if a.girar else {}
    if a.modo == "pasta":
        cmd_pasta(a, giros)
    elif a.modo == "uma":
        cmd_uma(a)
    else:
        cmd_pacote(a, giros)


if __name__ == "__main__":
    main()
