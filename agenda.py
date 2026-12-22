"""Gestor CLI de efemérides respaldado en un archivo JSON local."""

import argparse
from datetime import date
import json
from pathlib import Path
import sys

ARCHIVO_POR_DEFECTO = Path("efemerides.json")


def validar_fecha(fecha: str) -> str:
    """Valida que la fecha tenga formato MM-DD y exista en el calendario."""
    mensaje_error = (
        f"Fecha inválida '{fecha}'. Usa el formato MM-DD con un mes y día "
        "reales (ej.: 12-22)."
    )
    if not isinstance(fecha, str):
        raise ValueError(mensaje_error)

    partes = fecha.split("-")
    if len(partes) != 2 or any(
        len(parte) != 2 or not (parte.isascii() and parte.isdigit())
        for parte in partes
    ):
        raise ValueError(mensaje_error)

    mes, dia = int(partes[0]), int(partes[1])
    try:
        date(2000, mes, dia)
    except ValueError as error:
        raise ValueError(mensaje_error) from error

    return fecha


def validar_titulo(titulo: str) -> str:
    """Valida que el título sea texto no vacío y elimina espacios extremos."""
    if not isinstance(titulo, str) or not titulo.strip():
        raise ValueError("El título no puede estar vacío.")
    return titulo.strip()


def validar_anio(anio: int | None) -> int | None:
    """Valida que el año, si se indica, sea un número entero."""
    if anio is None:
        return None
    if not isinstance(anio, int) or isinstance(anio, bool):
        raise ValueError("El año debe ser un número entero.")
    return anio


def validar_mes(mes: int) -> int:
    """Valida que el mes sea un número entero entre 1 y 12."""
    if not isinstance(mes, int) or isinstance(mes, bool) or not 1 <= mes <= 12:
        raise ValueError("El mes debe ser un número entero entre 1 y 12.")
    return mes


def normalizar_etiquetas(etiquetas) -> list[str]:
    """Convierte etiquetas (texto separado por comas o iterable) a minúsculas únicas."""
    if etiquetas is None:
        return []

    if isinstance(etiquetas, str):
        elementos = etiquetas.split(",")
    else:
        elementos = list(etiquetas)

    resultado: list[str] = []
    vistas: set[str] = set()
    for elemento in elementos:
        if not isinstance(elemento, str):
            raise ValueError("Las etiquetas deben ser cadenas de texto.")
        limpia = elemento.strip().lower()
        if limpia and limpia not in vistas:
            resultado.append(limpia)
            vistas.add(limpia)
    return resultado


def cargar_efemerides(ruta: str | Path) -> list[dict]:
    """Lee las efemérides desde JSON; devuelve lista vacía si no existe el archivo."""
    archivo = Path(ruta)
    if not archivo.exists():
        return []

    try:
        contenido = archivo.read_text(encoding="utf-8")
        datos = json.loads(contenido)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"El archivo '{archivo}' no contiene un JSON válido."
        ) from error

    if not isinstance(datos, list):
        raise ValueError(
            f"El archivo '{archivo}' debe contener una lista de efemérides."
        )
    return datos


def guardar_efemerides(ruta: str | Path, lista: list[dict]) -> None:
    """Guarda la lista de efemérides en JSON UTF-8 legible."""
    archivo = Path(ruta)
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with archivo.open("w", encoding="utf-8") as salida:
        json.dump(lista, salida, indent=2, ensure_ascii=False)
        salida.write("\n")


def agregar_efemeride(
    ruta: str | Path,
    fecha: str,
    titulo: str,
    anio: int | None = None,
    etiquetas=None,
) -> dict:
    """Valida y agrega una nueva efeméride al archivo JSON."""
    registro = {
        "fecha": validar_fecha(fecha),
        "titulo": validar_titulo(titulo),
        "anio": validar_anio(anio),
        "etiquetas": normalizar_etiquetas(etiquetas),
    }
    lista = cargar_efemerides(ruta)
    lista.append(registro)
    guardar_efemerides(ruta, lista)
    return registro


