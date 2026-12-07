const btn = document.getElementById("btnConsultar");
const generoSelect = document.getElementById("generoSelect");
const estiloSelect = document.getElementById("estiloSelect");
const infoClimaTexto = document.getElementById("infoClimaTexto");

// Elementos da Simulação de Temperatura
const secaoSimulacao = document.getElementById("secaoSimulacao");
const toggleSimulacao = document.getElementById("toggleSimulacao");
const controlesSimulacao = document.getElementById("controlesSimulacao");
const statusSimulacaoBadge = document.getElementById("statusSimulacaoBadge");
const presetTempSelect = document.getElementById("presetTempSelect");
const tempSlider = document.getElementById("tempSlider");
const tempInput = document.getElementById("tempInput");
const tempSimuladaBadge = document.getElementById("tempSimuladaBadge");
const sidebarClimaLabel = document.getElementById("sidebarClimaLabel");
const sidebarStatusDot = document.getElementById("sidebarStatusDot");

let climaRealCache = null;
const PRESETS_TEMPERATURA = new Set(["5", "12", "18", "25", "32"]);

// Elementos da Toggle
const btnToggle = document.getElementById("btnToggleClima");
const containerTabela = document.getElementById("containerTabela");
const setaToggle = document.getElementById("setaToggle");

// Lógica de Abrir/Fechar Tabela
if(btnToggle && containerTabela) {
    btnToggle.addEventListener("click", () => {
        // Verifica se está aberto
        const isClosed = containerTabela.classList.contains("max-h-0");

        if (isClosed) {
            // ABRIR
            containerTabela.classList.remove("max-h-0", "opacity-0");
            containerTabela.classList.add("max-h-[400px]", "opacity-100"); // Altura máx suficiente
            setaToggle.classList.add("rotate-180"); // Gira a seta
        } else {
            // FECHAR
            containerTabela.classList.remove("max-h-[400px]", "opacity-100");
            containerTabela.classList.add("max-h-0", "opacity-0");
            setaToggle.classList.remove("rotate-180"); // Volta a seta
        }
    });
}

const parts = {
    cima:   { txt: document.getElementById("itemCima"),   img: document.getElementById("imgCima") },
    baixo:  { txt: document.getElementById("itemBaixo"),  img: document.getElementById("imgBaixo") },
    casaco: { txt: document.getElementById("itemCasaco"), img: document.getElementById("imgCasaco") }
};

const BASE_URL = "http://127.0.0.1:5000";
const TEMP_MIN = -20;
const TEMP_MAX = 50;

// Avaliação do look (👍/👎)
const secaoFeedback = document.getElementById("secaoFeedback");
const btnGostei = document.getElementById("btnGostei");
const btnNaoGostei = document.getElementById("btnNaoGostei");
const feedbackStatus = document.getElementById("feedbackStatus");
let ultimoLook = null; // { temperatura, genero, estilo, look }

function obterIconeClima(textoCondicao) {
    if (!textoCondicao) return "☁️";
    const c = textoCondicao.toLowerCase();
    if (c.includes("sol") || c.includes("limpo") || c.includes("clear")) return "☀️";
    if (c.includes("chuva") || c.includes("rain") || c.includes("drizzle")) return "🌧️";
    if (c.includes("trovoada") || c.includes("thunder")) return "⛈️";
    if (c.includes("nublado") || c.includes("cloud")) return "☁️";
    return "🌥️"; 
}

function obterInfoFaixaTemperatura(temp) {
    if (temp < 10) return { label: "Muito Frio", icone: "❄️", corTexto: "text-cyan-300" };
    if (temp < 15) return { label: "Frio", icone: "🧥", corTexto: "text-blue-300" };
    if (temp < 22) return { label: "Ameno", icone: "⛅", corTexto: "text-emerald-300" };
    if (temp < 30) return { label: "Quente", icone: "☀️", corTexto: "text-amber-300" };
    return { label: "Calor Intenso", icone: "🔥", corTexto: "text-orange-400" };
}

