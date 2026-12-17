# APP NANY

Aplicación móvil personal hecha con **Flet (Material 3)** y **SQLite** para planificar compras en casa y usarlas con una mano dentro del mercado.

Organiza tus compras en tres niveles: **Mercados → Listas → Ítems**, comparando en todo momento el **precio aproximado** contra el **precio real**.

## Funcionalidades principales

- **Inicio (Dashboard)**:
  - Bienvenida dinámica según la hora del día (*Buenos días / Buenas tardes / Buenas noches / ¿Madrugando, Mariela?*).
  - Clima actual (por defecto **Formosa**) con fondo animado según el estado del tiempo (soleado, nublado, lluvia o noche despejada) usando **WeatherAPI**.
  - Acceso directo a la lista activa, tarjetas de otras listas con filtros (*Todas*, *Pendientes*, *Completadas*) y resumen de gastos de la semana con datos reales de SQLite.
  - Selector de tema **claro / oscuro**.
- **Mercados**: alta, edición y borrado de tiendas/supermercados. Al crear un mercado nuevo, redirige automáticamente a crear una lista con ese mercado seleccionado.
- **Listas**: creación, renombrado y borrado lógico con opción de *Deshacer*.
- **Ítems**:
  - Resumen tejido de gasto real vs. estimado de la lista.
  - Controles rápidos `- / +` de cantidad y carga rápida de precio real o aproximado.
  - Filtros (*Todos*, *Pendientes*, *Comprados*) y borrado con *Deshacer*.

## Estructura del proyecto

```text
src/
├── assets/          # Ícono de la app (icon.png, icon.svg)
├── core/            # Configuración (.env, DB) y tema claro/oscuro
├── database/        # Conexión SQLite y esquema de tablas (markets, lists, items)
├── schemas/         # Modelos Pydantic de validación
├── services/        # Lógica de negocio y consultas (market, lists, items, wheater)
├── views/           # Pantallas Flet (home, lists, items, markets, common)
└── main.py          # Punto de entrada y navegación principal
tests/               # Pruebas unitarias y de integración
```

## Requisitos y configuración

- Python `>= 3.10`
- [uv](https://docs.astral.sh/uv/)

1. Instala las dependencias:

```bash
uv sync
```

2. Crea el archivo `src/.env` con tu clave de [WeatherAPI](https://www.weatherapi.com/) (si no se configura, la app funciona igual sin mostrar el bloque de clima):

```env
WEATHER_API_KEY=tu_api_key
WEATHER_CITY=Formosa
```

## Ejecutar en desarrollo

- **Escritorio**:

```bash
uv run flet run
```

- **Web**:

```bash
uv run flet run --web
```

- **Pruebas**:

```bash
uv run pytest
```

## Compilar el APK para Android

El proyecto incluye `src/assets/icon.png` para el ícono de la aplicación y las dependencias compatibles con Android (`pydantic < 2.14.4` y `tzdata`).

- **APK para teléfonos modernos (`arm64-v8a`, recomendado y más liviano)**:

```bash
uv run flet build apk --arch arm64-v8a --include .env
```

- **APK universal (todas las arquitecturas)**:

```bash
uv run flet build apk --include .env
```

> El flag `--include .env` asegura que `src/.env` se empaquete dentro del APK para que funcione la consulta de clima.

El APK generado queda en `build/apk/app-release.apk` (o `build/apk/app-arm64-v8a-release.apk`). Para instalarlo por USB con depuración activa:

```bash
adb install build/apk/app-release.apk
```
