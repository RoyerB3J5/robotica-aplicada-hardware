"""Copia la microSD original a un archivo sin escribir en la tarjeta."""

import argparse
import os
from pathlib import Path
import shutil
import struct
import sys


TAMANIO = 62534975488
BLOQUE = 4 * 1024 * 1024


def comprobar_tarjeta(origen):
    mbr = origen.read(512)
    if len(mbr) != 512 or mbr[510:512] != b"\x55\xaa":
        raise ValueError("La tabla de particiones no coincide con la microSD.")
    fat, linux = mbr[446:462], mbr[462:478]
    inicio, sectores = struct.unpack_from("<II", linux, 8)
    if (fat[4] not in (0x0B, 0x0C) or linux[4] != 0x83 or
            sectores * 512 != 61997039104):
        raise ValueError("La distribución de particiones no coincide con la microSD.")
    origen.seek(inicio * 512 + 1024)
    if origen.read(1024)[56:58] != b"\x53\xef":
        raise ValueError("No se pudo identificar el superbloque de Ubuntu.")
    origen.seek(0)


def copiar(origen, salida, tamanio):
    total = 0
    aviso = 0
    while total < tamanio:
        datos = origen.read(min(BLOQUE, tamanio - total))
        if not datos:
            raise OSError(f"La lectura terminó antes de tiempo en el byte {total}.")
        if salida.write(datos) != len(datos):
            raise OSError(f"La escritura quedó incompleta en el byte {total}.")
        total += len(datos)
        if total >= aviso or total == tamanio:
            print(f"Copiados {total / 10**9:.2f} de {tamanio / 10**9:.2f} GB", flush=True)
            aviso = total + 1024**3


def guardar(numero, destino):
    parcial = destino.with_suffix(destino.suffix + ".partial")
    if destino.exists() or parcial.exists():
        raise FileExistsError("Ya existe una imagen o copia parcial con ese nombre.")
    if shutil.disk_usage(destino.parent).free < TAMANIO:
        raise OSError("Espacio insuficiente para guardar la imagen completa.")

    with open(rf"\\.\PhysicalDrive{numero}", "rb", buffering=0) as origen:
        comprobar_tarjeta(origen)
        with parcial.open("xb") as salida:
            copiar(origen, salida, TAMANIO)
            salida.flush()
            os.fsync(salida.fileno())

    if parcial.stat().st_size != TAMANIO:
        raise OSError("El tamaño de la copia difiere del de la tarjeta.")
    parcial.rename(destino)
    print(f"Copia completa: {destino} ({TAMANIO} bytes)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("disco", type=int)
    parser.add_argument("imagen", type=Path)
    args = parser.parse_args()
    try:
        guardar(args.disco, args.imagen)
    except (OSError, ValueError, KeyboardInterrupt) as error:
        print(f"Si se creó un archivo .partial, contiene una copia incompleta. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

