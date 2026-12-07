import type { Estilo, Genero, Voto } from "../../dominio/vestuario";
import { API_URL, CIDADE_PADRAO } from "../config";
import type { CenarioVoto, Clima, NovaRoupa, Recomendacao, ResumoVotos } from "./contratos";

/** Erro com a mensagem que a API devolveu (ou uma mensagem amigável de conexão). */
export class ErroApi extends Error {
  constructor(message: string, readonly status?: number) {
    super(message);
    this.name = "ErroApi";
  }
}

async function requisitar<T>(caminho: string, init?: RequestInit): Promise<T> {
  let resp: Response;
  try {
    resp = await fetch(`${API_URL}${caminho}`, init);
  } catch {
    throw new ErroApi(`Não foi possível conectar ao servidor (${API_URL}). Ele está rodando?`);
  }
  const corpo: unknown = await resp.json().catch(() => null);
  if (!resp.ok) {
    const msg = corpo && typeof corpo === "object"
      ? ((corpo as { message?: string; error?: string }).message ?? (corpo as { error?: string }).error)
      : undefined;
    throw new ErroApi(msg ?? `Erro ${resp.status} na API.`, resp.status);
  }
  return corpo as T;
}

function postJson<T>(caminho: string, dados: unknown): Promise<T> {
  return requisitar<T>(caminho, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(dados),
  });
}

export function recomendar(params: { genero: Genero; estilo: Estilo; temp?: number }): Promise<Recomendacao> {
  const qs = new URLSearchParams({ genero: params.genero, estilo: params.estilo, local: CIDADE_PADRAO });
  if (params.temp !== undefined) qs.set("temp", String(params.temp));
  return requisitar<Recomendacao>(`/recomendar/?${qs}`);
}

export const obterClima = () => requisitar<Clima>("/api/clima/");

export const enviarVoto = (cenario: CenarioVoto, voto: Voto) =>
  postJson<{ message: string; votos: ResumoVotos }>("/api/feedback/", { ...cenario, voto });

export const cadastrarRoupa = (roupa: NovaRoupa) => postJson<{ msg: string }>("/api/clothes/", roupa);

/** URL de imagem pronta para o <img>: aceita http(s), data: ou caminho relativo da API. */
export function urlImagem(src: string | null): string | null {
  if (!src) return null;
  return /^(https?:|data:)/.test(src) ? src : `${API_URL}${src}`;
}
