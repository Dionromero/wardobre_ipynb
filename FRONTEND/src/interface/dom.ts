/** Busca um elemento pelo id e falha cedo (com mensagem clara) se o HTML não tiver esse id. */
export function $<T extends HTMLElement = HTMLElement>(id: string, tipo?: new () => T): T {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Elemento #${id} não encontrado no HTML.`);
  if (tipo && !(el instanceof tipo)) throw new Error(`#${id} não é um ${tipo.name}.`);
  return el as T;
}

/** Cria um elemento com classes e texto (sempre via textContent: nada de HTML vindo da API). */
export function criar<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  classes = "",
  texto?: string,
): HTMLElementTagNameMap[K] {
  const el = document.createElement(tag);
  if (classes) el.className = classes;
  if (texto !== undefined) el.textContent = texto;
  return el;
}

export function limitar(valor: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, valor));
}
