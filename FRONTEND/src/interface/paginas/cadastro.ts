import "../styles.css";
import { cadastrarRoupa, ErroApi } from "../../infraestrutura/api/cliente";
import { avisar } from "../componentes/aviso";
import { $, criar } from "../dom";

const form = $("formCadastro", HTMLFormElement);
const nome = $("nomeRoupa", HTMLInputElement);
const imagem = $("imgRoupa", HTMLInputElement);
const caixaTags = $("caixaTags");
const campoTag = $("campoTag", HTMLInputElement);
const previa = $("previaImagem", HTMLImageElement);
const btnSalvar = $("btnSalvar", HTMLButtonElement);

let tags: string[] = [];

function renderizarTags() {
  caixaTags.querySelectorAll("[data-tag]").forEach((el) => el.remove());
  tags.forEach((tag, i) => {
    const chip = criar("span", "flex items-center gap-1 rounded-full bg-broto py-1 pl-3 pr-1 text-sm text-floresta");
    chip.dataset.tag = tag;
    const remover = criar("button", "rounded-full px-1.5 text-base leading-none hover:bg-floresta hover:text-linho", "×");
    remover.type = "button";
    remover.setAttribute("aria-label", `Remover tag ${tag}`);
    remover.addEventListener("click", () => {
      tags.splice(i, 1);
      renderizarTags();
      campoTag.focus();
    });
    chip.append(criar("span", "", tag), remover);
    caixaTags.insertBefore(chip, campoTag);
  });
}

function adicionarTag() {
  const valor = campoTag.value.replace(/,/g, "").trim();
  if (valor && !tags.some((t) => t.toLowerCase() === valor.toLowerCase())) {
    tags.push(valor);
    renderizarTags();
  }
  campoTag.value = "";
}

caixaTags.addEventListener("click", (e) => {
  if (e.target === caixaTags) campoTag.focus();
});
campoTag.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === ",") {
    e.preventDefault();
    adicionarTag();
  } else if (e.key === "Backspace" && campoTag.value === "" && tags.length > 0) {
    tags.pop();
    renderizarTags();
  }
});
campoTag.addEventListener("blur", adicionarTag);

imagem.addEventListener("input", () => {
  const ok = imagem.validity.valid && imagem.value !== "";
  previa.hidden = !ok;
  if (ok) previa.src = imagem.value;
});
previa.addEventListener("error", () => (previa.hidden = true));

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  adicionarTag();
  if (!form.reportValidity()) return;

  btnSalvar.disabled = true;
  try {
    await cadastrarRoupa({ name: nome.value.trim(), image_path: imagem.value.trim(), tags });
    avisar(`${nome.value.trim()} entrou no guarda-roupa.`, "sucesso");
    form.reset();
    tags = [];
    renderizarTags();
    previa.hidden = true;
  } catch (err) {
    avisar(err instanceof ErroApi ? err.message : "A peça não foi cadastrada: o servidor não respondeu. Tente de novo.", "erro");
  } finally {
    btnSalvar.disabled = false;
  }
});
