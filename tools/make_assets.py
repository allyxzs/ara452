#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820×460) com PIL.

Desenha a cena da interface: roda-gigante à noite com as seis cabines da
demo (cores pela pior severidade), eixo de latão com a nota 68,5,
suportes, chão de tábuas e a bilheteria ao lado. No GIF a roda gira uma
volta em 36 quadros e as cabines ficam de pé, como na web.
Determinístico: mesmos bytes a cada execução (estrelas por fórmula).
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
LARGURA, ALTURA = 820, 460

CEU = (27, 36, 64)
CEU2 = (46, 58, 95)
CREME = (244, 234, 210)
PAPEL = (239, 227, 200)
TINTA = (43, 33, 24)
SUAVE = (107, 93, 67)
LATAO = (201, 162, 39)
VERMELHO = (179, 64, 46)
VERDE = (62, 125, 91)
LARANJA = (217, 123, 47)
AZUL = (143, 160, 196)
MADEIRA = (58, 47, 34)

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

# Cabines da demo: nome curto, nota, cor da pior severidade.
CABINES = [
    ("pedidos", "100", VERDE),
    ("clientes", "51", VERMELHO),
    ("produtos", "75", VERMELHO),
    ("eventos", "51", VERMELHO),
    ("faturas", "88", LARANJA),
    ("relatorios", "46", VERMELHO),
]
CENTRO = (252, 224)
RAIO = 144


def fonte(caminho, tamanho):
    return ImageFont.truetype(caminho, tamanho)


def texto_centro(d, xy, texto, fnt, cor):
    caixa = d.textbbox((0, 0), texto, font=fnt)
    d.text((xy[0] - (caixa[2] - caixa[0]) / 2, xy[1]), texto, font=fnt, fill=cor)


