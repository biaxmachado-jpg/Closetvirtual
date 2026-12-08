# Fotos corrigidas em dezembro de 2026

O tratamento de 12/11 trocou as fotos das 496 peças que existiam naquele dia.
As peças cadastradas depois (17/11, 26/11 e 04/12) ficaram com a foto crua:
parede, cabide, piso e, em três shorts, a foto de lado.

Estas 36 peças (resultado em `fotos/correcoes-2026-12/`, com uma folha de contato) foram tratadas com `fotos/tratar_fotos_ia.py` (fundo removido
com BiRefNet, recorte justo, WebP transparente) e entregues no app pelo fluxo
"Aplicar fotos tratadas". A foto original continua guardada em cada peça
(na ficha, "Mostrar foto original").

## Fotos desviradas (giros.json)

| Peça | Giro |
| --- | --- |
| Shorts vinho cintura alta com elástico | 90° horário |
| Shorts preto com estampa de conchas e flores | 90° anti-horário |
| Shorts estampado fundo do mar preto e creme | 90° anti-horário |

## Peças tratadas

| Cadastro | Peça | id |
| --- | --- | --- |
| 17/11 | Regata listrada azul-marinho e off-white | 2w391kan9hnos61ywoum |
| 17/11 | Colete longo branco com fechos de toggle | 4iqi73jjabpx688sj8lh |
| 17/11 | Sandália slingback caramelo de salto bloco | 62qvkh99w8r50op9ix2r |
| 17/11 | Vestido midi terracota de alças | akcqwk8v8au36cywjcaz |
| 17/11 | Calça pantacourt floral azul e off-white | ebz9ru3ag88rj37jg9uv |
| 17/11 | Camiseta off-white estampa Fresh Mojitos | k18a85lopbm1iq3e5jyh |
| 17/11 | Regata cropped de tricô vazado azul-marinho | lqwgz4xqaobb6p4f5y8n |
| 17/11 | Sapatilha boneca preta matelassê | pp0754j6bzlxhc6fc9jh |
| 17/11 | Top cropped vermelho bordado ponto cruz | rkx6uv68kw9s9t5x2cme |
| 17/11 | Top cropped floral azul com amarração nos ombros | x6b9qa56zk9ccvsm4mtq |
| 17/11 | Shorts preto com estampa de conchas e flores | xiamtrrag6tboz673tgf |
| 17/11 | Colete longo vermelho com fecho dourado | zlyl7ihwiy4hy5nv4x6a |
| 17/11 | Shorts amarelo com bordado floral | w4a7taqpcymqmziwlq0n |
| 26/11 | Sandália slingback caramelo de salto bloco | 2vqvmycr3b899q59lp09 |
| 26/11 | Sapatilha boneca preta matelassê | 7m3cfq9tmwdknrxazsx7 |
| 26/11 | Top cropped vermelho com bordado ponto cruz | an8zdmcrz7qvl09j2w57 |
| 26/11 | Shorts amarelo-esverdeado com bordado floral | b7pnjjizohnt2odrik6o |
| 26/11 | Top cropped floral azul com amarração nos ombros | daqvh8sfm7vj7hkdr9ip |
| 26/11 | Colete longo vermelho com fecho dourado | dwdqjhrmjobjo6hfz7rf |
| 26/11 | Calça pantalona floral azul e off-white | h65sd8t57jar3pu0597z |
| 26/11 | Camiseta off-white estampa Fresh Mojitos | jfk8mhkbw2w3iyscxhx4 |
| 26/11 | Regata cropped de tricô azul-marinho | tuhy0npc0mmj43osoxc6 |
| 26/11 | Colete longo branco com fechos de toggle | utwfmrxzvmflo6kz489y |
| 26/11 | Regata listrada azul-marinho e off-white | v2bm9knwjm9yt6rze0je |
| 26/11 | Shorts estampado fundo do mar preto e creme | yt8866rdqc4q3lksw44q |
| 26/11 | Vestido midi terracota de alcinhas | zgy4i7meb2ny00cefhpu |
| 04/12 | Blusa regata de linho bege | 44r3bf7r0hiin1z87cld |
| 04/12 | Blazer azul-marinho Zara Basic com forro listrado | 5q2d35tjfur8p1o9ddnl |
| 04/12 | Regata de alças largas rosa claro | 7rwcp8hnbiisie9kv973 |
| 04/12 | Cropped preto com laço frontal | 9w7lsp4d7umj73dchg3j |
| 04/12 | Colete azul-marinho com amarração e babado | bimofbrpsp3dc8cbxu0c |
| 04/12 | Bolsa matelassê rosé com corrente dourada | ed6yqtsxhcj90tz10q4j |
| 04/12 | Sandália plataforma bege com salto bloco | f2qtr495ktzqaak4ibm0 |
| 04/12 | Mule de salto bloco animal print cobra | oho7bj3vb843t7qlt5s0 |
| 04/12 | Shorts vinho cintura alta com elástico | q5nqg5ze8dwc0wqoua7p |
| 04/12 | Blusa regata decote V vinho | vq1q16unx0x1315g3oy5 |

Na blusa floral de 26/11 (daqvh8sfm7vj7hkdr9ip) o BiRefNet levou junto o interruptor da parede; ela foi feita com o modelo isnet-general-use (`--modelo isnet-general-use`).

## Peças repetidas

As 13 peças de 26/11 usam as mesmas fotos das peças de 17/11 (mesma peça
cadastrada duas vezes). Nada foi apagado: se quiser, exclua uma de cada par
no app.
