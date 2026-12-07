import type { Voto } from "../../dominio/vestuario";
import { enviarVoto, ErroApi } from "../../infraestrutura/api/cliente";
import type { CenarioVoto } from "../../infraestrutura/api/contratos";
import { $ } from "../dom";

const TEXTO_PADRAO = "Seu voto é anônimo e ajusta as próximas sugestões. Nenhum dado pessoal é salvo.";

/** Botões Vestiria / Não vestiria: o voto vira dado de treino e o backend retreina as árvores em segundo plano. */
export function criarVotacao() {
  const secao = $("secaoVotacao");
  const gostei = $("btnGostei", HTMLButtonElement);
  const naoGostei = $("btnNaoGostei", HTMLButtonElement);
  const status = $("votacaoStatus");
  let cenario: CenarioVoto | null = null;

  function habilitar(sim: boolean) {
    gostei.disabled = !sim;
    naoGostei.disabled = !sim;
  }

  async function votar(voto: Voto) {
    if (!cenario) return;
    habilitar(false);
    try {
      const { votos } = await enviarVoto(cenario, voto);
      status.textContent = `Voto registrado. O modelo está reaprendendo com ${votos.total} ${votos.total === 1 ? "voto" : "votos"}; monte o look de novo para ver o efeito.`;
      cenario = null;
    } catch (e) {
      status.textContent = e instanceof ErroApi ? e.message : "O voto não foi registrado: o servidor não respondeu. Tente de novo.";
      habilitar(true);
    }
  }

  gostei.addEventListener("click", () => void votar(1));
  naoGostei.addEventListener("click", () => void votar(-1));

  return {
    preparar(novo: CenarioVoto) {
      cenario = novo;
      secao.hidden = false;
      status.textContent = TEXTO_PADRAO;
      habilitar(true);
    },
  };
}
