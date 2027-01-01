#!/usr/bin/env python3
"""
eboot_listas.py — Reescribe listas de opciones del EBOOT moviendo sus punteros.

Por que existe: eboot_apply.py deja cada texto en la posicion del ingles, asi que
"Brag" solo admitia 4 letras y los verbos de negociacion quedaban como "Ego", "Bla"
o "Ay" (issue #6). Pero en esas listas cada opcion tiene su propio puntero de 32 bits
en una tabla (relocacion R_MIPS_32). Aqui se escribe la lista seguida, una opcion
tras otra, y se corrige cada puntero. Solo importa que quepa la lista completa.

Formato: cada opcion termina en <FF01> y empieza en una direccion multiplo de 4,
rellenando con 0x0000, igual que en el original. Las opciones repetidas comparten
el mismo texto para ahorrar espacio.

Guardas: tiene que haber exactamente un puntero por opcion, ninguna otra relocacion
puede apuntar dentro de la lista, y el resultado debe caber en lo que ocupaba. Lee
los punteros del EBOOT original, asi que se puede correr varias veces.

Uso: python3 tools/eboot_listas.py      (despues de eboot_apply.py)
"""
import json, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from persona_codec import encode
from eboot_punteros import destinos, punteros32

EB = os.path.join(ROOT, "_eboot")
FIN = "<FF01>"


def reescribir(orig, out, rec, opciones):
    """Escribe en out (bytearray) las opciones del record rec. Devuelve (usado, total)."""
    ini, texto = rec["off"], rec["texto_original"]
    total = len(encode(texto))
    if orig[ini:ini + total] != encode(texto):
        sys.exit(f"{rec['id']}: el texto original no coincide")
    viejas, pos = [], ini
    for op in texto.split(FIN)[:-1]:
        viejas.append(pos + 2 * (len(op) - len(op.lstrip(" "))))
        pos += len(encode(op + FIN))
    if len(viejas) != len(opciones):
        sys.exit(f"{rec['id']}: {len(opciones)} opciones y el original tiene {len(viejas)}")
    punteros = {}
    for donde, destino in punteros32(orig):
        if ini <= destino < ini + total:
            punteros.setdefault(destino, []).append(donde)
    if sorted(punteros) != viejas or any(len(v) != 1 for v in punteros.values()):
        sys.exit(f"{rec['id']}: los punteros no corresponden uno a uno con las opciones")
    if {d for d in destinos(orig) if ini <= d < ini + total} != set(viejas):
        sys.exit(f"{rec['id']}: hay otras relocaciones dentro de la lista")
    datos, lugar = bytearray(), {}
    for op in opciones:
        if op in lugar:
            continue
        while (ini + len(datos)) % 4:
            datos += b"\0\0"
        lugar[op] = ini + len(datos)
        datos += encode(op + FIN)
    if len(datos) > total:
        sys.exit(f"{rec['id']}: la lista mide {len(datos)} bytes y hay {total}")
    out[ini:ini + total] = datos + b"\0" * (total - len(datos))
    for vieja, op in zip(viejas, opciones):
        donde = punteros[vieja][0]
        valor, = struct.unpack_from("<I", orig, donde)
        struct.pack_into("<I", out, donde, valor + lugar[op] - vieja)
    return len(datos), total


def main():
    orig = open(os.path.join(EB, "eboot_dec.elf"), "rb").read()
    ruta = os.path.join(EB, "eboot_translated.elf")
    out = bytearray(open(ruta, "rb").read())
    recs = {r["id"]: r for r in json.load(open(os.path.join(EB, "eb_inventory.json")))}
    listas = json.load(open(os.path.join(EB, "listas.json"), encoding="utf-8"))
    for id_, opciones in listas.items():
        if id_.startswith("_"):
            continue
        usado, total = reescribir(orig, out, recs[id_], opciones)
        print(f"{id_}: {len(opciones)} opciones, {usado} de {total} bytes")
    open(ruta, "wb").write(out)


if __name__ == "__main__":
    main()
