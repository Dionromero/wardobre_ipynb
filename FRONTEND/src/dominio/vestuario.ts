/** Domínio de vestuário: os mesmos conceitos de BACKEND/app/dominio/vestuario. */

export const GENEROS = ["male", "female", "unisex"] as const;
export type Genero = (typeof GENEROS)[number];

export const ESTILOS = [
  "Casual", "Formal", "Esportivo", "Inverno", "Verao", "Streetwear", "Minimalista",
  "Vintage", "Y2K", "Boho", "Grunge", "Preppy", "Glam", "Workwear",
] as const;
export type Estilo = (typeof ESTILOS)[number];

export const PARTES = ["cima", "baixo", "casaco"] as const;
export type Parte = (typeof PARTES)[number];

/** Faixa de temperatura suportada pelo modelo (BACKEND: TEMP_MIN / TEMP_MAX). */
export const TEMP_MIN = -20;
export const TEMP_MAX = 50;

export type Voto = 1 | -1;

export const ehGenero = (v: string): v is Genero => (GENEROS as readonly string[]).includes(v);
export const ehEstilo = (v: string): v is Estilo => (ESTILOS as readonly string[]).includes(v);
