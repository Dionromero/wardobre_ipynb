/** Contratos da API Flask (BACKEND/app/interfaces/http): o formato exato das respostas. */
import type { Estilo, Genero, Parte } from "../../dominio/vestuario";

/** GET /recomendar/ */
export interface Recomendacao {
  status: "success";
  temperatura: number;
  simulado: boolean;
  origem_clima: string;
  categoria_clima: string;
  look: { cima: string; baixo: string; casaco: string | null; pes: string };
  imagens: { cima: string | null; baixo: string | null; casaco: string | null; pes: string };
  /** Perguntas que cada árvore fez até escolher a peça. */
  explicacao: Record<Parte, string[]>;
}

/** GET /api/clima/ */
export interface HoraPrevisao {
  time: string;
  temp_c: number;
  humidity: number;
  chance_of_rain: number;
  wind_kph: number;
  condition: { text: string };
}

export interface Clima {
  location: { name: string };
  current: { temp_c: number; humidity: number; wind_kph: number; condition: { text: string } };
  forecast: { forecastday: { hour: HoraPrevisao[] }[] };
}

/** GET/POST /api/feedback/ */
export interface ResumoVotos {
  total: number;
  gostei: number;
  nao_gostei: number;
}

export interface CenarioVoto {
  temperatura: number;
  genero: Genero;
  estilo: Estilo;
  look: { cima: string; baixo: string; casaco: string };
}

/** POST /api/clothes/ */
export interface NovaRoupa {
  name: string;
  image_path: string;
  tags: string[];
}
