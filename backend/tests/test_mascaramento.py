"""
test_mascaramento.py — Mascaramento de dados pessoais e sensíveis no currículo
(achado A-15, risco R-03).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.models import Candidato
from app.services.rh_nlp import MARCA_REMOVIDO, mascarar_dados_pessoais, processar_curriculo

# Cada caso: (texto, trecho que NÃO pode sobrar).
CASOS_MASCARADOS = [
    ("CPF: 123.456.789-09", "123.456.789-09"),
    ("Meu CPF é 12345678909.", "12345678909"),
    ("RG: 12.345.678-9", "12.345.678-9"),
    ("CNPJ do MEI 12.345.678/0001-95", "12.345.678/0001-95"),
    ("Telefone (31) 99876-5432", "99876-5432"),
    ("Fixo (31) 3333-4444", "3333-4444"),
    ("Celular 31 98765-4321", "98765-4321"),
    ("contato: joao.silva@example.com", "joao.silva@example.com"),
    ("CEP 30140-071", "30140-071"),
    ("Nascido em 12/03/1990 em BH", "12/03/1990"),
    ("Data de nascimento: 12 de março de 1990", "março de 1990"),
    ("Tenho 34 anos de idade", "34 anos de idade"),
    ("Estado civil: casado | Idade: 34", "casado"),
    ("Sou casada e tenho dois filhos", "casada"),
    ("Endereço: Rua das Acácias, 120 - Centro", "Acácias"),
    ("Moro na Rua das Flores, 45, Bairro Sol", "Flores"),
    ("Religião: católica", "católica"),
    ("Sou evangélico e participo da Igreja Batista Central", "Batista"),
    ("Raça/cor: parda", "parda"),
    ("Cor: preta", "preta"),
    ("Possuo laudo CID F32.1", "F32.1"),
    ("Sou PcD (deficiência auditiva)", "PcD"),
    ("Sou portador de diabetes tipo 2", "diabetes"),
    ("Filiado ao Sindicato dos Pedreiros de BH", "Pedreiros de BH"),
    ("Membro do Partido Exemplo Nacional", "Exemplo Nacional"),
    ("Sexo: feminino", "feminino"),
    # Revisão do priv-3: formatos que escapavam.
    ("Meu RG 12.345.678-9", "12.345.678-9"),
    ("RG nº 12.345.678-9", "12.345.678"),
    ("Nascido em 12 de março de 1990", "1990"),
    ("Data de nascimento 12 de março de 1990", "1990"),
    ("Tel: 11 3333-4444", "3333-4444"),
    ("Tel 3333-4444", "3333-4444"),
    ("Celular (11) 9 9876-5432", "9876-5432"),
    ("CPF 123 456 789 09", "456 789"),
    ("Brasileiro, 34 anos", "34 anos"),
    ("R. das Flores, 123", "Flores"),
    ("Av Paulista 1000", "Paulista"),
    ("Sou negro", "negro"),
    ("Tenho HIV", "HIV"),
    ("Possuo deficiência física", "deficiência física"),
    ("Filiado ao PT", "PT"),
    ("Sou heterossexual", "heterossexual"),
    ("Endereço: Rua X, 10 - Pedreiro", "Rua X"),
    # 2º ciclo da revisão.
    ("Estado civil - casado", "casado"),
    ("Idade: 34 anos", "34"),
]


@pytest.mark.parametrize(("texto", "proibido"), CASOS_MASCARADOS)
def test_dado_pessoal_ou_sensivel_e_mascarado(texto: str, proibido: str):
    resultado = mascarar_dados_pessoais(texto)
    assert proibido not in resultado
    assert MARCA_REMOVIDO in resultado


# Trechos que a triagem usa e que precisam sobreviver.
CASOS_PRESERVADOS = [
    "Pedreiro com 6 anos de experiência em alvenaria",
    "10 anos de experiência em elétrica predial",
    "experiência de 12 anos na área de acabamento",
    "Atuo há 8 anos como mestre de obras",
    "Trabalhei de 2015 a 2020 na Construtora X",
    "Período: 03/2018 a 11/2022",
    "Curso NR-35 trabalho em altura (40 horas)",
    "Segurança do trabalho e leitura de projetos",
    "Pintura, gesso e acabamento fino",
    # Revisão do priv-3: experiência de obra que não pode ser apagada.
    "Trabalhei na duplicação da Rodovia dos Bandeirantes por 3 anos atuando",
    "Pavimentação da Estrada Velha com 4 anos de experiência em concreto",
    "Portador de certificado NR-35 trabalho em altura",
    "Portador de CNH categoria D",
    "CNH: categoria D, operador de máquinas",
    "Reforma da Igreja Matriz de São José",
    "Definição do partido arquitetônico",
    "Pontifícia Universidade Católica de Minas Gerais",
    "Curso NR-18 pelo Sindicato da Construção Civil, 40 horas, concreto armado",
    "Entulho e material separado por tipo",
    "Filiado ao CREA-MG",
    "Servente, 2 anos de experiência em apoio de obra",
    "Encarregado, 12 anos na área de estruturas",
    "Reforma na Rua Principal do condomínio",
    # 2º ciclo da revisão.
    "Obra na Rua Principal por 3 anos de experiência",
    "Reforma da Praça da Sé com 2 anos de experiência",
    "Rua das Flores - Centro. Pedreiro com 8 anos de experiência",
    "Segurança e Saúde - NR-18 pelo SENAI, 40 horas",
    "Pintura cor-de-rosa e acabamento fino",
    "Obra 100 200 300 40 m2",
    "Filiado ao IBAPE",
]


@pytest.mark.parametrize("texto", CASOS_PRESERVADOS)
def test_informacao_profissional_e_preservada(texto: str):
    assert mascarar_dados_pessoais(texto) == texto


def test_extracao_continua_igual_depois_do_mascaramento():
    texto = (
        "Eletricista com 7 anos de experiência em instalações elétricas e quadros de distribuição.\n"
        "CPF: 123.456.789-09 | Estado civil: solteiro | Telefone (31) 99876-5432\n"
        "Endereço: Rua das Palmeiras, 300\n"
        "Habilidades: elétrica, leitura de projetos, NR-10."
    )
    bruto = processar_curriculo("Ana", texto)
    mascarado = processar_curriculo("Ana", mascarar_dados_pessoais(texto))

    assert mascarado.cargo == bruto.cargo
    assert mascarado.experiencia_anos == bruto.experiencia_anos == 7.0
    assert mascarado.habilidades == bruto.habilidades


@pytest.mark.parametrize(
    ("texto", "experiencia"),
    [
        ("Nome: João. Idade: 34. Pedreiro com 10 anos de experiência em alvenaria e concreto.", 10.0),
        ("Estado civil: casado, pedreiro com 10 anos de experiência em alvenaria", 10.0),
        ("Endereço: Rua X, 10 - Pedreiro com 8 anos de experiência em acabamento", 8.0),
        ("Religião: católica; Mestre de obras com 9 anos de experiência em gestão de equipe", 9.0),
        # 2º ciclo: rótulo sem pontuação depois do valor (comum em PDF).
        ("Idade: 34 Pedreiro com 10 anos de experiência em alvenaria", 10.0),
        ("Cor: parda Pedreiro com 8 anos de experiência", 8.0),
        ("Obra na Rua Principal por 3 anos de experiência", 3.0),
    ],
)
def test_curriculo_em_uma_linha_mantem_a_experiencia(texto: str, experiencia: float):
    # Revisão do priv-3: o valor do rótulo não pode engolir o resto da linha.
    mascarado = mascarar_dados_pessoais(texto)
    assert processar_curriculo("X", mascarado).experiencia_anos == experiencia
    assert processar_curriculo("X", mascarado).habilidades == processar_curriculo("X", texto).habilidades


@pytest.mark.parametrize(
    "texto",
    [
        "a" * 200_000,                                      # e-mail: sequência longa sem @
        ("b." * 100_000),                                   # e-mail: pontos sem @
        "Rua " + "x" * 200_000,                             # endereço sem número
        "Endereço: " + "y" * 200_000,                       # rótulo com valor enorme
        "1" * 200_000,                                      # dígitos (CPF, telefone, datas)
    ],
    ids=["letras", "pontos", "rua", "rotulo", "digitos"],
)
def test_mascaramento_tem_custo_linear(texto: str):
    import time

    inicio = time.perf_counter()
    mascarar_dados_pessoais(texto)
    assert time.perf_counter() - inicio < 1.0


def test_curriculo_realista_grande_e_rapido():
    import time

    bloco = (
        "Pedreiro com 6 anos de experiência em alvenaria. CPF: 123.456.789-09. "
        "Telefone (31) 99876-5432. Rua das Flores, 45. Reforma da Igreja Matriz.\n"
    )
    from app.schemas.rh import TAMANHO_MAX_CURRICULO_TEXTO

    # Tamanho máximo que chega ao mascaramento (JSON e PDF têm o mesmo limite).
    texto = (bloco * (TAMANHO_MAX_CURRICULO_TEXTO // len(bloco) + 1))[:TAMANHO_MAX_CURRICULO_TEXTO]
    inicio = time.perf_counter()
    resultado = mascarar_dados_pessoais(texto)
    assert time.perf_counter() - inicio < 1.0
    assert "123.456.789-09" not in resultado


def test_textos_do_seed_nao_mudam():
    # Garante que o ranking do seed (e dos testes de integração) continua igual.
    textos = [
        "Pedreiro com 6 anos de experiência em alvenaria, concreto, acabamento e leitura de projetos.",
        "Mestre de obras com 9 anos de experiência em gestão de equipe, segurança do trabalho e leitura de projetos.",
        "Servente com 2 anos de experiência em apoio de obra, pintura e acabamento.",
    ]
    assert [mascarar_dados_pessoais(t) for t in textos] == textos


def test_texto_vazio():
    assert mascarar_dados_pessoais("") == ""


# =============================================================================
# Integração: o banco só recebe o texto mascarado
# =============================================================================

CURRICULO_COM_DADOS = (
    "Pedreiro com 5 anos de experiência em alvenaria.\n"
    "CPF: 987.654.321-00\n"
    "Religião: espírita\n"
    "Nascido em 01/02/1985"
)


def _texto_no_banco(candidato_id: int) -> str:
    db = SessionLocal()
    try:
        return db.get(Candidato, candidato_id).curriculo_texto
    finally:
        db.close()


def test_cadastro_json_guarda_so_o_texto_mascarado(client: TestClient, headers):
    r = client.post(
        "/rh/candidatos",
        json={"nome": "Rui Máscara", "email": "rui.mascara@example.com", "curriculo_texto": CURRICULO_COM_DADOS},
        headers=headers,
    )
    assert r.status_code == 201, r.text
    salvo = _texto_no_banco(r.json()["id"])

    for proibido in ("987.654.321-00", "espírita", "01/02/1985"):
        assert proibido not in salvo
    assert "Pedreiro com 5 anos de experiência" in salvo
    assert r.json()["experiencia_anos"] == 5.0


def test_upload_guarda_so_o_texto_mascarado(client: TestClient, headers):
    import fitz

    doc = fitz.open()
    pagina = doc.new_page()
    y = 72
    for linha in CURRICULO_COM_DADOS.splitlines():
        pagina.insert_text((72, y), linha)
        y += 16
    pdf = doc.tobytes()
    doc.close()

    r = client.post(
        "/rh/candidatos/upload",
        data={"nome": "Lia Máscara", "email": "lia.mascara@example.com"},
        files={"arquivo": ("cv.pdf", pdf, "application/pdf")},
        headers=headers,
    )
    assert r.status_code == 201, r.text
    salvo = _texto_no_banco(r.json()["id"])

    for proibido in ("987.654.321-00", "01/02/1985"):
        assert proibido not in salvo
    assert "Pedreiro" in salvo
    assert r.json()["experiencia_anos"] == 5.0


# =============================================================================
# Limites de tamanho do texto (2º ciclo: o regex segura o GIL mesmo em to_thread)
# =============================================================================

def test_cadastro_json_recusa_texto_acima_do_limite(client: TestClient, headers):
    from app.schemas.rh import TAMANHO_MAX_CURRICULO_TEXTO

    r = client.post(
        "/rh/candidatos",
        json={"nome": "Texto Grande", "email": "texto.grande@example.com",
              "curriculo_texto": "a" * (TAMANHO_MAX_CURRICULO_TEXTO + 1)},
        headers=headers,
    )
    assert r.status_code == 422


def test_cadastro_json_aceita_texto_no_limite(client: TestClient, headers):
    from app.schemas.rh import TAMANHO_MAX_CURRICULO_TEXTO

    r = client.post(
        "/rh/candidatos",
        json={"nome": "Texto No Limite", "email": "texto.limite@example.com",
              "curriculo_texto": "a" * TAMANHO_MAX_CURRICULO_TEXTO},
        headers=headers,
    )
    assert r.status_code == 201, r.text


def test_upload_recusa_pdf_com_texto_acima_do_limite(client: TestClient, headers, monkeypatch):
    import fitz

    from app.routers import rh as rotas_rh
    from app.schemas.rh import TAMANHO_MAX_CURRICULO_TEXTO

    monkeypatch.setattr(rotas_rh, "extrair_texto_pdf", lambda _: "a" * (TAMANHO_MAX_CURRICULO_TEXTO + 1))
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "x")
    pdf = doc.tobytes()
    doc.close()

    r = client.post(
        "/rh/candidatos/upload",
        data={"nome": "PDF Grande", "email": "pdf.grande@example.com"},
        files={"arquivo": ("cv.pdf", pdf, "application/pdf")},
        headers=headers,
    )
    assert r.status_code == 400
    assert "texto demais" in r.json()["detail"]
