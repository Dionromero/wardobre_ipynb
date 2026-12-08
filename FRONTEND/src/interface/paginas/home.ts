import "../styles.css";
import { ErroApi, obterClima, recomendar } from "../../infraestrutura/api/cliente";
import type { Clima } from "../../infraestrutura/api/contratos";
import { avisar } from "../componentes/aviso";
import { criarCartoesLook } from "../componentes/cartoesLook";
import { criarEscolhaLook } from "../componentes/escolhaLook";
import { criarSidebarClima } from "../componentes/sidebarClima";
import { criarSimulacao } from "../componentes/simulacao";
import { criarVotacao } from "../componentes/votacao";
import { $ } from "../dom";

const form = $("formLook", HTMLFormElement);
const escolha = criarEscolhaLook(form);
const btnGerar = $("btnGerar", HTMLButtonElement);
const rotuloGerar = $("btnGerarRotulo");
const resumo = $("resumoLook");

const sidebar = criarSidebarClima();
const cartoes = criarCartoesLook();
const votacao = criarVotacao();

let climaReal: Clima | null = null;
let erroClima: string | undefined;

const simulacao = criarSimulacao(({ ativo, temperatura }) => {
  if (ativo) sidebar.mostrarSimulado(temperatura);
  else sidebar.mostrarReal(climaReal, erroClima);
});

async function carregarClima() {
  try {
    climaReal = await obterClima();
    erroClima = undefined;
  } catch (e) {
    climaReal = null;
    erroClima = e instanceof Error ? e.message : String(e);
    console.warn("Clima real indisponível:", erroClima);
  }
  if (!simulacao.obter().ativo) sidebar.mostrarReal(climaReal, erroClima);
}

async function gerarLook(evento: SubmitEvent) {
  evento.preventDefault();
  const escolhido = escolha.obter();
  if (!escolhido) {
    avisar("Escolha para quem é o look e um estilo.", "erro");
    return;
  }
  const { genero, estilo } = escolhido;

  const { ativo, temperatura } = simulacao.obter();
  btnGerar.disabled = true;
  rotuloGerar.textContent = "Montando…";
  cartoes.carregando(true);
  try {
    const rec = await recomendar({ genero, estilo, temp: ativo ? temperatura : undefined });
    cartoes.mostrar(rec);
    const clima = rec.categoria_clima.replace(/\s*\(.*\)\s*/, "").toLowerCase();
    const graus = Math.round(rec.temperatura);
    resumo.textContent = rec.simulado
      ? `Montado para ${graus} °C simulados, clima ${clima}.`
      : `Montado para os ${graus} °C de agora, clima ${clima}.`;
    votacao.preparar({
      temperatura: rec.temperatura,
      genero,
      estilo,
      look: { cima: rec.look.cima, baixo: rec.look.baixo, casaco: rec.look.casaco ?? "Nada" },
    });
    if (!ativo) void carregarClima();
  } catch (e) {
    avisar(e instanceof ErroApi ? e.message : "O look não foi montado: o servidor não respondeu. Confira se o backend está rodando.", "erro");
    console.error(e);
  } finally {
    cartoes.carregando(false);
    btnGerar.disabled = false;
    rotuloGerar.textContent = "Montar look";
  }
}

form.addEventListener("submit", (e) => void gerarLook(e));
simulacao.iniciar();
void carregarClima();
