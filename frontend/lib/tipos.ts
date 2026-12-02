export type Lugar = {
  codigo: string;
  zona: string;
  ocupado: boolean;
  desde: string | null; // hora (HH:MM) del último cambio de estado
};

export type Evento = {
  codigo: string;
  tipo: "entrada" | "salida";
  hora: string;
};

export type PorHora = {
  hora: number;
  entradas: number;
  salidas: number;
};

export type Alerta = {
  tipo: "casi_lleno" | "liberado";
  hora: string;
};

export type Resumen = {
  estado: { total: number; ocupados: number; libres: number; porcentaje: number };
  lugares: Lugar[];
  eventos: Evento[];
  porHora: PorHora[];
  alertas: Alerta[];
  alertaActiva: Alerta | null; // la última alerta, si todavía está en "casi lleno"
  umbrales: { casiLleno: number; liberado: number } | null;
};
