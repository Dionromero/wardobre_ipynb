import { ESTILOS, ehEstilo, ehGenero, type Estilo, type Genero } from "../../dominio/vestuario";
import { $, criar } from "../dom";

/** Nome de cada estilo no chip e na frase de resumo ("Look feminino, no estilo de inverno."). */
const NOMES: Record<Estilo, { chip: string; frase: string }> = {
  Casual: { chip: "Casual", frase: "casual" },
  Formal: { chip: "Formal", frase: "formal" },
  Esportivo: { chip: "Esportivo", frase: "esportivo" },
  Inverno: { chip: "Inverno", frase: "de inverno" },
  Verao: { chip: "Verão", frase: "de verão" },
  Streetwear: { chip: "Streetwear", frase: "streetwear" },
  Minimalista: { chip: "Minimalista", frase: "minimalista" },
  Vintage: { chip: "Vintage", frase: "vintage" },
  Y2K: { chip: "Y2K", frase: "Y2K" },
  Boho: { chip: "Boho", frase: "boho" },
  Grunge: { chip: "Grunge", frase: "grunge" },
  Preppy: { chip: "Preppy", frase: "preppy" },
  Glam: { chip: "Glam", frase: "glam" },
  Workwear: { chip: "Workwear", frase: "workwear" },
};

const GENERO_FRASE: Record<Genero, string> = { male: "masculino", female: "feminino", unisex: "unissex" };

const CHIP =
  "inline-flex select-none items-center rounded-full border border-costura bg-linho px-4 py-2 text-sm text-tinta " +
  "transition-colors duration-200 hover:border-floresta/50 " +
  "peer-checked:border-floresta peer-checked:bg-floresta peer-checked:text-linho peer-checked:shadow-botao " +
  "peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-floresta";

export interface EscolhaLook {
  genero: Genero;
  estilo: Estilo;
}

/** Gênero (controle segmentado do HTML) + estilo (chips gerados aqui), com a frase de resumo ao vivo. */
export function criarEscolhaLook(form: HTMLFormElement) {
  const grade = $("gradeEstilos");
  const fraseGenero = $("fraseGenero");
  const fraseEstilo = $("fraseEstilo");

  ESTILOS.forEach((estilo, i) => {
    const input = criar("input", "peer sr-only");
    input.type = "radio";
    input.name = "estilo";
    input.value = estilo;
    input.checked = i === 0;
    const chip = criar("label", "cursor-pointer");
    chip.append(input, criar("span", CHIP, NOMES[estilo].chip));
    grade.append(chip);
  });

  const marcado = (nome: string) =>
    form.querySelector<HTMLInputElement>(`input[name="${nome}"]:checked`)?.value ?? "";

  function obter(): EscolhaLook | null {
    const genero = marcado("genero");
    const estilo = marcado("estilo");
    return ehGenero(genero) && ehEstilo(estilo) ? { genero, estilo } : null;
  }

  function atualizarFrase() {
    const escolha = obter();
    if (!escolha) return;
    fraseGenero.textContent = GENERO_FRASE[escolha.genero];
    fraseEstilo.textContent = NOMES[escolha.estilo].frase;
  }

  form.addEventListener("change", atualizarFrase);
  atualizarFrase();
  return { obter };
}
