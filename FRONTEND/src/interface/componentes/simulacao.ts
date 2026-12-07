import { faixaTemperatura } from "../../dominio/clima";
import { TEMP_MAX, TEMP_MIN } from "../../dominio/vestuario";
import { $, limitar } from "../dom";

export interface EstadoSimulacao {
  ativo: boolean;
  temperatura: number;
}

/** Controles de simulação: interruptor, cenários prontos, slider e campo numérico (sempre sincronizados). */
export function criarSimulacao(aoMudar: (estado: EstadoSimulacao) => void) {
  const secao = $("secaoSimulacao");
  const toggle = $("toggleSimulacao", HTMLInputElement);
  const preset = $("presetTemp", HTMLSelectElement);
  const slider = $("tempSlider", HTMLInputElement);
  const campo = $("tempCampo", HTMLInputElement);
  const badgeStatus = $("simulacaoStatus");
  const badgeFaixa = $("simulacaoFaixa");
  const controles = $("controlesSimulacao");

  const presets = new Set([...preset.options].map((o) => o.value).filter((v) => /^-?\d+$/.test(v)));
  let estado: EstadoSimulacao = { ativo: false, temperatura: Number(slider.value) };

  function aplicar(novo: Partial<EstadoSimulacao>) {
    estado = { ...estado, ...novo };
    estado.temperatura = limitar(Math.round(estado.temperatura), TEMP_MIN, TEMP_MAX);
    const { ativo, temperatura } = estado;

    toggle.checked = ativo;
    slider.value = String(temperatura);
    if (document.activeElement !== campo) campo.value = String(temperatura);
    preset.value = !ativo ? "real" : presets.has(String(temperatura)) ? String(temperatura) : "custom";

    badgeFaixa.textContent = faixaTemperatura(temperatura).label;
    badgeStatus.textContent = ativo ? `Simulando ${temperatura} °C` : "Usando o clima de agora";
    badgeStatus.classList.toggle("text-floresta", ativo);
    badgeStatus.classList.toggle("font-medium", ativo);
    badgeStatus.classList.toggle("text-grafite", !ativo);
    secao.classList.toggle("bg-broto/60", ativo);
    secao.classList.toggle("px-4", ativo);
    controles.classList.toggle("opacity-60", !ativo);

    aoMudar(estado);
  }

  toggle.addEventListener("change", () => aplicar({ ativo: toggle.checked }));
  preset.addEventListener("change", () => {
    const v = preset.value;
    if (v === "real") aplicar({ ativo: false });
    else if (v === "custom") aplicar({ ativo: true });
    else aplicar({ ativo: true, temperatura: Number(v) });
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
