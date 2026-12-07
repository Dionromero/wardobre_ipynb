/** Faixas de temperatura e tipo de céu (mesmos limites de FaixaClima em BACKEND/app/dominio/vestuario/cenario.py). */

export type TipoCeu = "sol" | "parcial" | "nuvem" | "chuva" | "trovoada" | "neve";

export interface FaixaTemperatura {
  label: string;
  ceu: TipoCeu;
}

export function faixaTemperatura(temp: number): FaixaTemperatura {
  if (temp < 10) return { label: "Muito frio", ceu: "neve" };
  if (temp < 15) return { label: "Frio", ceu: "nuvem" };
  if (temp < 22) return { label: "Ameno", ceu: "parcial" };
  if (temp < 30) return { label: "Quente", ceu: "sol" };
  return { label: "Calor intenso", ceu: "sol" };
}

/** Converte a descrição do provedor de clima ("Chuva irregular nas proximidades") num tipo de céu. */
export function tipoCeu(texto: string | undefined): TipoCeu {
  const c = (texto ?? "").toLowerCase();
  if (/trovoada|thunder/.test(c)) return "trovoada";
  if (/neve|snow|granizo|sleet/.test(c)) return "neve";
  if (/chuva|chuvisco|garoa|rain|drizzle/.test(c)) return "chuva";
  if (/parcial|partly|poucas nuvens/.test(c)) return "parcial";
  if (/nublado|encoberto|nuvens|neblina|nevoeiro|cloud|overcast|mist|fog/.test(c)) return "nuvem";
  return "sol";
}
