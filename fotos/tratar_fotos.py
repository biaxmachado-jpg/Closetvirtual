#!/usr/bin/env python3
"""Tratamento das fotos das peças do Closet Virtual.

Para cada foto:
  1. corrige a rotação (EXIF do celular + giros manuais de uma lista);
  2. acha o quadrado cinza de cantos arredondados do Google Fotos e recorta
     só o que está dentro dele, jogando fora títulos ("Todas (16)"), abas,
     botões e pedaços das peças vizinhas;
  3. tira a moldura cinza do quadrado;
  4. tira o fundo claro (vira transparente) e recorta justo na peça;
  5. salva em PNG com fundo transparente (ou JPEG com fundo branco).

Funciona com uma pasta de fotos soltas ou com o pacote JSON que o app gera
no botão "Enviar fotos para tratamento" (profile/photoExport). No modo
pacote, a saída é o JSON que o app lê em "Aplicar fotos tratadas"
(profile/photoImport).

Exemplos:
  python fotos/tratar_fotos.py pasta --entrada fotos_originais --saida fotos_tratadas
  python fotos/tratar_fotos.py pacote --entrada export.json --saida import.json
  python fotos/tratar_fotos.py pacote --entrada export.json --saida import.json --girar giros.json
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage

EXTENSOES = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".bmp"}


@dataclass
class Ajustes:
    lado_max: int = 720          # maior lado da foto final, em pixels
    branco: int = 244            # pixel com todos os canais acima disso conta como fundo
    borda_forte: int = 14        # contraste local que segura o fundo (contorno da peça)
    tolerancia_cor: int = 18     # diferença máxima entre canais para ainda ser "cinza/branco"
    margem: float = 0.04         # folga em volta da peça, fração do maior lado
    formato: str = "png"         # "png" (fundo transparente) ou "jpeg" (fundo branco)
    sem_fundo: bool = True       # False mantém o fundo original dentro do quadrado


@dataclass
class Resultado:
    imagem: Image.Image
    achou_quadrado: bool
    area_peca: float             # fração da área do quadrado ocupada pela peça
    giro: int

    @property
    def suspeita(self) -> bool:
        """Quando vale a pena olhar a foto com calma antes de aplicar."""
        return self.area_peca < 0.05 or self.area_peca > 0.97


# ---------- 1. rotação ----------

def girar(img: Image.Image, graus: int) -> Image.Image:
    """Gira no sentido horário (90, 180, 270)."""
    graus %= 360
    if graus == 0:
        return img
    return img.rotate(-graus, expand=True)


# ---------- 2. quadrado cinza do Google Fotos ----------

def _linhas_cinza(arr: np.ndarray, cfg: Ajustes) -> np.ndarray:
    """Pixels da moldura: cinza claro, sem cor, mais escuro que o fundo branco."""
    a = arr.astype(np.int16)
    mx, mn = a.max(axis=2), a.min(axis=2)
    return (mx - mn <= cfg.tolerancia_cor) & (mn >= 150) & (mx <= 242)


def _maior_sequencia(mask_1d: np.ndarray) -> int:
    if not mask_1d.any():
        return 0
    d = np.diff(np.concatenate(([0], mask_1d.astype(np.int8), [0])))
    ini, fim = np.where(d == 1)[0], np.where(d == -1)[0]
    return int((fim - ini).max())


def achar_quadrado(arr: np.ndarray, cfg: Ajustes) -> tuple[int, int, int, int] | None:
    """Devolve (x0, y0, x1, y1) do lado de dentro do quadrado que contém o centro."""
    h, w = arr.shape[:2]
    cinza = _linhas_cinza(arr, cfg)
    linhas = np.array([_maior_sequencia(cinza[y]) for y in range(h)])
    colunas = np.array([_maior_sequencia(cinza[:, x]) for x in range(w)])
    hor = np.where(linhas >= 0.35 * w)[0]
    ver = np.where(colunas >= 0.35 * h)[0]
    cy, cx = h // 2, w // 2
    cima = hor[hor < cy].max() if (hor < cy).any() else None
    baixo = hor[hor > cy].min() if (hor > cy).any() else None
    esq = ver[ver < cx].max() if (ver < cx).any() else None
    dir_ = ver[ver > cx].min() if (ver > cx).any() else None
    if sum(v is not None for v in (cima, baixo, esq, dir_)) < 2:
        return None
    # lado que não apareceu (quadrado cortado pela borda do print) vai até a borda
    x0 = (esq + 1) if esq is not None else 0
    x1 = dir_ if dir_ is not None else w
    y0 = (cima + 1) if cima is not None else 0
    y1 = baixo if baixo is not None else h
    if (x1 - x0) < 0.3 * w or (y1 - y0) < 0.3 * h:
        return None
    return int(x0), int(y0), int(x1), int(y1)


# ---------- 3 e 4. moldura e fundo ----------

def mascara_peca(arr: np.ndarray, cfg: Ajustes) -> np.ndarray:
    """True onde está a peça. O fundo é o claro ligado às bordas."""
    a = arr.astype(np.int16)
    mx, mn = a.max(axis=2), a.min(axis=2)
    claro = (mn >= cfg.branco) & (mx - mn <= cfg.tolerancia_cor)
    claro |= _linhas_cinza(arr, cfg)  # restos da moldura e dos cantos arredondados
    # o fundo não atravessa o contorno da peça: peças brancas não "vazam" para o fundo
    lum = a.mean(axis=2)
    contraste = ndimage.maximum_filter(lum, 3) - ndimage.minimum_filter(lum, 3)
    claro &= ~ndimage.binary_dilation(contraste > cfg.borda_forte) | (mn >= 252)
    rot, _ = ndimage.label(claro)
    bordas = np.unique(np.concatenate((rot[0], rot[-1], rot[:, 0], rot[:, -1])))
    fundo = np.isin(rot, bordas[bordas > 0])
    peca = ~fundo
    # limpa riscos finos (moldura, antisserrilhado) e fecha buracos pequenos
    peca = ndimage.binary_opening(peca, iterations=2)
    peca = ndimage.binary_closing(peca, iterations=2)
    rot, n = ndimage.label(peca)
    if n == 0:
        return peca
    areas = ndimage.sum(peca, rot, index=range(1, n + 1))
    manter = [i + 1 for i, s in enumerate(areas) if s >= 0.02 * areas.max()]
    peca = np.isin(rot, manter)
    return peca


def tratar(img: Image.Image, cfg: Ajustes, giro: int = 0) -> Resultado:
    img = ImageOps.exif_transpose(img).convert("RGB")
    img = girar(img, giro)
    arr = np.asarray(img)

    caixa = achar_quadrado(arr, cfg)
    if caixa:
        x0, y0, x1, y1 = caixa
        borda = max(3, round(0.012 * max(x1 - x0, y1 - y0)))  # tira a moldura e os cantos
        arr = arr[y0 + borda:y1 - borda, x0 + borda:x1 - borda]

    peca = mascara_peca(arr, cfg)
    area = float(peca.mean()) if peca.size else 0.0
    if not peca.any():
        peca = np.ones(arr.shape[:2], bool)

    ys, xs = np.where(peca)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgba = np.dstack([arr, np.where(peca, 255, 0).astype(np.uint8)])[y0:y1, x0:x1]
    if not cfg.sem_fundo:
        rgba[..., 3] = 255
    recorte = Image.fromarray(rgba, "RGBA")

    m = round(cfg.margem * max(recorte.size))
    final = Image.new("RGBA", (recorte.width + 2 * m, recorte.height + 2 * m), (0, 0, 0, 0))
    final.paste(recorte, (m, m))
    final.thumbnail((cfg.lado_max, cfg.lado_max), Image.LANCZOS)
    if cfg.formato == "jpeg":
        fundo = Image.new("RGB", final.size, (255, 255, 255))
        fundo.paste(final, mask=final.split()[3])
        final = fundo
    return Resultado(final, bool(caixa), area, giro % 360)


def salvar_bytes(res: Resultado, cfg: Ajustes) -> tuple[bytes, str]:
    buf = io.BytesIO()
    if cfg.formato == "jpeg":
        res.imagem.save(buf, "JPEG", quality=86, optimize=True)
        return buf.getvalue(), "image/jpeg"
    res.imagem.save(buf, "PNG", optimize=True)
    return buf.getvalue(), "image/png"


# ---------- folha de contato para revisar ----------

def folha_de_contato(itens: list[tuple[str, Image.Image]], destino: Path, lado: int = 180) -> None:
    """Grade com as fotos tratadas, para achar de olho as que ficaram tortas ou erradas."""
    if not itens:
        return
    cols = 8
    linhas = (len(itens) + cols - 1) // cols
    folha = Image.new("RGB", (cols * lado, linhas * (lado + 16)), (238, 236, 242))
    d = ImageDraw.Draw(folha)
    for i, (nome, im) in enumerate(itens):
        x, y = (i % cols) * lado, (i // cols) * (lado + 16)
        t = im.copy()
        t.thumbnail((lado - 8, lado - 8))
        folha.paste(t, (x + (lado - t.width) // 2, y + (lado - t.height) // 2), t if t.mode == "RGBA" else None)
        d.text((x + 4, y + lado), nome[:26], fill=(40, 30, 60))
    folha.save(destino, "JPEG", quality=80)


# ---------- modos ----------

def ler_giros(caminho: str | None) -> dict[str, int]:
    """JSON {"id_ou_nome_do_arquivo": 90|180|270}."""
    if not caminho:
        return {}
    return {str(k): int(v) for k, v in json.loads(Path(caminho).read_text()).items()}


def modo_pasta(a: argparse.Namespace, cfg: Ajustes) -> int:
    ent, sai = Path(a.entrada), Path(a.saida)
    sai.mkdir(parents=True, exist_ok=True)
    giros = ler_giros(a.girar)
    ext = ".jpg" if cfg.formato == "jpeg" else ".png"
    revisar, folha = [], []
    arquivos = sorted(p for p in ent.iterdir() if p.suffix.lower() in EXTENSOES)
    for p in arquivos:
        try:
            res = tratar(Image.open(p), cfg, giros.get(p.name, giros.get(p.stem, 0)))
        except Exception as e:  # foto corrompida não para o lote
            print(f"ERRO {p.name}: {e}", file=sys.stderr)
            continue
        dados, _ = salvar_bytes(res, cfg)
        (sai / (p.stem + ext)).write_bytes(dados)
        folha.append((p.stem, res.imagem))
        if res.suspeita or not res.achou_quadrado:
            revisar.append(p.name)
    folha_de_contato(folha, sai / "_folha_de_contato.jpg")
    print(f"{len(folha)} de {len(arquivos)} fotos tratadas em {sai}")
    if revisar:
        print("Vale conferir:", ", ".join(revisar))
    return 0


def modo_pacote(a: argparse.Namespace, cfg: Ajustes) -> int:
    """Lê o(s) pacote(s) do app e escreve o pacote de volta.

    Entrada: {id_da_peca: {"photo": asset, "type": "image/jpeg", "b64": "..."}}
    Saída:   {id_da_peca: {"old": asset, "type": "image/png", "b64": "..."}}
             ou {"old": asset, "keep": true} para manter a foto como está.
    """
    pacote: dict = {}
    for caminho in a.entrada.split(","):
        pacote.update(json.loads(Path(caminho).read_text()))
    giros = ler_giros(a.girar)
    manter = set(json.loads(Path(a.manter).read_text())) if a.manter else set()
    saida, folha, revisar = {}, [], []
    for pid, it in pacote.items():
        if pid in manter:
            saida[pid] = {"old": it["photo"], "keep": True}
            continue
        try:
            img = Image.open(io.BytesIO(base64.b64decode(it["b64"])))
            res = tratar(img, cfg, giros.get(pid, 0))
        except Exception as e:
            print(f"ERRO {pid}: {e}", file=sys.stderr)
            continue
        dados, tipo = salvar_bytes(res, cfg)
        saida[pid] = {"old": it["photo"], "type": tipo, "b64": base64.b64encode(dados).decode()}
        folha.append((pid, res.imagem))
        if res.suspeita or not res.achou_quadrado:
            revisar.append(pid)
    Path(a.saida).write_text(json.dumps(saida))
    folha_de_contato(folha, Path(a.saida).with_suffix(".folha.jpg"))
    print(f"{len(saida)} de {len(pacote)} peças no pacote {a.saida}")
    if revisar:
        print("Vale conferir:", ", ".join(revisar))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Tira fundo, títulos e moldura cinza das fotos das peças.")
    ap.add_argument("modo", choices=["pasta", "pacote"])
    ap.add_argument("--entrada", required=True, help="pasta de fotos, ou pacote(s) JSON separados por vírgula")
    ap.add_argument("--saida", required=True, help="pasta de saída, ou arquivo JSON de saída")
    ap.add_argument("--girar", help='JSON {"id": 90|180|270} com giros manuais (sentido horário)')
    ap.add_argument("--manter", help='JSON ["id", ...] de peças cuja foto deve ficar como está')
    ap.add_argument("--formato", choices=["png", "jpeg"], default="png")
    ap.add_argument("--lado-max", type=int, default=720)
    ap.add_argument("--manter-fundo", action="store_true", help="só recorta, sem deixar o fundo transparente")
    a = ap.parse_args(argv)
    cfg = Ajustes(lado_max=a.lado_max, formato=a.formato, sem_fundo=not a.manter_fundo)
    return modo_pasta(a, cfg) if a.modo == "pasta" else modo_pacote(a, cfg)


if __name__ == "__main__":
    sys.exit(main())
