import { faixaTemperatura } from "../../dominio/clima";
import { TEMP_MAX, TEMP_MIN } from "../../dominio/vestuario";
import { $, limitar } from "../dom";

export interface EstadoSimulacao {
  ativo: boolean;
  temperatura: number;
}

/** Controles de simulação: interruptor, cenários prontos (chips), slider e campo numérico (sempre sincronizados). */
export function criarSimulacao(aoMudar: (estado: EstadoSimulacao) => void) {
  const secao = $("secaoSimulacao");
  const toggle = $("toggleSimulacao", HTMLInputElement);
  const grupoPresets = $("presetTemp");
  const presets = [...grupoPresets.querySelectorAll<HTMLInputElement>('input[name="preset"]')];
  const slider = $("tempSlider", HTMLInputElement);
  const campo = $("tempCampo", HTMLInputElement);
  const badgeStatus = $("simulacaoStatus");
  const badgeFaixa = $("simulacaoFaixa");
  const controles = $("controlesSimulacao");

  let estado: EstadoSimulacao = { ativo: false, temperatura: Number(slider.value) };

  function aplicar(novo: Partial<EstadoSimulacao>) {
    estado = { ...estado, ...novo };
    estado.temperatura = limitar(Math.round(estado.temperatura), TEMP_MIN, TEMP_MAX);
    const { ativo, temperatura } = estado;

    toggle.checked = ativo;
    slider.value = String(temperatura);
    if (document.activeElement !== campo) campo.value = String(temperatura);
    // Temperatura fora dos cenários prontos: nenhum chip fica marcado.
    for (const p of presets) p.checked = ativo ? p.value === String(temperatura) : p.value === "real";

    badgeFaixa.textContent = faixaTemperatura(temperatura).label;
    badgeStatus.textContent = ativo ? `Simulando ${temperatura} °C` : "Usando o clima de agora";
    badgeStatus.classList.toggle("text-floresta", ativo);
    badgeStatus.classList.toggle("font-medium", ativo);
    badgeStatus.classList.toggle("text-grafite", !ativo);
    secao.classList.toggle("bg-linho/80", ativo);
    secao.classList.toggle("shadow-suave", ativo);
    controles.classList.toggle("opacity-60", !ativo);

    aoMudar(estado);
  }

  toggle.addEventListener("change", () => aplicar({ ativo: toggle.checked }));
  grupoPresets.addEventListener("change", (e) => {
    const alvo = e.target;
    if (!(alvo instanceof HTMLInputElement) || alvo.name !== "preset") return;
    if (alvo.value === "real") aplicar({ ativo: false });
    else aplicar({ ativo: true, temperatura: Number(alvo.value) });
  });
  slider.addEventListener("input", () => aplicar({ ativo: true, temperatura: Number(slider.value) }));
  campo.addEventListener("input", () => {
    const n = campo.valueAsNumber;
    if (!Number.isNaN(n)) aplicar({ ativo: true, temperatura: n });
  });
  campo.addEventListener("blur", () => aplicar({}));

  return {
    obter: (): EstadoSimulacao => ({ ...estado }),
    iniciar: () => aplicar({}),
  };
}
