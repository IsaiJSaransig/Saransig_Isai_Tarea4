# S4 - Tarea: Entrega continua con controles y evidencia operativa

## 1. Descripción del proyecto

Comercial Andina requiere implementar mecanismos de control operativo sobre una imagen Docker previamente publicada, con el objetivo de verificar su funcionamiento, medir su rendimiento y detectar configuraciones incorrectas sin necesidad de construir una imagen nueva para cada escenario.

Para cumplir este requerimiento, se desarrolló un script de control operativo en Python y se integró su ejecución mediante GitHub Actions.

Las pruebas utilizan la misma imagen Docker, identificada mediante su digest, y modifican únicamente la variable de entorno `LIMITE_PEDIDOS`.

Adicionalmente, se realizó un análisis de vulnerabilidades de la imagen mediante Trivy para identificar posibles riesgos y establecer acciones de mitigación.

## 2. Imagen Docker utilizada

Para las pruebas se utilizó la imagen 2.0 publicada previamente en GitHub Container Registry (GHCR).

**Imagen utilizada:**

```text
ghcr.io/isaijsaransig/saransig_isai_tarea3:2.0
```

**Imagen fijada por digest:**

```text
ghcr.io/isaijsaransig/saransig_isai_tarea3@sha256:9cb5f943b7ab718cc2302f44bfe59ab86ef1991a4b300d61413bf35ed17c1ae6
```

El uso del digest garantiza que los tres escenarios se ejecuten sobre exactamente la misma imagen, evitando diferencias derivadas de nuevas publicaciones o modificaciones de la imagen.

## 3. Análisis de vulnerabilidades con Trivy

Se utilizó Trivy para analizar la imagen Docker y detectar vulnerabilidades en el sistema operativo y las dependencias de Python.

### 3.1. Resultados del análisis

El análisis identificó un total de 208 hallazgos:

| Severidad | Cantidad |
| :---: | ---: |
| CRITICAL | 0 |
| HIGH | 51 |
| MEDIUM | 77 |
| LOW | 69 |
| UNKNOWN | 11 |
| **Total** | **208** |

### 3.2. Vulnerabilidad identificada

Se seleccionó como hallazgo de referencia la vulnerabilidad `CVE-2025-8869`, relacionada con el paquete `pip`.

| Campo | Detalle |
| :--- | :--- |
| Paquete | pip |
| CVE | CVE-2025-8869 |
| Severidad | MEDIUM |
| Versión instalada | 25.0.1 |
| Versión corregida | 25.3 |
| Descripción | Falta de validaciones al extraer enlaces simbólicos. |

### 3.3. Acción recomendada

Actualizar `pip` a la versión 25.3 o una versión posterior compatible durante una futura construcción de la imagen.

Posteriormente, ejecutar nuevamente Trivy para verificar que la vulnerabilidad identificada haya sido corregida y comprobar si existen nuevos hallazgos.

El análisis se realizó sobre la imagen existente, sin modificarla ni reconstruirla para las pruebas de control operativo.

## 4. Implementación del control operativo

Se desarrolló el archivo `scripts/control_operativo.py`, encargado de realizar solicitudes HTTP a los endpoints de la aplicación y evaluar los resultados obtenidos.

### 4.1. Endpoints evaluados

| Método | Ruta | Validación |
| :---: | :--- | :--- |
| GET | `/salud` | Debe responder con HTTP 200. |
| GET | `/pedidos/limite` | Debe responder con HTTP 200 y devolver un límite de 5 pedidos. |

### 4.2. Criterios de aceptación

Para cada escenario se ejecutan 20 solicitudes por endpoint, obteniendo un total de 40 solicitudes.

| Indicador | Criterio |
| :--- | :--- |
| Solicitudes | 20 por endpoint. |
| Tasa de errores | Menor o igual al 1 %. |
| Latencia p90 | Menor o igual a 500 ms. |
| Validación HTTP | Las respuestas deben ser HTTP 200. |
| Validación funcional | `/pedidos/limite` debe devolver el valor esperado de 5. |

