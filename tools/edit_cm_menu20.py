#!/usr/bin/env python3
"""
edit_cm_menu20.py — Traduce los titulos del menu de campo (cm_menu.bin, GIM 20).

LA IMAGEN
  GIM de 4 bits, 256x72, gris 153 con 16 niveles de transparencia. Trae ocho
  titulos en tres renglones, con una fuente propia: mayuscula grande y el resto
  en versalitas.
      renglon 0 (y 0-22):  Command  Skill  Item  Equip
      renglon 1 (y 24-46): Persona  Status  Battle
      renglon 2 (y 48-70): System
  El juego recorta cada titulo con un rectangulo fijo que va mas o menos de donde
  empieza su palabra a donde empieza la siguiente, asi que cada palabra en
  espanol se escribe en la misma x que la inglesa y sin llegar a la siguiente.

COMO SE ARMAN LAS PALABRAS
  Con las letras de la misma imagen: cada letra es un rango de columnas de un
  renglon (LETRAS) y se copia tal cual, con sus niveles de transparencia. Las que
  no existen en ingles (T y O grandes, c, b, j, el acento y el punto) se arman
  con trozos de otras letras en hacer_letras(). Los tres renglones tienen la
  linea base en la misma fila relativa, asi que una letra se puede copiar de un
  renglon a otro.

  Antes este script dibujaba con tools/glyphfont.py y leia los pixeles desde el
  final de la cabecera del GIM y no desde el campo +0x1C. Los titulos salian
  corridos 16 bytes y rotos en el juego, incluido "Persona" (issue #5).

Genera _tex/edited/cm_menu.bin a partir de _tex/cm_menu.bin (el original, ver
notas/compilar.md) y una vista en _tex/cm20_es_preview.png.
Uso: python3 tools/edit_cm_menu20.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from texto_imagenes import Tira, gims
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "_tex", "cm_menu.bin")
DST = os.path.join(ROOT, "_tex", "edited", "cm_menu.bin")
VISTA = os.path.join(ROOT, "_tex", "cm20_es_preview.png")
GIM = 20
RENGLONES = (0, 24, 48)   # fila de arriba de cada renglon
ALTO = 22                 # filas que ocupa un renglon

# letra -> (renglon, x0, x1) en la imagen original, x1 incluido
LETRAS = {
    "C": (0, 1, 19), "o": (0, 20, 29), "m": (0, 31, 42), "a": (0, 57, 66),
    "n": (0, 67, 75), "d": (0, 76, 85),
    "i": (0, 118, 120), "e": (0, 165, 173), "u": (0, 220, 229),
    "I": (0, 149, 154), "E": (0, 193, 209), "q": (0, 211, 219), "p": (0, 235, 244),
    "S": (1, 90, 107), "s": (1, 147, 155), "t": (1, 109, 116),
    "B": (1, 162, 181), "l": (1, 211, 217),
    "P": (1, 2, 19), "r": (1, 29, 38),
}

# (texto, renglon, x de inicio, x tope): x tope es la primera columna que ya no
# se puede usar (donde empieza la palabra siguiente)
TITULOS = [
    ("Comando", 0, 1, 88),     # Command
    ("Téc.", 0, 90, 146),      # Skill
    ("Obj.", 0, 148, 192),     # Item
    ("Equipo", 0, 192, 256),   # Equip
    ("Estado", 1, 90, 160),    # Status
    ("Batalla", 1, 162, 256),  # Battle
    ("Sistema", 2, 1, 90),     # System
]
SEPARACION = 1   # columnas vacias entre letras


def recorte(t, renglon, x0, x1):
    """Letra como lista de filas de indices de paleta (ALTO filas)."""
    y0 = RENGLONES[renglon]
    return [[t.idx[y0 + y][x] for x in range(x0, x1 + 1)] for y in range(ALTO)]


def vacia(ancho):
    return [[0] * ancho for _ in range(ALTO)]


def hacer_letras(t):
    L = {k: recorte(t, *v) for k, v in LETRAS.items()}

    # O grande: el lado izquierdo de la C, dos columnas de su centro (solo las
    # barras de arriba y abajo) y el reflejo del lado izquierdo
    c = L["C"]
    L["O"] = [f[:8] + f[9:11] + f[:8][::-1] for f in c]

    # T grande: la barra de arriba de la E y el palo de la I, centrado
    e, i = L["E"], L["I"]
    ancho = 15
    T = vacia(ancho)
    for y in range(2, 5):
        T[y] = e[y][1:1 + ancho]
    izq = (ancho - len(i[0])) // 2
    for y in range(5, ALTO):
        for x, v in enumerate(i[y]):
            T[y][izq + x] = v
    L["T"] = T

    # c: la o sin el lado derecho a media altura
    c = [fila[:] for fila in L["o"]]
    for y in range(12, 15):
        for x in range(6, len(c[y])):
            c[y][x] = 0
    L["c"] = c

    # b: la o con el lado izquierdo recto y una barra a media altura
    b = [fila[:] for fila in L["o"]]
    for y in range(10, 17):
        b[y][0], b[y][1], b[y][2] = 0, 14, 14
    for x in range(1, len(b[13]) - 2):
        b[13][x] = 14
    b[13][-2] = 8
    L["b"] = b

    # j: la u sin el palo izquierdo, salvo un gancho abajo
    j = [fila[:] for fila in L["u"]]
    for y in range(9, 14):
        for x in range(0, 4):
            j[y][x] = 0
    L["j"] = j

    # é: la e con un acento encima
    e = [fila[:] for fila in L["e"]]
    for y, xs in ((6, {5: 6, 6: 14, 7: 8}), (7, {4: 8, 5: 14, 6: 6}), (8, {4: 4})):
        for x, v in xs.items():
            e[y][x] = v
    L["é"] = e

    # punto: cuadrito de 2x2 en la linea base
    pt = vacia(2)
    pt[15], pt[16] = [14, 14], [14, 14]
    L["."] = pt
    return L


def componer(L, texto):
    """Filas de la palabra con SEPARACION columnas entre letras."""
    filas = [[] for _ in range(ALTO)]
    for k, ch in enumerate(texto):
        g = L[ch]
        for y in range(ALTO):
            if k:
                filas[y] += [0] * SEPARACION
            filas[y] += g[y]
    return filas


def main():
    d = bytearray(open(SRC, "rb").read())
    a, b = gims(d)[GIM]
    t = Tira(d[a:b])
    L = hacer_letras(t)
    for texto, renglon, x0, tope in TITULOS:
        filas = componer(L, texto)
        ancho = len(filas[0])
        if x0 + ancho > tope:
            sys.exit(f"{texto!r} mide {ancho} px y solo caben {tope - x0}")
        y0 = RENGLONES[renglon]
        for y in range(ALTO):
            for x in range(x0, tope):   # borra la palabra inglesa
                t.idx[y0 + y][x] = 0
            for dx, v in enumerate(filas[y]):
                t.idx[y0 + y][x0 + dx] = v
    d[a:b] = t.bytes()
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    open(DST, "wb").write(d)

    # vista: la imagen nueva al triple sobre fondo negro, re-leida del archivo
    t2 = Tira(bytes(open(DST, "rb").read())[a:b])
    im = t2.imagen().resize((t2.w * 3, t2.h * 3), Image.NEAREST)
    fondo = Image.new("RGBA", im.size, (0, 0, 0, 255))
    fondo.alpha_composite(im)
    fondo.save(VISTA)
    print("escrito", DST, "y", VISTA)


if __name__ == "__main__":
    main()
