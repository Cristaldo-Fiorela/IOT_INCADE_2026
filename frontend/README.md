# Estacionamiento inteligente – panel web

Panel hecho con Next.js y TypeScript que lee la base de datos del proyecto y muestra:

- lugares libres y ocupados (con porcentaje de ocupación),
- un plano de los lugares,
- los últimos movimientos y los movimientos por hora,
- el historial de alertas y un aviso cuando el estacionamiento está casi lleno,
- el video de la cámara con los lugares marcados (cuando el detector lo publique).

## Cómo correrlo

Necesita Node.js 20.9 o superior.

1. Instalar las dependencias: `npm install`
2. Copiar `.env.example` como `.env.local` y completar `DATABASE_URL` con tu usuario, clave y la IP de la base.
3. Iniciar: `npm run dev` y abrir http://localhost:3000

La página consulta `/api/resumen` cada 3 segundos. Esa ruta lee las tablas `lugar`, `evento`, `alerta` y `config`, y la vista `estado_garage`.
