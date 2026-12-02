"use client";

import { useEffect, useState, type ReactNode } from "react";
import type { Alerta, Evento, Lugar, PorHora, Resumen } from "@/lib/tipos";

const STREAM_URL = process.env.NEXT_PUBLIC_STREAM_URL ?? "";
const CADA_MS = 3000;

export default function Dashboard() {
  const [datos, setDatos] = useState<Resumen | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let activo = true;
    async function cargar() {
      try {
        const res = await fetch("/api/resumen", { cache: "no-store" });
        const json = await res.json();
        if (!res.ok) throw new Error(json.error ?? "No se pudo leer el estado");
        if (activo) {
          setDatos(json as Resumen);
          setError(null);
        }
      } catch (e) {
        if (activo) setError(e instanceof Error ? e.message : "No se pudo leer el estado");
      }
    }
    cargar();
    const id = setInterval(cargar, CADA_MS);
    return () => {
      activo = false;
      clearInterval(id);
    };
  }, []);

  const ocupados = datos?.lugares.filter((l) => l.ocupado) ?? [];
  const libres = datos?.lugares.filter((l) => !l.ocupado) ?? [];

  return (
    <main className="mx-auto flex max-w-[1400px] flex-col gap-5 p-4 sm:p-6">
      <header className="flex flex-wrap items-baseline justify-between gap-2">
        <h1 className="text-2xl font-extrabold">Estacionamiento inteligente</h1>
        <p className="text-sm text-tenue">Se actualiza cada {CADA_MS / 1000} segundos</p>
      </header>

      {error && (
        <div role="alert" className="rounded-xl border border-ocupado bg-ocupado/10 p-4 text-sm">
          {error}. Revisá que la base esté encendida y que <code>DATABASE_URL</code> sea correcta.
        </div>
      )}

      {datos?.alertaActiva && (
        <div role="alert" className="rounded-xl border border-aviso bg-aviso/10 p-4">
          <p className="font-extrabold text-aviso">Estacionamiento casi lleno</p>
          <p className="text-sm">
            Quedan {datos.estado.libres} lugares libres. Alerta registrada a las {datos.alertaActiva.hora}.
          </p>
        </div>
      )}

      {!datos && !error && <p className="text-tenue">Cargando…</p>}

      {datos && (
        <>
          <div className="grid gap-5 lg:grid-cols-[1fr_1.8fr_1fr]">
            <Tarjeta titulo="Ocupados" className="order-2 lg:order-none">
              <Numero valor={datos.estado.ocupados} total={datos.estado.total} color="text-ocupado" />
              <div className="h-2.5 overflow-hidden rounded-full bg-borde" aria-hidden="true">
                <div className="h-full bg-ocupado" style={{ width: `${datos.estado.porcentaje}%` }} />
              </div>
              <p className="text-sm text-tenue">{datos.estado.porcentaje} % de ocupación</p>
              <ListaLugares lugares={ocupados} vacio="No hay lugares ocupados." etiqueta="desde" />
            </Tarjeta>

            <div className="order-first flex flex-col gap-5 lg:order-none">
              <Camara />
              <Tarjeta titulo="Plano de lugares">
                <Plano lugares={datos.lugares} />
              </Tarjeta>
            </div>

            <Tarjeta titulo="Disponibles" className="order-3 lg:order-none">
              <Numero valor={datos.estado.libres} total={datos.estado.total} color="text-libre" />
              <ListaLugares lugares={libres} vacio="No quedan lugares libres." etiqueta="libre desde" />
            </Tarjeta>
          </div>

          <div className="grid gap-5 lg:grid-cols-3">
            <Tarjeta titulo="Últimos movimientos">
              <Eventos eventos={datos.eventos} />
            </Tarjeta>
            <Tarjeta titulo="Movimientos por hora">
              <GraficoHoras datos={datos.porHora} />
            </Tarjeta>
            <Tarjeta titulo="Alertas">
              <Alertas alertas={datos.alertas} umbrales={datos.umbrales} />
            </Tarjeta>
          </div>
        </>
      )}
    </main>
  );
}

function Tarjeta({ titulo, children, className = "" }: { titulo: string; children: ReactNode; className?: string }) {
  return (
    <section className={`flex flex-col gap-3 rounded-2xl bg-panel p-5 ${className}`}>
      <h2 className="text-sm font-semibold uppercase tracking-wide text-tenue">{titulo}</h2>
      {children}
    </section>
  );
}

function Numero({ valor, total, color }: { valor: number; total: number; color: string }) {
  return (
    <p className="flex items-baseline gap-2" aria-live="polite">
      <span className={`text-6xl font-extrabold leading-none ${color}`}>{valor}</span>
      <span className="text-lg text-tenue">de {total}</span>
    </p>
  );
}

