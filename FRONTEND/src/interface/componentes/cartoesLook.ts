import type { Parte } from "../../dominio/vestuario";
import { urlImagem } from "../../infraestrutura/api/cliente";
import type { Recomendacao } from "../../infraestrutura/api/contratos";
import { $, criar } from "../dom";

const TITULOS: Record<Parte, string> = {
  cima: "Parte de cima",
  baixo: "Parte de baixo",
  casaco: "Por cima",
};

const NS = "http://www.w3.org/2000/svg";

/** Gancho de cabide desenhado em traço: prende o cartão no varão da arara. */
function gancho(): SVGSVGElement {
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 40 28");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.6");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("class", "mx-auto -mt-[13px] h-7 w-10 text-floresta");
  svg.setAttribute("aria-hidden", "true");
  svg.innerHTML = '<path d="M20 26V17M20 17c0-5 7-4 7-9.5a7 7 0 0 0-14 0"/>';
  return svg;
}

/** Setinha do "Por que esta peça?": gira quando a explicação abre. */
function seta(): SVGSVGElement {
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 12 8");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.5");
  svg.setAttribute("class", "h-2 w-3 transition-transform duration-200 group-open:rotate-180");
  svg.setAttribute("aria-hidden", "true");
  svg.innerHTML = '<path d="M1 1.5l5 5 5-5"/>';
  return svg;
}

interface Cartao {
  raiz: HTMLElement;
  img: HTMLImageElement;
  nome: HTMLElement;
  passos: HTMLOListElement;
  explicacao: HTMLDetailsElement;
}

/** As três peças do look penduradas na arara, cada uma com foto, nome e as perguntas da árvore. */
export function criarCartoesLook() {
  const grade = $("gradeLook");
  const cartoes = {} as Record<Parte, Cartao>;

  (Object.keys(TITULOS) as Parte[]).forEach((parte, i) => {
    // No celular as peças ficam empilhadas: cada uma ganha seu trecho de varão.
    const raiz = criar("article", "relative origin-top before:absolute before:inset-x-0 before:top-0 before:h-[3px] before:rounded-full before:bg-floresta sm:before:hidden");
    raiz.style.animationDelay = `${i * 110}ms`;
    raiz.setAttribute("aria-busy", "false");

    const etiqueta = criar("div", "rounded-xl bg-linho px-4 pb-5 pt-4 shadow-suave ring-1 ring-costura/50 sm:px-5 sm:pt-5");
    const cabecalho = criar("div", "flex items-baseline justify-between");
    cabecalho.append(
      criar("h2", "rotulo", TITULOS[parte]),
      criar("span", "font-display text-sm text-salvia", String(i + 1).padStart(2, "0")),
    );

    const moldura = criar("div", "relative mt-3 aspect-[3/4] overflow-hidden rounded-lg bg-areia/60");
    const vazio = criar("p", "absolute inset-0 grid place-items-center px-6 text-center font-display text-sm italic text-grafite/70", "Aguardando o look");
    const img = criar("img", "absolute inset-0 h-full w-full object-cover opacity-0 mix-blend-multiply transition-opacity duration-500");
    img.alt = "";
    img.decoding = "async";
    img.addEventListener("load", () => img.classList.replace("opacity-0", "opacity-100"));
    moldura.append(vazio, img);

    const nome = criar("p", "mt-4 font-display text-2xl leading-tight text-floresta", "—");

    const explicacao = criar("details", "group mt-3 text-sm text-grafite");
    explicacao.hidden = true;
    const resumo = criar(
      "summary",
      "inline-flex cursor-pointer list-none select-none items-center gap-1.5 text-xs font-medium text-floresta/80 transition-colors hover:text-floresta [&::-webkit-details-marker]:hidden",
      "Por que esta peça?",
    );
    resumo.append(seta());
    const passos = criar("ol", "mt-3 max-h-48 list-decimal space-y-1.5 overflow-y-auto rounded-lg bg-areia/50 py-3 pl-8 pr-3 text-xs leading-relaxed marker:text-salvia scrollbar-fina");
    explicacao.append(resumo, passos);

    etiqueta.append(cabecalho, moldura, nome, explicacao);
    raiz.append(gancho(), etiqueta);
    grade.append(raiz);
    cartoes[parte] = { raiz, img, nome, passos, explicacao };
  });

  function carregando(ativo: boolean) {
    for (const c of Object.values(cartoes)) {
      c.raiz.setAttribute("aria-busy", String(ativo));
      c.raiz.classList.toggle("opacity-60", ativo);
    }
  }

  /** O look novo chega balançando no cabide: o único movimento da página que não é resposta a um clique. */
  function balancar(raiz: HTMLElement) {
    raiz.classList.remove("animate-balanco");
    void raiz.offsetWidth; // reinicia a animação
    raiz.classList.add("animate-balanco");
  }

  function mostrar(rec: Recomendacao) {
    for (const parte of Object.keys(cartoes) as Parte[]) {
      const c = cartoes[parte];
      const peca = rec.look[parte];
      const src = urlImagem(rec.imagens[parte]);

      c.img.classList.replace("opacity-100", "opacity-0");
      c.nome.textContent = peca ?? "Nada por cima";
      c.nome.classList.toggle("text-grafite", !peca);
      c.nome.classList.toggle("italic", !peca);
      c.img.alt = peca ?? "";
      if (peca && src) c.img.src = src;
      else c.img.removeAttribute("src");
      const vazio = c.img.previousElementSibling as HTMLElement;
      vazio.textContent = peca ? "" : "Está quente demais para uma terceira peça";

      const caminho = rec.explicacao[parte] ?? [];
      c.passos.replaceChildren(...caminho.map((passo) => criar("li", "", passo)));
      c.passos.append(criar("li", "font-medium text-floresta", peca ?? "Nenhuma terceira peça"));
      c.explicacao.hidden = caminho.length === 0;
      c.explicacao.open = false;
      balancar(c.raiz);
    }
  }

  return { carregando, mostrar };
}
