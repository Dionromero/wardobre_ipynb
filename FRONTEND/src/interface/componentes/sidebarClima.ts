import { faixaTemperatura, tipoCeu } from "../../dominio/clima";
import type { Clima } from "../../infraestrutura/api/contratos";
import { $, criar } from "../dom";
import { iconeCeu } from "../icones";

/** Coluna verde: clima real (API) ou temperatura simulada, e a previsão das próximas horas. */
export function criarSidebarClima() {
  const rotulo = $("sidebarRotulo");
  const ponto = $("sidebarPonto");
  const temp = $("climaTemp");
  const icone = $("climaIcone");
  const condicao = $("climaCondicao");
  const umidade = $("climaUmidade");
  const chuva = $("climaChuva");
  const data = $("climaData");
  const tabela = $("previsaoCorpo", HTMLTableSectionElement);
  const btnPrevisao = $("btnPrevisao", HTMLButtonElement);
  const painelPrevisao = $("painelPrevisao");

  data.textContent = new Date().toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long" });

  btnPrevisao.addEventListener("click", () => {
    const aberto = btnPrevisao.getAttribute("aria-expanded") === "true";
    btnPrevisao.setAttribute("aria-expanded", String(!aberto));
    painelPrevisao.hidden = aberto;
  });

  function modo(simulado: boolean) {
    rotulo.textContent = simulado ? "Simulação em" : "Agora em";
    ponto.classList.toggle("bg-broto", simulado);
    ponto.classList.toggle("bg-salvia", !simulado);
  }

  function preencherPrevisao(horas: Clima["forecast"]["forecastday"][number]["hour"]) {
    tabela.replaceChildren();
    const linhas = horas.length <= 10 ? horas : horas.filter((_, i) => i % 3 === 0);
    for (const h of linhas) {
      const tr = criar("tr", "border-b border-linho/10");
      const ceu = criar("td", "py-2.5 text-broto");
      ceu.append(iconeCeu(tipoCeu(h.condition.text), "h-5 w-5"));
      tr.append(
        criar("td", "py-2.5 text-broto/80", h.time.split(" ")[1] ?? h.time),
        ceu,
        criar("td", "py-2.5 text-right font-display text-base", `${Math.round(h.temp_c)}°`),
        criar("td", "w-14 py-2.5 text-right text-broto/70", `${h.chance_of_rain}%`),
      );
      tabela.append(tr);
    }
  }

  return {
    mostrarReal(clima: Clima | null, erro?: string) {
      modo(false);
      if (!clima) {
        temp.textContent = "--";
        icone.replaceChildren();
        condicao.textContent = erro ? "Clima indisponível agora" : "Lendo o céu…";
        condicao.title = erro ?? "";
        umidade.textContent = "--%";
        chuva.textContent = "--%";
        btnPrevisao.hidden = true;
        painelPrevisao.hidden = true;
        return;
      }
      const horas = clima.forecast.forecastday[0]?.hour ?? [];
      temp.textContent = String(Math.round(clima.current.temp_c));
      icone.replaceChildren(iconeCeu(tipoCeu(clima.current.condition.text), "h-12 w-12"));
      condicao.textContent = clima.current.condition.text;
      condicao.title = "";
      umidade.textContent = `${clima.current.humidity}%`;
      chuva.textContent = `${horas[0]?.chance_of_rain ?? 0}%`;
      btnPrevisao.hidden = horas.length === 0;
      painelPrevisao.hidden = btnPrevisao.getAttribute("aria-expanded") !== "true";
      preencherPrevisao(horas);
    },

    mostrarSimulado(t: number) {
      const faixa = faixaTemperatura(t);
      modo(true);
      temp.textContent = String(Math.round(t));
      icone.replaceChildren(iconeCeu(faixa.ceu, "h-12 w-12"));
      condicao.textContent = `${faixa.label}, temperatura simulada`;
      condicao.title = "";
      umidade.textContent = "—";
      chuva.textContent = "—";
      btnPrevisao.hidden = true;
      painelPrevisao.hidden = true;
    },
  };
}