function Camara() {
  return (
    <section className="flex flex-col gap-3 rounded-2xl bg-panel p-5">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-tenue">Cámara</h2>
        {STREAM_URL && <span className="text-xs font-semibold text-ocupado">● EN VIVO</span>}
      </div>
      <div className="aspect-[16/10] overflow-hidden rounded-xl bg-fondo">
        {STREAM_URL ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={STREAM_URL} alt="Vista de la cámara con los lugares marcados en verde (libre) o rojo (ocupado)" className="h-full w-full object-contain" />
        ) : (
          <div className="flex h-full items-center justify-center rounded-xl border border-dashed border-borde p-6 text-center text-sm text-tenue">
            Acá se verá el video con los lugares marcados cuando el detector esté publicando la imagen.
          </div>
        )}
      </div>
      <p className="flex gap-4 text-xs text-tenue">
        <span><b className="text-libre">■</b> Libre</span>
        <span><b className="text-ocupado">■</b> Ocupado</span>
      </p>
    </section>
  );
}

function Plano({ lugares }: { lugares: Lugar[] }) {
  const zonas = [...new Set(lugares.map((l) => l.zona))];
  return (
    <div className="flex flex-col gap-2">
      {zonas.map((z) => (
        <div key={z} className="flex flex-wrap items-center gap-2">
          <span className="w-5 text-xs text-tenue">{z}</span>
          {lugares
            .filter((l) => l.zona === z)
            .map((l) => (
              <span
                key={l.codigo}
                aria-label={`${l.codigo}: ${l.ocupado ? "ocupado" : "libre"}`}
                className={`rounded-md px-2.5 py-1 text-sm font-semibold ${
                  l.ocupado ? "bg-ocupado text-fondo" : "border-2 border-libre text-libre"
                }`}
              >
                {l.codigo}
              </span>
            ))}
        </div>
      ))}
    </div>
  );
}

function ListaLugares({ lugares, vacio, etiqueta }: { lugares: Lugar[]; vacio: string; etiqueta: string }) {
  if (lugares.length === 0) return <p className="text-sm text-tenue">{vacio}</p>;
  return (
    <ul className="flex flex-col divide-y divide-borde text-sm">
      {lugares.map((l) => (
        <li key={l.codigo} className="flex justify-between py-1.5">
          <span className="font-semibold">{l.codigo}</span>
          <span className="text-tenue">{l.desde ? `${etiqueta} ${l.desde}` : "sin movimientos"}</span>
        </li>
      ))}
    </ul>
  );
}

function Eventos({ eventos }: { eventos: Evento[] }) {
  if (eventos.length === 0) return <p className="text-sm text-tenue">Todavía no hay movimientos.</p>;
  return (
    <ul className="flex flex-col divide-y divide-borde text-sm">
      {eventos.map((e, i) => (
        <li key={`${e.codigo}-${e.hora}-${i}`} className="flex items-center justify-between py-1.5">
          <span className="text-tenue">{e.hora}</span>
          <span className="font-semibold">{e.codigo}</span>
          <span className={e.tipo === "entrada" ? "text-ocupado" : "text-libre"}>
            {e.tipo === "entrada" ? "ocupó" : "liberó"}
          </span>
        </li>
      ))}
    </ul>
  );
}

function GraficoHoras({ datos }: { datos: PorHora[] }) {
  if (datos.length === 0) return <p className="text-sm text-tenue">Todavía no hay movimientos.</p>;
  const max = Math.max(...datos.flatMap((d) => [d.entradas, d.salidas]), 1);
  return (
    <div className="flex flex-col gap-2">
      <div className="flex h-28 items-end gap-3">
        {datos.map((d) => (
          <div key={d.hora} className="flex h-full flex-1 items-end justify-center gap-1">
            <div
              title={`${d.entradas} entradas`}
              className="w-3 rounded-t bg-ocupado"
              style={{ height: `${(d.entradas / max) * 100}%` }}
            />
            <div
              title={`${d.salidas} salidas`}
              className="w-3 rounded-t bg-libre"
              style={{ height: `${(d.salidas / max) * 100}%` }}
            />
          </div>
        ))}
      </div>
      <div className="flex gap-3 text-center text-xs text-tenue">
        {datos.map((d) => (
          <div key={d.hora} className="flex-1">
            <p>{d.hora} h</p>
            <p>{d.entradas} / {d.salidas}</p>
          </div>
        ))}
      </div>
      <p className="flex gap-4 text-xs text-tenue">
        <span><b className="text-ocupado">■</b> Entradas</span>
        <span><b className="text-libre">■</b> Salidas</span>
      </p>
    </div>
  );
}

function Alertas({ alertas, umbrales }: { alertas: Alerta[]; umbrales: Resumen["umbrales"] }) {
  return (
    <div className="flex flex-col gap-3">
      {alertas.length === 0 ? (
        <p className="text-sm text-tenue">Todavía no hubo alertas.</p>
      ) : (
        <ul className="flex flex-col divide-y divide-borde text-sm">
          {alertas.map((a, i) => (
            <li key={`${a.tipo}-${a.hora}-${i}`} className="flex justify-between py-1.5">
              <span className="text-tenue">{a.hora}</span>
              <span className={a.tipo === "casi_lleno" ? "font-semibold text-aviso" : "text-libre"}>
                {a.tipo === "casi_lleno" ? "Casi lleno" : "Hay lugares disponibles"}
              </span>
            </li>
          ))}
        </ul>
      )}
      {umbrales && (
        <p className="text-xs text-tenue">
          Se avisa con {umbrales.casiLleno} lugares libres o menos, y se informa que hay lugar de nuevo con{" "}
          {umbrales.liberado} o más.
        </p>
      )}
    </div>
  );
}
