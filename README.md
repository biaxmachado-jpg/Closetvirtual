# Closet Virtual

Guarda-roupa pessoal com o Claude. Funciona como uma página (Artifact) no claude.ai:
não precisa de servidor nem de chave de API, e os dados ficam guardados na própria página,
visíveis só para a dona.

App publicado: https://claude.ai/artifact/R4sEkrMeJu1x2P79sqEZvG

## O que faz

- **Armário**: suba fotos das peças (inclusive fotos de looks inteiros). O Claude identifica cada peça,
  recorta a foto e cria a ficha (nome, categoria, subgrupo, cores, tecido, estações, formalidade, estilo).
  Busca, categorias com subgrupos (manga curta, blusas, calças, saias, tênis, salto…) e álbuns próprios.
- **Prints do Google Fotos**: suba prints da tela de Itens do guarda-roupa do Google Fotos. O Claude separa
  cada quadrado em uma peça e pula as que você já tem.
- **Estou numa loja**: foto de uma peça na loja → o que você já tem de parecido, com o que combina e se está na sua cartela.
- **Looks**: peça um look em texto ("jantar de sexta, friozinho") e receba combinações com as suas peças.
  Looks salvos podem ser organizados em álbuns.
- **Inspirações**: catálogo de prints do Instagram/Pinterest. Para cada um, o Claude mostra os equivalentes no seu armário, monta looks e diz o que falta.
- **Mala**: viagens com destino, datas, tipo e estação; roupas, looks e checklist com progresso. O Claude pode montar a mala.
- **Dossiê**: biotipo, estilos e cartela de cores, usados pelo Claude nos looks, nas malas e na loja.
- **Tratamento de fotos**: envia as fotos das peças para tratamento e aplica as fotos tratadas (veja abaixo).

## Estrutura

```
app/closet.html            o app inteiro (HTML, CSS e JS, sem dependências)
fotos/tratar_fotos.py      script que trata as fotos das peças
fotos/test_tratar_fotos.py testes do script
fotos/requirements.txt     dependências do script (Pillow, NumPy, SciPy)
```

## Rodar o app

O app é feito para rodar como Artifact no claude.ai. Lá ele usa três capacidades da página:
`db` (catálogo, looks, malas e dossiê), `assets` (fotos) e `sample` (o Claude, com visão).

Para ver o app no seu computador:

```bash
python3 -m http.server 8000 -d app
# abra http://localhost:8000/closet.html
```

Fora do claude.ai ele abre em **modo de visualização**: dá para navegar pelas abas e ver o layout,
mas não salva peças nem chama o Claude.

Para publicar uma mudança, edite `app/closet.html` e publique de novo no mesmo Artifact
(peça ao Claude: "publique app/closet.html no Closet Virtual").

## Tratamento das fotos

As fotos que vêm dos prints do Google Fotos chegam com sobras: título da tela ("Todas (16)"),
o quadrado cinza de cantos arredondados, pedaços das peças vizinhas, fundo branco e,
às vezes, a foto deitada ou de cabeça para baixo. O script `fotos/tratar_fotos.py` faz, em cada foto:

1. **Rotação**: aplica a orientação do celular (EXIF) e os giros manuais que você passar em `--girar`.
2. **Quadrado do Google Fotos**: acha as linhas cinza do quadrado que contém o centro da foto e
   recorta só o lado de dentro. Isso joga fora títulos, abas, botões e as peças vizinhas.
3. **Moldura cinza**: tira a borda e os cantos arredondados do quadrado.
4. **Fundo**: o fundo claro ligado às bordas vira transparente. O contorno da peça segura o fundo,
   então peças brancas não somem. Depois recorta justo na peça, com uma folga pequena.
5. **Saída**: PNG com fundo transparente, maior lado 720 px (ou JPEG com fundo branco, com `--formato jpeg`).

Ao terminar, o script gera uma **folha de contato** (uma grade com todas as fotos tratadas) e lista
as fotos que vale conferir: as em que não achou o quadrado e as em que a peça ficou pequena demais
ou ocupou a foto inteira.

### Instalar

```bash
python3 -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r fotos/requirements.txt
```

### Usar com uma pasta de fotos

```bash
python3 fotos/tratar_fotos.py pasta --entrada minhas_fotos --saida fotos_tratadas
```

Cria uma foto `.png` por foto de entrada e `fotos_tratadas/_folha_de_contato.jpg`.

### Usar com o app (pacote de fotos)

1. No app, aba **Armário**, toque em **Enviar fotos para tratamento**. O app junta as fotos ainda não
   tratadas em pacotes JSON e guarda a lista em `profile/photoExport`.
2. Peça ao Claude para baixar os pacotes (os ids estão em `profile/photoExport.bundles`) e rode:

   ```bash
   python3 fotos/tratar_fotos.py pacote --entrada export.json --saida import.json
   ```

   Vários pacotes: `--entrada pacote1.json,pacote2.json`.
3. Confira `import.folha.jpg`. Para desvirar uma peça, crie `giros.json` com o id da peça e o giro
   no sentido horário, e rode de novo com `--girar giros.json`:

   ```json
   { "id_da_peca": 180, "outro_id": 90 }
   ```

   Para deixar a foto de uma peça como está, liste os ids em `manter.json` (`["id1", "id2"]`) e passe `--manter manter.json`.
4. Peça ao Claude para subir `import.json` como asset do Artifact e gravar
   `profile/photoImport` com `{ "bundle": "<id do asset>", "done": false }`.
5. No app aparece **Aplicar fotos tratadas**. Ao tocar, cada peça troca de foto; a original continua
   guardada (na ficha da peça, **Mostrar foto original**).

Formato dos pacotes:

```
entrada (export): { "id_da_peca": { "photo": "<asset>", "type": "image/jpeg", "b64": "<foto em base64>" } }
saída  (import):  { "id_da_peca": { "old": "<asset>", "type": "image/png", "b64": "<foto tratada>" } }
                  { "id_da_peca": { "old": "<asset>", "keep": true } }   ← mantém a foto
```

O app só troca a foto se `old` ainda for a foto atual da peça, então rodar o tratamento de novo não estraga nada.

### Testes

```bash
cd fotos && python3 -m unittest -v
```