Se considera un error tanto una respuesta HTTP incorrecta como un resultado funcional diferente del esperado.

El script calcula la tasa global de errores y el percentil 90 (p90) utilizando las mediciones individuales de ambos endpoints.

Si se incumple algún criterio, el script finaliza con código de salida `1`, provocando que el job de GitHub Actions sea marcado como fallido.

## 5. Automatización mediante GitHub Actions

Se incorporó el job `control_operativo` al workflow de GitHub Actions.

Este job permite seleccionar manualmente el escenario de ejecución mediante el parámetro `escenario_operativo`.

### 5.1. Configuración de escenarios

Los escenarios se diferencian únicamente por el valor asignado a la variable de entorno `LIMITE_PEDIDOS`.

| Escenario | `LIMITE_PEDIDOS` | Valor esperado | Resultado esperado |
| :--- | :---: | :---: | :---: |
| Inicial | 5 | 5 | APROBADO |
| Problemático | 20 | 5 | FALLIDO |
| Recuperado | 5 | 5 | APROBADO |

En los tres escenarios se utiliza la misma imagen Docker fijada por digest.

El valor esperado se mantiene en 5 pedidos. Por lo tanto, el escenario problemático permite comprobar que el control detecta una configuración incorrecta.

### 5.2. Ejecuciones de GitHub Actions

Se realizaron tres ejecuciones independientes del workflow para comprobar el comportamiento del control operativo.

| Escenario | Configuración | Resultado de ejecución | Enlace |
| :--- | :--- | :---: | :--- |
| Inicial | `LIMITE_PEDIDOS=5` | APROBADO | https://github.com/IsaiJSaransig/Saransig_Isai_Tarea4/actions/runs/50541851406 |
| Problemático | `LIMITE_PEDIDOS=20` | FALLIDO | https://github.com/IsaiJSaransig/Saransig_Isai_Tarea4/actions/runs/50542254361 |
| Recuperado | `LIMITE_PEDIDOS=5` | APROBADO | https://github.com/IsaiJSaransig/Saransig_Isai_Tarea4/actions/runs/50542407944 |

El escenario problemático finalizó como fallido debido a que el endpoint `/pedidos/limite` devolvió un valor diferente del esperado. Esto demuestra que el control operativo identifica errores funcionales e impide que una ejecución incorrecta sea considerada exitosa.

Los escenarios inicial y recuperado finalizaron correctamente al cumplir las validaciones establecidas.

## 6. Resultados del control operativo

Los resultados obtenidos permiten comprobar el comportamiento de la aplicación ante diferentes configuraciones de la variable de entorno.

| Indicador | Inicial | Problemático | Recuperado |
| :--- | :---: | :---: | :---: |
| Solicitudes totales | 40 | 40 | 40 |
| Errores funcionales | 0 | 20 | 0 |
| Tasa de errores | 0 % | 50 % | 0 % |
| Latencia p90 global | 0.68 ms | 0.74 ms | 0.76 ms |
| Límite configurado | 5 | 20 | 5 |
| Límite esperado | 5 | 5 | 5 |
| Resultado | APROBADO | FALLIDO | APROBADO |

## 7. Conclusiones

- Se analizó la imagen Docker mediante Trivy y se identificaron vulnerabilidades en el sistema operativo y las dependencias de Python.
- Se identificó la vulnerabilidad `CVE-2025-8869` en el paquete `pip` y se estableció como acción recomendada su actualización.
- Se implementó un script de control operativo que verifica los endpoints, contabiliza errores y calcula la latencia p90.
- Se comprobó que una configuración incorrecta de `LIMITE_PEDIDOS` provoca el fallo automático del job de GitHub Actions.
- Se verificó que la aplicación vuelve a superar las validaciones cuando se restaura la configuración esperada.
- Los tres escenarios utilizaron la misma imagen Docker identificada por digest, sin reconstruirla ni modificarla.
