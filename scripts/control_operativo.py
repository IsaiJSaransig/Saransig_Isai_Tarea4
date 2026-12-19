
import argparse
import json
import statistics
import time
import urllib.error
import urllib.request


def consultar(url):
    inicio = time.perf_counter()

    try:
        with urllib.request.urlopen(url, timeout=10) as respuesta:
            estado_http = respuesta.status
            contenido = respuesta.read().decode("utf-8")

    except urllib.error.HTTPError as error:
        estado_http = error.code
        contenido = error.read().decode("utf-8", errors="replace")

    except Exception as error:
        estado_http = 0
        contenido = str(error)

    duracion_ms = (time.perf_counter() - inicio) * 1000

    return estado_http, contenido, duracion_ms


def percentil_90(valores):
    ordenados = sorted(valores)
    posicion = max(0, int(0.90 * len(ordenados) + 0.999999) - 1)
    return ordenados[posicion]


def ejecutar_prueba(base_url, ruta, solicitudes, limite_esperado=None):
    errores = 0
    latencias = []

    print(f"\nProbando {ruta} ({solicitudes} solicitudes)")

    for numero in range(1, solicitudes + 1):
        estado, contenido, latencia = consultar(base_url + ruta)
        latencias.append(latencia)

        correcto = estado == 200

        if correcto and limite_esperado is not None:
            try:
                datos = json.loads(contenido)
                correcto = datos.get("limite_pedidos") == limite_esperado
            except (json.JSONDecodeError, AttributeError):
                correcto = False

        if not correcto:
            errores += 1

        print(
            f"Solicitud {numero:02d}: "
            f"HTTP {estado} | {latencia:.2f} ms | "
            f"{'OK' if correcto else 'ERROR'}"
        )

    tasa_errores = (errores / solicitudes) * 100
    p90 = percentil_90(latencias)

    print(f"Errores: {errores}/{solicitudes} ({tasa_errores:.2f}%)")
    print(f"Latencia p90: {p90:.2f} ms")
    
    return tasa_errores, p90, errores, latencias
    


def main():
    parser = argparse.ArgumentParser(
        description="Control operativo del portal de pedidos"
    )
    parser.add_argument(
        "--base-url",
        default="http://localhost:8090",
        help="URL base de la aplicación"
    )
    parser.add_argument(
        "--limite-esperado",
        type=int,
        default=5
    )
    parser.add_argument(
        "--solicitudes",
        type=int,
        default=20
    )

    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")

    if args.solicitudes < 1:
        parser.error("--solicitudes debe ser mayor que cero")

    print("=== CONTROL OPERATIVO ===")
    print(f"URL: {base_url}")
    print(f"Límite esperado: {args.limite_esperado}")

    resultados = [
        ejecutar_prueba(
            base_url,
            "/salud",
            args.solicitudes
        ),
        ejecutar_prueba(
            base_url,
            "/pedidos/limite",
            args.solicitudes,
            args.limite_esperado
        )
    ]

    total_errores = sum(resultado[2] for resultado in resultados)
    total_solicitudes = args.solicitudes * 2
    tasa_global = (total_errores / total_solicitudes) * 100
    todas_las_latencias = (
        resultados[0][3] + resultados[1][3])

    p90_global = percentil_90(todas_las_latencias)

    print("\n=== RESUMEN ===")
    print(f"Solicitudes totales: {total_solicitudes}")
    print(f"Errores totales: {total_errores}")
    print(f"Tasa global de errores: {tasa_global:.2f}%")
    print(f"Latencia p90 global: {p90_global:.2f} ms")

    aprobado = (
        total_errores == 0
        and tasa_global <= 1
        and p90_global <= 500
    )

    if aprobado:
        print("\nRESULTADO: APROBADO")
        raise SystemExit(0)

    print("\nRESULTADO: FALLIDO")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