def consultar_efemerides(
    lista: list[dict],
    fecha: str | None = None,
    mes: int | None = None,
    etiqueta: str | None = None,
) -> list[dict]:
    """Filtra una lista de efemérides por fecha exacta (MM-DD), mes o etiqueta."""
    resultados = list(lista)

    if fecha is not None:
        fecha_valida = validar_fecha(fecha)
        resultados = [e for e in resultados if e.get("fecha") == fecha_valida]

    if mes is not None:
        mes_valido = validar_mes(mes)
        prefijo = f"{mes_valido:02d}-"
        resultados = [
            e for e in resultados if str(e.get("fecha", "")).startswith(prefijo)
        ]

    if etiqueta is not None:
        if not isinstance(etiqueta, str) or not etiqueta.strip():
            raise ValueError("La etiqueta no puede estar vacía.")
        etiqueta_buscada = etiqueta.strip().lower()
        resultados = [
            e
            for e in resultados
            if etiqueta_buscada
            in [str(item).lower() for item in (e.get("etiquetas") or [])]
        ]

    return resultados


def formatear_efemeride(efemeride: dict) -> str:
    """Construye una representación legible de una efeméride."""
    fecha = efemeride.get("fecha", "")
    titulo = efemeride.get("titulo", "")
    anio = efemeride.get("anio")
    etiquetas = efemeride.get("etiquetas") or []

    texto = f"{fecha} ({anio}) - {titulo}" if anio is not None else f"{fecha} - {titulo}"
    if etiquetas:
        texto = f"{texto} [{', '.join(etiquetas)}]"
    return texto


def mostrar_efemerides(efemerides: list[dict]) -> None:
    """Imprime las efemérides encontradas o un mensaje si no hay resultados."""
    if not efemerides:
        print("No se encontraron efemérides.")
        return
    for efemeride in efemerides:
        print(formatear_efemeride(efemeride))


def construir_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI de agenda.py."""
    parser = argparse.ArgumentParser(
        prog="agenda.py",
        description="Gestor CLI de efemérides respaldado en un archivo JSON local.",
    )
    parser.add_argument(
        "--archivo",
        default=str(ARCHIVO_POR_DEFECTO),
        help="Ruta del archivo JSON de efemérides (por defecto: efemerides.json).",
    )

    subparsers = parser.add_subparsers(dest="comando")

    parser_agregar = subparsers.add_parser(
        "agregar",
        help="Agrega una nueva efeméride.",
    )
    parser_agregar.add_argument(
        "--archivo",
        default=argparse.SUPPRESS,
        help="Ruta del archivo JSON de efemérides.",
    )
    parser_agregar.add_argument("fecha", help="Fecha en formato MM-DD (ej.: 10-09).")
    parser_agregar.add_argument("titulo", help="Descripción de la efeméride.")
    parser_agregar.add_argument(
        "--anio",
        type=int,
        default=None,
        help="Año opcional de la efeméride.",
    )
    parser_agregar.add_argument(
        "--etiquetas",
        default=None,
        help="Etiquetas separadas por comas (ej.: rock,musica).",
    )

    parser_listar = subparsers.add_parser(
        "listar",
        help="Lista todas las efemérides o las filtra.",
    )
    parser_listar.add_argument(
        "--archivo",
        default=argparse.SUPPRESS,
        help="Ruta del archivo JSON de efemérides.",
    )
    parser_listar.add_argument(
        "--fecha",
        default=None,
        help="Filtra por fecha exacta en formato MM-DD.",
    )
    parser_listar.add_argument(
        "--mes",
        type=int,
        default=None,
        help="Filtra por mes (1-12).",
    )
    parser_listar.add_argument(
        "--etiqueta",
        default=None,
        help="Filtra por etiqueta.",
    )

    parser_hoy = subparsers.add_parser(
        "hoy",
        help="Muestra las efemérides de la fecha actual.",
    )
    parser_hoy.add_argument(
        "--archivo",
        default=argparse.SUPPRESS,
        help="Ruta del archivo JSON de efemérides.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada de la interfaz de línea de comandos."""
    parser = construir_parser()
    args = parser.parse_args(argv)

    if args.comando is None:
        parser.print_help()
        return 0

    try:
        if args.comando == "agregar":
            registro = agregar_efemeride(
                args.archivo,
                args.fecha,
                args.titulo,
                anio=args.anio,
                etiquetas=args.etiquetas,
            )
            print(f"Efeméride agregada: {formatear_efemeride(registro)}")
        elif args.comando == "listar":
            lista = cargar_efemerides(args.archivo)
            filtradas = consultar_efemerides(
                lista,
                fecha=args.fecha,
                mes=args.mes,
                etiqueta=args.etiqueta,
            )
            mostrar_efemerides(filtradas)
        elif args.comando == "hoy":
            lista = cargar_efemerides(args.archivo)
            fecha_hoy = date.today().strftime("%m-%d")
            filtradas = consultar_efemerides(lista, fecha=fecha_hoy)
            mostrar_efemerides(filtradas)
    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