function renderizarSidebarClimaReal(dados) {
    if (sidebarClimaLabel) {
        sidebarClimaLabel.innerText = "Localização Atual";
        sidebarClimaLabel.className = "text-[10px] font-bold text-blue-400 tracking-[0.2em] uppercase mb-1";
    }
    if (sidebarStatusDot) {
        sidebarStatusDot.className = "w-2 h-2 rounded-full bg-green-500 animate-pulse";
    }
    if (!dados || !dados.current) {
        const condEl = document.getElementById("condicaoDestaque");
        if (condEl && condEl.innerText.includes("(Simulado)")) {
            document.getElementById("tempDestaque").innerText = "--";
            condEl.innerText = "Clima indisponível";
            const iconEl = document.getElementById("iconDestaque");
            if (iconEl) iconEl.innerText = "☁️";
            document.getElementById("detalheUmid").innerText = "--%";
            document.getElementById("detalheChuvaHero").innerText = "--%";
        }
        return;
    }

    document.getElementById("tempDestaque").innerText = Math.round(dados.current.temp_c);
    document.getElementById("condicaoDestaque").innerText = dados.current.condition.text;
    document.getElementById("detalheUmid").innerText = `${dados.current.humidity}%`;

    const iconHero = obterIconeClima(dados.current.condition.text);
    const iconEl = document.getElementById("iconDestaque");
    if (iconEl) iconEl.innerText = iconHero;

    let chuva = 0;
    if (dados.forecast && dados.forecast.forecastday[0]?.hour?.length) {
        chuva = dados.forecast.forecastday[0].hour[0].chance_of_rain;
    }
    document.getElementById("detalheChuvaHero").innerText = `${chuva}%`;
}

function renderizarSidebarSimulada(temp) {
    const faixa = obterInfoFaixaTemperatura(temp);
    if (sidebarClimaLabel) {
        sidebarClimaLabel.innerText = "Modo Simulação";
        sidebarClimaLabel.className = "text-[10px] font-bold text-amber-400 tracking-[0.2em] uppercase mb-1";
    }
    if (sidebarStatusDot) {
        sidebarStatusDot.className = "w-2 h-2 rounded-full bg-amber-400 animate-pulse";
    }
    document.getElementById("tempDestaque").innerText = Math.round(temp);
    document.getElementById("condicaoDestaque").innerText = `${faixa.label} (Simulado)`;
    const iconEl = document.getElementById("iconDestaque");
    if (iconEl) iconEl.innerText = faixa.icone;
    document.getElementById("detalheUmid").innerText = "—";
    document.getElementById("detalheChuvaHero").innerText = "—";
}

function sincronizarUISimulacao() {
    if (!toggleSimulacao || !tempSlider || !tempInput) return;

    const ativo = toggleSimulacao.checked;
    const temp = Math.max(TEMP_MIN, Math.min(TEMP_MAX, Math.round(Number(tempSlider.value) || 0)));
    tempSlider.value = temp;
    tempInput.value = temp;

    const faixa = obterInfoFaixaTemperatura(temp);
    if (tempSimuladaBadge) {
        tempSimuladaBadge.innerText = `${faixa.icone} ${faixa.label}`;
        tempSimuladaBadge.className = `text-[10px] font-bold ${faixa.corTexto}`;
    }

    if (presetTempSelect) {
        if (!ativo) {
            presetTempSelect.value = "real";
        } else if (PRESETS_TEMPERATURA.has(String(temp))) {
            presetTempSelect.value = String(temp);
        } else {
            presetTempSelect.value = "custom";
        }
    }

    if (statusSimulacaoBadge) {
        if (ativo) {
            statusSimulacaoBadge.innerText = `Simulando ${temp}°C`;
            statusSimulacaoBadge.className = "text-[10px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-400/40";
        } else {
            statusSimulacaoBadge.innerText = "Clima Real";
            statusSimulacaoBadge.className = "text-[10px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30";
        }
    }

    if (secaoSimulacao) {
        secaoSimulacao.classList.toggle("border-amber-400/40", ativo);
        secaoSimulacao.classList.toggle("border-white/10", !ativo);
    }

    if (controlesSimulacao) {
        controlesSimulacao.classList.toggle("opacity-100", ativo);
        controlesSimulacao.classList.toggle("opacity-60", !ativo);
    }

    if (ativo) {
        renderizarSidebarSimulada(temp);
    } else if (climaRealCache) {
        renderizarSidebarClimaReal(climaRealCache);
    } else {
        renderizarSidebarClimaReal(null);
    }
}

