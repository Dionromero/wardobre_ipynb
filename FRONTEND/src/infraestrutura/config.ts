/** Endereço da API Flask. Mude com VITE_API_URL no arquivo .env do FRONTEND. */
export const API_URL = (import.meta.env.VITE_API_URL ?? "http://127.0.0.1:5000").replace(/\/$/, "");

export const CIDADE_PADRAO = "Curitiba";
