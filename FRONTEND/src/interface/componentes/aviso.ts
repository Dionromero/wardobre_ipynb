import { criar } from "../dom";

type TipoAviso = "erro" | "sucesso" | "info";

const ESTILO: Record<TipoAviso, string> = {
  erro: "border-tijolo bg-linho text-tijolo",
  sucesso: "border-floresta bg-floresta text-linho",
  info: "border-costura bg-linho text-tinta",
};

let pilha: HTMLElement | null = null;

function obterPilha(): HTMLElement {
  if (!pilha) {
    pilha = criar("div", "fixed bottom-4 right-4 left-4 sm:left-auto z-50 flex flex-col gap-2 sm:w-96");
    pilha.setAttribute("role", "status");
    pilha.setAttribute("aria-live", "polite");
    document.body.append(pilha);
  }
  return pilha;
}

/** Mostra um aviso na tela (substitui os alert() antigos, que travavam a página). */
export function avisar(mensagem: string, tipo: TipoAviso = "info", duracaoMs = 5000): void {
  const el = criar(
    "div",
    `rounded-sm border px-4 py-3 text-sm shadow-[0_8px_24px_-12px_rgb(34_40_31/0.45)] ${ESTILO[tipo]}`,
    mensagem,
  );
  obterPilha().append(el);
  setTimeout(() => el.remove(), duracaoMs);
}
