"""Testes com um print falso do Google Fotos: título em cima, quadrado cinza, peça no meio."""
import base64
import io
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import tratar_fotos as tf


def print_falso(cor_peca=(40, 80, 200)):
    img = Image.new("RGB", (380, 500), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 0, 250, 30), fill=(10, 10, 10))                       # título "Todas (16)"
    d.rounded_rectangle((30, 60, 350, 480), radius=14, outline=(222, 222, 222), width=2)  # quadrado
    d.rectangle((120, 150, 260, 400), fill=cor_peca)                       # a peça (alta e estreita)
    d.rectangle((0, 300, 8, 360), fill=(220, 30, 40))                      # pedaço da vizinha
    return img


class TestTratamento(unittest.TestCase):
    def setUp(self):
        self.cfg = tf.Ajustes(margem=0)

    def test_acha_quadrado_e_recorta_peca(self):
        res = tf.tratar(print_falso(), self.cfg)
        self.assertTrue(res.achou_quadrado)
        w, h = res.imagem.size
        self.assertAlmostEqual(w / h, 140 / 250, delta=0.06)
        arr = np.asarray(res.imagem)
        # nada do título (preto) nem da vizinha (vermelho) sobrou
        visivel = arr[arr[..., 3] > 0][:, :3]
        self.assertFalse(((visivel < 30).all(axis=1)).any())
        self.assertFalse(((visivel[:, 0] > 180) & (visivel[:, 1] < 80)).any())

    def test_fundo_transparente(self):
        img = Image.new("RGB", (300, 300), (255, 255, 255))
        ImageDraw.Draw(img).ellipse((60, 60, 240, 240), fill=(200, 30, 120))
        res = tf.tratar(img, tf.Ajustes(margem=0.1))
        alfa = np.asarray(res.imagem)[..., 3]
        self.assertEqual(alfa[0, 0], 0)
        self.assertEqual(alfa[alfa.shape[0] // 2, alfa.shape[1] // 2], 255)

    def test_peca_branca_nao_some(self):
        img = Image.new("RGB", (300, 300), (255, 255, 255))
        d = ImageDraw.Draw(img)
        d.rectangle((80, 60, 220, 240), fill=(243, 243, 241), outline=(150, 150, 150), width=2)
        res = tf.tratar(img, tf.Ajustes(margem=0))
        alfa = np.asarray(res.imagem)[..., 3]
        self.assertGreater((alfa > 0).mean(), 0.9)

    def test_giro_manual(self):
        res = tf.tratar(print_falso(), self.cfg, giro=90)
        w, h = res.imagem.size
        self.assertGreater(w, h)  # a peça alta ficou deitada

    def test_jpeg_tem_fundo_branco(self):
        res = tf.tratar(print_falso(), tf.Ajustes(formato="jpeg"))
        dados, tipo = tf.salvar_bytes(res, tf.Ajustes(formato="jpeg"))
        self.assertEqual(tipo, "image/jpeg")
        self.assertEqual(Image.open(io.BytesIO(dados)).mode, "RGB")

    def test_pacote_ida_e_volta(self):
        buf = io.BytesIO()
        print_falso().save(buf, "JPEG")
        b64 = base64.b64encode(buf.getvalue()).decode()
        with tempfile.TemporaryDirectory() as t:
            ent, sai, man = Path(t, "export.json"), Path(t, "import.json"), Path(t, "manter.json")
            ent.write_text(json.dumps({"p1": {"photo": "a1", "type": "image/jpeg", "b64": b64},
                                       "p2": {"photo": "a2", "type": "image/jpeg", "b64": b64}}))
            man.write_text(json.dumps(["p2"]))
            self.assertEqual(tf.main(["pacote", "--entrada", str(ent), "--saida", str(sai), "--manter", str(man)]), 0)
            out = json.loads(sai.read_text())
            self.assertEqual(out["p1"]["old"], "a1")
            self.assertEqual(out["p1"]["type"], "image/png")
            Image.open(io.BytesIO(base64.b64decode(out["p1"]["b64"]))).verify()
            self.assertEqual(out["p2"], {"old": "a2", "keep": True})
            self.assertTrue(sai.with_suffix(".folha.jpg").exists())


if __name__ == "__main__":
    unittest.main()
