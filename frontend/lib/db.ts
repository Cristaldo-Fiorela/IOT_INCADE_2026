import { Pool } from "pg";

// Un solo pool para todo el servidor (en desarrollo, Next recarga los archivos y sin esto abriría conexiones de más).
const global = globalThis as unknown as { pgPool?: Pool };

export const pool =
  global.pgPool ??
  new Pool({
    connectionString: process.env.DATABASE_URL,
    max: 5,
    connectionTimeoutMillis: 4000,
  });

if (process.env.NODE_ENV !== "production") global.pgPool = pool;
