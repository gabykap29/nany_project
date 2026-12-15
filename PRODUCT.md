# Product

<!-- impeccable:product-schema 1 -->

## Platform

android

## Stack

Flet 1.1.4 (Python), Material 3 theming, SQLite local storage.

## Users

Una sola persona: la esposa del desarrollador. Planifica la compra en casa con calma y usa la app dentro del mercado, con el teléfono en una mano. Ambas situaciones tienen el mismo peso.

## Product Purpose

Aplicación de compras personal: organiza mercados, listas de compra e ítems con cantidad, precio aproximado y precio real. El éxito es retomar y completar una compra sin fricción.

## Positioning

App hecha a medida para una persona, no una app genérica de listas. Modela mercados → listas → ítems y compara precio aproximado contra precio real.

## Operating Context

Se usa en casa (planificación) y en la tienda (compra en curso, una mano, luz variable). Datos guardados localmente en SQLite (`markets`, `lists`, `items`).

## Capabilities and Constraints

- Nombre del producto: APP NANY.
- Modo claro y modo oscuro, siempre a elección del usuario.
- Acción principal de inicio: continuar la lista activa.
- Esquema de BD con errores de SQL pendientes de corregir (`src/database/schemas.py`).
- Aún indefinido: pantallas posteriores, si hay varios usuarios, si hay sincronización.

## Brand Commitments

Nombre "APP NANY". Al usuario final (la esposa) no le gusta el rosado: queda descartado como color de marca. Sin otros compromisos confirmados; paleta elegida: violeta y lila suave con acento durazno.

## Evidence on Hand

Sin contenido real todavía; las listas de la pantalla de inicio son datos de ejemplo y no deben tratarse como reales.

## Product Principles

- Retomar la compra en curso debe costar un toque.
- Debe funcionar con una mano y en el mercado, no solo en casa.
- Planificar y comprar tienen el mismo peso.
- Los precios aproximado y real son el dato distintivo; deben ser fáciles de comparar.

## Accessibility & Inclusion

Uso con una mano y en exteriores: objetivos táctiles amplios y buen contraste en ambos modos.