if (toggleSimulacao) {
    toggleSimulacao.addEventListener("change", () => {
        sincronizarUISimulacao();
    });
}

if (presetTempSelect) {
    presetTempSelect.addEventListener("change", () => {
        const val = presetTempSelect.value;
        if (val === "real") {
            toggleSimulacao.checked = false;
        } else {
            toggleSimulacao.checked = true;
            if (val !== "custom") {
                tempSlider.value = val;
                tempInput.value = val;
            }
        }
        sincronizarUISimulacao();
    });
}

if (tempSlider) {
    tempSlider.addEventListener("input", () => {
        toggleSimulacao.checked = true;
        tempInput.value = tempSlider.value;
        sincronizarUISimulacao();
    });
}

if (tempInput) {
    tempInput.addEventListener("input", () => {
        if (tempInput.value === "" || tempInput.value === "-") return;
        const num = Number(tempInput.value);
        if (Number.isNaN(num)) return;
        toggleSimulacao.checked = true;
        const clamped = Math.max(TEMP_MIN, Math.min(TEMP_MAX, num));
        tempSlider.value = clamped;
        sincronizarUISimulacao();
    });
    tempInput.addEventListener("blur", () => {
        sincronizarUISimulacao();
    });
}

async function carregarClima() {
    try {
        const response = await fetch(`${BASE_URL}/api/clima/`); 
        if (!response.ok) {
            const erro = await response.json().catch(() => ({}));
            console.warn("Clima real indisponível:", erro.error || response.status);
            return;
        }
        const dados = await response.json();
        climaRealCache = dados;
        
        const hoje = new Date();
        const opcoesData = { day: 'numeric', month: 'short' };
        const elData = document.getElementById("dataHoje");
        if(elData) elData.innerText = hoje.toLocaleDateString('pt-BR', opcoesData).replace('.', '');

        if (!toggleSimulacao || !toggleSimulacao.checked) {
            renderizarSidebarClimaReal(dados);
        }

  
        const tabelaEl = document.getElementById("tabelaClima");
        if(tabelaEl && dados.forecast) {
            const tabelaBody = tabelaEl.getElementsByTagName("tbody")[0];
            tabelaBody.innerHTML = "";
            const horas = dados.forecast.forecastday[0].hour;
            horas.forEach((item, index) => {
                if (horas.length <= 10 || index % 3 === 0) { // A cada 3h para ficar mais compacto
                    const row = tabelaBody.insertRow();
                    row.className = "hover:bg-white/5 transition-colors border-b border-slate-800/50";
                    
                    const hora = item.time.split(' ')[1];
                    const icon = obterIconeClima(item.condition.text);
                    
                    row.innerHTML = `
                        <td class="py-3 px-2 font-mono text-slate-400">${hora}</td>
                        <td class="py-3 px-2 text-center text-base">${icon}</td>
                        <td class="py-3 px-2 font-bold text-white text-right">${Math.round(item.temp_c)}°</td>
                        <td class="py-3 px-2 text-center text-xs text-blue-400 font-medium">${item.chance_of_rain}%</td>
                    `;
                }
            });
        }
    } catch (e) { console.warn("Clima indisponível ou servidor acordando..."); }
}