def cena(angulo_graus):
    img = Image.new("RGB", (LARGURA, ALTURA), CEU)
    d = ImageDraw.Draw(img)
    # céu em faixas (sem gradiente de verdade, como cartaz pintado)
    for i in range(12):
        cor = tuple(CEU[c] + (CEU2[c] - CEU[c]) * i // 11 for c in range(3))
        d.rectangle([0, i * 34, LARGURA, (i + 1) * 34], fill=cor)
    # estrelas por fórmula fixa
    for i in range(70):
        x = (i * 173 + 41) % LARGURA
        y = (i * 97 + 23) % 330
        r = 1 + (i % 3 == 0)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(244, 234, 210))
    d.ellipse([742, 26, 784, 68], fill=CREME)  # lua
    d.ellipse([728, 18, 766, 60], fill=(38, 48, 82))

    cx, cy = CENTRO
    # suportes em A atrás da roda
    d.line([cx, cy, cx - 128, 428], fill=AZUL, width=13)
    d.line([cx, cy, cx + 128, 428], fill=AZUL, width=13)
    d.line([cx - 74, 330, cx + 74, 330], fill=AZUL, width=7)
    # aros e raios
    d.ellipse([cx - RAIO, cy - RAIO, cx + RAIO, cy + RAIO], outline=CREME, width=7)
    d.ellipse([cx - 102, cy - 102, cx + 102, cy + 102], outline=AZUL, width=3)
    posicoes = []
    for i in range(6):
        ang = math.radians(angulo_graus + i * 60 - 90)
        x, y = cx + RAIO * math.cos(ang), cy + RAIO * math.sin(ang)
        posicoes.append((x, y))
        d.line([cx, cy, x, y], fill=AZUL, width=3)
        # luzinha do aro entre cabines
        ang2 = ang + math.radians(30)
        lx, ly = cx + RAIO * math.cos(ang2), cy + RAIO * math.sin(ang2)
        d.ellipse([lx - 4, ly - 4, lx + 4, ly + 4], fill=LATAO)
    # cabines penduradas, sempre de pé
    for (x, y), (nome, nota, cor) in zip(posicoes, CABINES):
        d.line([x, y, x, y + 14], fill=CREME, width=3)
        d.rounded_rectangle([x - 37, y + 14, x + 37, y + 52], radius=8,
                            fill=cor, outline=(20, 27, 49), width=2)
        texto_centro(d, (x, y + 17), nome, fonte(SANS_B, 11), (255, 255, 255))
        texto_centro(d, (x, y + 32), nota, fonte(SANS, 12), (255, 255, 255))
    # eixo de latão com a nota
    d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=LATAO,
              outline=(110, 86, 15), width=5)
    texto_centro(d, (cx, cy - 24), "68,5", fonte(SERIF_B, 27), TINTA)
    texto_centro(d, (cx, cy + 10), "gira, mas range", fonte(SERIF, 9), TINTA)
    # chão de tábuas
    for i in range(18):
        cor = MADEIRA if i % 2 == 0 else (70, 56, 39)
        d.rectangle([i * 46, 428, (i + 1) * 46, ALTURA], fill=cor)
    d.line([0, 428, LARGURA, 428], fill=(36, 27, 18), width=4)

    # bilheteria
    bx, by, bw, bh = 492, 128, 296, 300
    for i in range(9):  # telhado listrado
        cor = VERMELHO if i % 2 == 0 else CREME
        d.rectangle([bx + i * bw // 9, by, bx + (i + 1) * bw // 9, by + 26], fill=cor)
    d.rectangle([bx, by + 26, bx + bw, by + bh], fill=PAPEL,
                outline=(110, 86, 15), width=3)
    texto_centro(d, (bx + bw // 2, by + 38), "B I L H E T E R I A",
                 fonte(SERIF_B, 21), TINTA)
    texto_centro(d, (bx + bw // 2, by + 66), "auditoria de paginação, só nesta máquina",
                 fonte(SERIF, 12), SUAVE)
    # guichê com grade
    gx, gy, gw, gh = bx + 24, by + 94, bw - 48, 92
    d.rounded_rectangle([gx, gy, gx + gw, gy + gh], radius=8,
                        fill=(247, 239, 219), outline=(122, 106, 79), width=2)
    for i in range(1, 9):
        d.line([gx + i * gw // 9, gy + 4, gx + i * gw // 9, gy + gh - 4],
               fill=(190, 172, 140), width=2)
    d.text((gx + 12, gy + 10), "GET /clientes  offset sem teto",
           font=fonte(MONO, 12), fill=VERMELHO)
    d.text((gx + 12, gy + 34), "GET /produtos  sem limit",
           font=fonte(MONO, 12), fill=VERMELHO)
    d.text((gx + 12, gy + 58), "GET /pedidos   gira liso",
           font=fonte(MONO, 12), fill=VERDE)
    # placa de preços
    py = by + 202
    d.rounded_rectangle([bx + 24, py, bx + bw - 24, py + 78], radius=8,
                        outline=(122, 106, 79), width=2)
    linhas = [("achado alto", "−25"), ("achado médio", "−12"), ("achado baixo", "−5")]
    for i, (rotulo, valor) in enumerate(linhas):
        d.text((bx + 38, py + 10 + i * 22), rotulo, font=fonte(SERIF, 14), fill=TINTA)
        d.text((bx + bw - 76, py + 10 + i * 22), valor,
               font=fonte(SERIF_B, 14), fill=TINTA)

    # título
    d.text((36, 22), "ARA 452 · Roda", font=fonte(SERIF_B, 34), fill=CREME)
    d.text((38, 62), "Gira sem perder ninguém", font=fonte(SERIF, 15),
           fill=(201, 191, 165))
    return img


def main():
    assets = RAIZ / "assets"
    assets.mkdir(exist_ok=True)
    cena(18).save(assets / "print.png")
    quadros = [cena(i * 10) for i in range(36)]
    quadros[0].save(assets / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=110, loop=0)
    print("assets/print.png e assets/demo.gif escritos (820x460)")


if __name__ == "__main__":
    main()
