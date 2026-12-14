"""Lee metadatos de la microSD de proyecto-ra desde Windows."""

import argparse
from datetime import datetime
import struct
import sys


def fecha(datos, offset):
    segundos, = struct.unpack_from("<I", datos, offset)
    if not segundos:
        return "sin dato"
    return datetime.fromtimestamp(segundos).astimezone().isoformat(timespec="seconds")


def leer(numero):
    with open(rf"\\.\PhysicalDrive{numero}", "rb", buffering=0) as disco:
        mbr = disco.read(512)
        if len(mbr) != 512 or mbr[510:512] != b"\x55\xaa":
            raise ValueError("No se encontró la tabla MBR esperada.")
        fat = mbr[446:462]
        linux = mbr[462:478]
        inicio, sectores = struct.unpack_from("<II", linux, 8)
        if (fat[4] not in (0x0B, 0x0C) or linux[4] != 0x83 or
                sectores * 512 != 61997039104):
            raise ValueError("La distribución de particiones difiere de la microSD identificada.")
        disco.seek(inicio * 512 + 1024)
        bloque = disco.read(1024)
        if len(bloque) != 1024 or bloque[56:58] != b"\x53\xef":
            raise ValueError("No se pudo identificar el superbloque de Ubuntu.")

    estado, = struct.unpack_from("<H", bloque, 58)
    errores, = struct.unpack_from("<I", bloque, 0x194)
    print("Partición Linux identificada y superbloque legible.")
    print("Último montaje registrado:", fecha(bloque, 44))
    print("Última escritura registrada:", fecha(bloque, 48))
    print("Estado guardado por el sistema de archivos:", hex(estado))
    print("Errores registrados por ext4:", errores)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("disco", type=int, help="Número USB confirmado con Get-Disk")
    argumentos = parser.parse_args()
    try:
        leer(argumentos.disco)
    except (OSError, ValueError) as error:
        print(f"Lectura interrumpida. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

