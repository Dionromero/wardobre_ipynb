import type { TipoCeu } from "../dominio/clima";

const NS = "http://www.w3.org/2000/svg";

// Ícones de traço (stroke) no estilo do resto da interface: sem emojis.
const DESENHOS: Record<TipoCeu, string> = {
  sol: '<circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/>',
  parcial: '<path d="M8.5 6.8a3.8 3.8 0 0 1 6.9 1.9"/><path d="M8.6 2.6v1.4M3.6 7.6H5M4.9 3.9l1 1"/><path d="M7.5 19.5h9.2a3.6 3.6 0 0 0 .4-7.2 5 5 0 0 0-9.6 1.1 3.1 3.1 0 0 0 0 6.1z"/>',
  nuvem: '<path d="M6.8 18.5h10.4a4 4 0 0 0 .5-8 5.6 5.6 0 0 0-10.8 1.3 3.4 3.4 0 0 0-.1 6.7z"/>',
  chuva: '<path d="M6.8 14.5h10.4a4 4 0 0 0 .5-8 5.6 5.6 0 0 0-10.8 1.3 3.4 3.4 0 0 0-.1 6.7z"/><path d="M8.5 17.5l-1 2.5M12.5 17.5l-1 2.5M16.5 17.5l-1 2.5"/>',
  trovoada: '<path d="M6.8 14.5h10.4a4 4 0 0 0 .5-8 5.6 5.6 0 0 0-10.8 1.3 3.4 3.4 0 0 0-.1 6.7z"/><path d="M12.8 15.5l-2.3 3.5h3l-2 3"/>',
  neve: '<path d="M12 3v18M4.2 7.5l15.6 9M4.2 16.5l15.6-9"/><path d="M9.8 4.5L12 6.4l2.2-1.9M9.8 19.5l2.2-1.9 2.2 1.9"/>',
};

const NOMES: Record<TipoCeu, string> = {
  sol: "Céu limpo", parcial: "Parcialmente nublado", nuvem: "Nublado",
  chuva: "Chuva", trovoada: "Trovoada", neve: "Muito frio",
};

export function iconeCeu(tipo: TipoCeu, classe = "h-8 w-8"): SVGSVGElement {
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.4");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("class", classe);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", NOMES[tipo]);
  svg.innerHTML = DESENHOS[tipo]; // desenhos fixos definidos acima, nunca texto vindo da API
  return svg;
}