btn.addEventListener("click", async () => {
    const genero = generoSelect.value;
    const estilo = estiloSelect.value;
    const originalText = btn.innerHTML;
    

    btn.innerHTML = `
        <svg class="animate-spin -ml-1 mr-2 h-5 w-5 text-white inline" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg> Gerando...`;
    btn.disabled = true;

    try {
        const params = new URLSearchParams({
            genero,
            local: "Curitiba",
            estilo
        });
        const simulacaoAtiva = toggleSimulacao && toggleSimulacao.checked;
        if (simulacaoAtiva && tempSlider) {
            params.set("temp", String(tempSlider.value));
        }

        const resp = await fetch(`${BASE_URL}/recomendar/?${params.toString()}`);
        const data = await resp.json();
        if (!resp.ok) {
            alert(data.message || "Erro ao consultar recomendação.");
            return;
        }

        const updatePart = (partKey, textVal, imgUrl) => {
            const el = parts[partKey];
            if(!el) return;
            el.txt.style.opacity = 0;
            if(el.img) el.img.style.opacity = 0;

            setTimeout(() => {
                if (!textVal || textVal === "-" || textVal === "Peça Única" || textVal === "Nada") {
                    el.txt.innerText = (textVal === "Peça Única") ? "(Peça Única)" : "—";
                    if(el.img) el.img.src = "https://placehold.co/1x1/ffffff/ffffff"; // Imagem em branco/transparente
                } else {
                    el.txt.innerText = textVal;
                    if (imgUrl && el.img) {
                        // Verifica se a URL já é completa ou precisa concatenar
                        let src = imgUrl.startsWith('http') || imgUrl.startsWith('data') ? imgUrl : BASE_URL + imgUrl;
                        el.img.src = src;
                        el.img.onload = () => { el.img.style.opacity = 1; };
                    }
                }
                el.txt.style.opacity = 1;
            }, 200);
        };
        const cimaVal = data.cima || (data.look ? data.look.cima : "-");
        const baixoVal = data.baixo || (data.look ? data.look.baixo : "-");
        const casacoVal = data.casaco || (data.look ? data.look.casaco : "-");

        ultimoLook = {
            temperatura: data.temperatura,
            genero,
            estilo,
            look: { cima: cimaVal, baixo: baixoVal, casaco: casacoVal || "Nada" }
        };
        prepararFeedback();

        updatePart("cima", cimaVal, data.imagens?.cima);
        updatePart("baixo", baixoVal, data.imagens?.baixo);
        updatePart("casaco", casacoVal, data.imagens?.casaco);

        if(infoClimaTexto) {
            const prefixo = data.simulado ? "SIMULAÇÃO · " : "";
            infoClimaTexto.innerText = `${prefixo}Look ideal para ${data.temperatura}°C (${data.categoria_clima})`;
            infoClimaTexto.classList.toggle("text-amber-300", Boolean(data.simulado));
            infoClimaTexto.classList.toggle("text-slate-500", !data.simulado);
        }
        
        if (!simulacaoAtiva) {
            await carregarClima();
        }

    } catch (err) { 
        console.error(err);
        alert("O servidor pode estar 'dormindo'. Aguarde 30s e tente de novo!"); 
    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
});

function prepararFeedback() {
    if (!secaoFeedback) return;
    secaoFeedback.classList.remove("hidden");
    btnGostei.disabled = false;
    btnNaoGostei.disabled = false;
    feedbackStatus.innerText = "Seu voto é anônimo e ensina o modelo. Nenhum dado pessoal é salvo.";
}

async function enviarVoto(voto) {
    if (!ultimoLook) return;
    btnGostei.disabled = true;
    btnNaoGostei.disabled = true;
    try {
        const resp = await fetch(`${BASE_URL}/api/feedback/`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ ...ultimoLook, voto })
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.message || "Erro ao registrar voto.");
        feedbackStatus.innerText = `${voto > 0 ? "👍" : "👎"} Obrigado! O modelo está reaprendendo com ${data.votos.total} voto(s). Gere o look de novo para ver o efeito.`;
    } catch (err) {
        console.error(err);
        feedbackStatus.innerText = "Não foi possível registrar o voto. Tente novamente.";
        btnGostei.disabled = false;
        btnNaoGostei.disabled = false;
    }
}

if (btnGostei && btnNaoGostei) {
    btnGostei.addEventListener("click", () => enviarVoto(1));
    btnNaoGostei.addEventListener("click", () => enviarVoto(-1));
}

window.onload = () => {
    sincronizarUISimulacao();
    carregarClima();
};