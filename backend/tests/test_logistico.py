import pytest

from app.models import NivelAlerta, Prioridade
from app.services.logistico_ml import classificar_alerta

VERDE, AMARELO, VERMELHO = NivelAlerta.verde, NivelAlerta.amarelo, NivelAlerta.vermelho
BAIXA, MEDIA, ALTA = Prioridade.baixa, Prioridade.media, Prioridade.alta


def test_alerta_vermelho_por_probabilidade_alta():
    assert classificar_alerta(0.86, Prioridade.baixa) == NivelAlerta.vermelho


def test_alerta_vermelho_por_prioridade_alta():
    assert classificar_alerta(0.65, Prioridade.alta) == NivelAlerta.vermelho


def test_alerta_amarelo_para_prioridade_media():
    assert classificar_alerta(0.50, Prioridade.media) == NivelAlerta.amarelo


def test_alerta_verde_para_baixa_probabilidade():
    assert classificar_alerta(0.30, Prioridade.alta) == NivelAlerta.verde


# Bordas de todas as faixas (achado A-03): nenhuma probabilidade fica sem nível
# e prioridade média entre 65% e 84% é amarela, não verde.
@pytest.mark.parametrize(
    ("probabilidade", "prioridade", "esperado"),
    [
        (0.0,    MEDIA, VERDE),
        (0.3999, MEDIA, VERDE),
        (0.40,   MEDIA, AMARELO),
        (0.40,   ALTA,  AMARELO),
        (0.40,   BAIXA, VERDE),
        (0.64,   MEDIA, AMARELO),
        (0.645,  MEDIA, AMARELO),
        (0.645,  ALTA,  AMARELO),
        (0.65,   MEDIA, AMARELO),
        (0.70,   MEDIA, AMARELO),
        (0.84,   MEDIA, AMARELO),
        (0.849,  MEDIA, AMARELO),
        (0.70,   BAIXA, VERDE),
        (0.6499, ALTA,  AMARELO),
        (0.65,   ALTA,  VERMELHO),
        (0.84,   ALTA,  VERMELHO),
        (0.85,   BAIXA, VERMELHO),
        (0.85,   MEDIA, VERMELHO),
        (0.99,   ALTA,  VERMELHO),
    ],
)
def test_faixas_de_alerta_sem_lacunas(probabilidade, prioridade, esperado):
    assert classificar_alerta(probabilidade, prioridade) == esperado


@pytest.mark.parametrize("prioridade", [BAIXA, MEDIA, ALTA])
def test_nivel_nunca_diminui_com_probabilidade_maior(prioridade):
    ordem = {VERDE: 0, AMARELO: 1, VERMELHO: 2}
    niveis = [ordem[classificar_alerta(p / 1000, prioridade)] for p in range(0, 1000)]
    assert niveis == sorted(niveis)
