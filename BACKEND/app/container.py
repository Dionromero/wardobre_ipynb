"""Raiz de composição: o ÚNICO lugar que liga cada porta à sua implementação concreta.

Domínio e aplicação só conhecem as portas; aqui decidimos que o estilista é o das
árvores do scikit-learn, que os votos vão para um CSV, etc. Para testar ou rodar
scripts sem rede, passe substitutos: montar_container(clima=ClimaFalso()).
"""
from dataclasses import dataclass
from pathlib import Path

from app import config
from app.aplicacao.clima import ConsultarClima
from app.aplicacao.guarda_roupa import CadastrarRoupa, ListarRoupas
from app.aplicacao.recomendar_look import RecomendarLook
from app.aplicacao.treinar_estilista import RelatorioTreino, TreinarEstilista
from app.aplicacao.votos import RegistrarVoto, ResumirVotos
from app.dominio.feedback import RepositorioVotos
from app.dominio.recomendacao.portas import ProvedorClima, ProvedorImagens
from app.infraestrutura.clima.openweather import ClimaOpenWeather
from app.infraestrutura.clima.weatherapi import ClimaWeatherApi
from app.infraestrutura.imagens.cache_local import ImagensCacheLocal
from app.infraestrutura.imagens.huggingface import ImagensHuggingFace
from app.infraestrutura.ml.estilista_sklearn import AgendadorRetreinoEmThread, EstilistaSklearn, SemRetreino
from app.infraestrutura.ml.repositorio_modelo import RepositorioModeloJoblib
from app.infraestrutura.ml.treino import TreinadorArvores
from app.infraestrutura.persistencia.roupas_memoria import RepositorioRoupasMemoria
from app.infraestrutura.persistencia.votos_csv import RepositorioVotosCsv


@dataclass
class Container:
    estilista: EstilistaSklearn
    treinar_estilista: TreinarEstilista
    recomendar_look: RecomendarLook
    registrar_voto: RegistrarVoto
    resumir_votos: ResumirVotos
    consultar_clima: ConsultarClima
    cadastrar_roupa: CadastrarRoupa
    listar_roupas: ListarRoupas


def _treinar_e_relatar(caso_de_uso: TreinarEstilista):
    def treinar():
        relatorio: RelatorioTreino = caso_de_uso.executar()
        print(f" 🌳 Árvores treinadas ({relatorio.votos_usados} votos, "
              f"{relatorio.taxa_looks_validos * 100:.1f}% dos looks válidos).")
        return relatorio.modelo
    return treinar


def _clima_configurado() -> ProvedorClima:
    """WeatherAPI se houver WEATHERAPI_KEY; senão OpenWeatherMap (API_KEY)."""
    if config.WEATHERAPI_KEY:
        return ClimaWeatherApi(config.WEATHERAPI_KEY, config.CIDADE_PADRAO)
    return ClimaOpenWeather(config.API_KEY, config.CIDADE_PADRAO)


def montar_container(
    *,
    clima: ProvedorClima | None = None,
    imagens: ProvedorImagens | None = None,
    votos: RepositorioVotos | None = None,
    caminho_modelo: Path | None = None,
    retreino_automatico: bool | None = None,
) -> Container:
    clima = clima or _clima_configurado()
    imagens = imagens or ImagensCacheLocal(config.FOTOS_DIR, reserva=ImagensHuggingFace(config.USAR_DATASET_IMAGENS))
    votos = votos or RepositorioVotosCsv(config.FEEDBACK_PATH)
    repositorio_modelo = RepositorioModeloJoblib(caminho_modelo or config.MODEL_PATH)

    treinar_estilista = TreinarEstilista(votos, TreinadorArvores(), repositorio_modelo)
    treinar = _treinar_e_relatar(treinar_estilista)
    estilista = EstilistaSklearn(repositorio_modelo, treinar)

    automatico = config.RETREINO_AUTOMATICO if retreino_automatico is None else retreino_automatico
    retreino = AgendadorRetreinoEmThread(treinar, estilista.substituir) if automatico else SemRetreino()

    roupas = RepositorioRoupasMemoria()
    return Container(
        estilista=estilista,
        treinar_estilista=treinar_estilista,
        recomendar_look=RecomendarLook(estilista, clima, imagens, config.CIDADE_PADRAO, config.TEMP_PADRAO),
        registrar_voto=RegistrarVoto(votos, retreino),
        resumir_votos=ResumirVotos(votos),
        consultar_clima=ConsultarClima(clima),
        cadastrar_roupa=CadastrarRoupa(roupas),
        listar_roupas=ListarRoupas(roupas),
    )
