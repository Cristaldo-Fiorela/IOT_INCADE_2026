import { NextResponse } from "next/server";
import { pool } from "@/lib/db";
import type { Resumen } from "@/lib/tipos";

const GARAGE_ID = 1;

// Con Cache Components, un GET que consulta la base se ejecuta en cada pedido: no hace falta configurar nada más.
export async function GET() {
  if (!process.env.DATABASE_URL) {
    return NextResponse.json({ error: "Falta DATABASE_URL en el archivo .env.local" }, { status: 500 });
  }

  try {
    const [estado, lugares, eventos, porHora, alertas, config] = await Promise.all([
      pool.query(
        `SELECT total::int, ocupados::int, libres::int FROM estado_garage WHERE garage_id = $1`,
        [GARAGE_ID],
      ),
      pool.query(
        `SELECT l.codigo, l.zona, l.ocupado,
                (SELECT to_char(max(e.ts), 'HH24:MI') FROM evento e WHERE e.lugar_id = l.id) AS desde
         FROM lugar l
         WHERE l.garage_id = $1 AND l.activo
         ORDER BY l.zona, l.numero`,
        [GARAGE_ID],
      ),
      pool.query(
        `SELECT l.codigo, e.tipo, to_char(e.ts, 'HH24:MI') AS hora
         FROM evento e JOIN lugar l ON l.id = e.lugar_id
         WHERE l.garage_id = $1
         ORDER BY e.ts DESC, e.id DESC
         LIMIT 8`,
        [GARAGE_ID],
      ),
      pool.query(
        `SELECT EXTRACT(HOUR FROM e.ts)::int AS hora,
                COUNT(*) FILTER (WHERE e.tipo = 'entrada')::int AS entradas,
                COUNT(*) FILTER (WHERE e.tipo = 'salida')::int AS salidas
         FROM evento e JOIN lugar l ON l.id = e.lugar_id
         WHERE l.garage_id = $1
         GROUP BY 1
         ORDER BY 1`,
        [GARAGE_ID],
      ),
      pool.query(
        `SELECT tipo, to_char(ts, 'HH24:MI') AS hora
         FROM alerta WHERE garage_id = $1
         ORDER BY id DESC
         LIMIT 6`,
        [GARAGE_ID],
      ),
      pool.query(
        `SELECT clave, valor FROM config
         WHERE clave IN ('alerta_casi_lleno_libres', 'alerta_liberado_libres')`,
      ),
    ]);

    const fila = estado.rows[0] ?? { total: 0, ocupados: 0, libres: 0 };
    const umbral = (clave: string): number | null => {
      const v = config.rows.find((r) => r.clave === clave)?.valor;
      return v === undefined ? null : Number(v);
    };
    const casiLleno = umbral("alerta_casi_lleno_libres");
    const liberado = umbral("alerta_liberado_libres");
    const ultima = alertas.rows[0] ?? null;

    const resumen: Resumen = {
      estado: {
        total: fila.total,
        ocupados: fila.ocupados,
        libres: fila.libres,
        porcentaje: fila.total ? Math.round((fila.ocupados / fila.total) * 100) : 0,
      },
      lugares: lugares.rows,
      eventos: eventos.rows,
      porHora: porHora.rows,
      alertas: alertas.rows,
      alertaActiva: ultima && ultima.tipo === "casi_lleno" ? ultima : null,
      umbrales: casiLleno !== null && liberado !== null ? { casiLleno, liberado } : null,
    };
    return NextResponse.json(resumen);
  } catch (e) {
    console.error("Error leyendo la base:", e);
    const detalle = e instanceof Error ? e.message : "error desconocido";
    return NextResponse.json({ error: `No se pudo leer la base de datos (${detalle})` }, { status: 500 });
  }
}
