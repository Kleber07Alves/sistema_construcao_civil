# backend/app/services/rh_nlp.py
"""
Serviço de NLP para processamento de currículos.

Pipeline por candidato:
  1. extrair_texto_pdf()  — PyMuPDF → texto bruto (chamado no router)
  2. processar_curriculo()— extração de cargo, experiência, habilidades + resumo
  3. calcular_score()     — compatibilidade candidato × vaga (para ranking)

Estratégia de NLP:
  • spaCy pt_core_news_sm carregado como singleton na primeira chamada
  • Extração usa keyword matching com stem de 6 chars para capturar variações
    morfológicas do PT: "equipes"→"equip"→match "gestão de equipe"
  • Fallback transparente para spacy.blank ou puro regex se o modelo não estiver
    instalado — a aplicação nunca quebra por causa do NLP
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

import fitz

from ..observabilidade import descrever_erro

logger = logging.getLogger(__name__)

# =============================================================================
# Vocabulários do domínio
# =============================================================================

HABILIDADES_BASE: list[str] = [
    "alvenaria",
    "concreto",
    "elétrica",
    "eletrica",
    "hidráulica",
    "hidraulica",
    "pintura",
    "acabamento",
    "revestimento",
    "drywall",
    "segurança do trabalho",
    "seguranca do trabalho",
    "leitura de projetos",
    "mestre de obras",
    "pedreiro",
    "servente",
    "encanador",
    "eletricista",
    "carpinteiro",
    "operador de máquinas",
    "operador de maquinas",
    "gestão de equipe",
    "gestao de equipe",
    "topografia",
    "impermeabilização",
    "impermeabilizacao",
    "soldagem",
    "concreto armado",
    "NR-35",
    "nr-35",
    "trabalho em altura",
    "argamassa",
    "cerâmica",
    "ceramica",
]

CARGOS_BASE: list[str] = [
    "mestre de obras",
    "pedreiro",
    "servente",
    "encanador",
    "eletricista",
    "carpinteiro",
    "pintor",
    "engenheiro civil",
    "técnico em edificações",
    "tecnico em edificacoes",
    "operador de máquinas",
    "operador de maquinas",
    "arquiteto",
    "topógrafo",
    "topografo",
    "soldador",
    "armador",
    "gesseiro",
]

_NORMALIZACOES: dict[str, str] = {
    "eletrica":                "elétrica",
    "hidraulica":              "hidráulica",
    "seguranca do trabalho":   "segurança do trabalho",
    "gestao de equipe":        "gestão de equipe",
    "operador de maquinas":    "operador de máquinas",
    "tecnico em edificacoes":  "técnico em edificações",
    "topografo":               "topógrafo",
    "impermeabilizacao":       "impermeabilização",
    "ceramica":                "cerâmica",
    "nr-35":                   "NR-35",
}


def _normalizar(texto: str) -> str:
    return _NORMALIZACOES.get(texto.lower(), texto.lower())


# =============================================================================
# Singleton do modelo spaCy
# =============================================================================

_NLP: Any = None          # instância carregada uma única vez
_NLP_INICIALIZADO = False  # flag para não tentar recarregar após falha


def _get_nlp() -> Any:
    """
    Retorna o modelo spaCy, carregando-o na primeira chamada (lazy singleton).

    Tentativas (em ordem):
      1. pt_core_news_sm — lemmatização e NER completos
      2. spacy.blank("pt") + sentencizer — tokenização e sentenças, sem lemas
      3. None              — sem spaCy; extração por regex puro

    O singleton evita recarregar o modelo a cada chamada (crítico no seed,
    onde processar_curriculo é chamado 3× em sequência).
    """
    global _NLP, _NLP_INICIALIZADO
    if _NLP_INICIALIZADO:
        return _NLP

    _NLP_INICIALIZADO = True
    try:
        import spacy
        try:
            _NLP = spacy.load("pt_core_news_sm")
            logger.info("NLP: pt_core_news_sm carregado.")
        except Exception as exc:
            # OSError (modelo ausente) ou modelo incompatível com a versão do spaCy.
            # blank("pt") só tokeniza: sem o sentencizer, doc.sents lança ValueError e o
            # cadastro de candidato quebrava com 500 (achado A-21).
            logger.warning("NLP: pt_core_news_sm indisponível (%s) — usando blank('pt') com sentencizer.",
                           descrever_erro(exc))
            try:
                _NLP = spacy.blank("pt")
                _NLP.add_pipe("sentencizer")
            except Exception as exc_blank:
                _NLP = None
                logger.warning("NLP: blank('pt') indisponível (%s) — extração apenas por regex.",
                               descrever_erro(exc_blank))
    except ImportError:
        _NLP = None
        logger.warning("NLP: spaCy não instalado — extração apenas por regex.")

    return _NLP


# =============================================================================
# Dataclass de resultado
# =============================================================================

@dataclass
class DadosCurriculo:
    texto:            str
    cargo:            str | None
    experiencia_anos: float
    habilidades:      list[str] = field(default_factory=list)
    resumo:           str = ""


# =============================================================================
# Extração de texto do PDF
# =============================================================================

def extrair_texto_pdf(conteudo: bytes) -> str:
    """Extrai texto selecionável de um PDF em memória via PyMuPDF."""
    try:
        with fitz.open(stream=conteudo, filetype="pdf") as doc:
            paginas = [pagina.get_text() for pagina in doc]
        return "\n".join(paginas).strip()
    except Exception as exc:
        logger.error("Erro ao extrair texto do PDF: %s", descrever_erro(exc))   # sem a mensagem: vem do arquivo enviado (A-25)
        return ""


# =============================================================================
# Extração de cargo
# =============================================================================

def _extrair_cargo_spacy(doc: Any, texto: str) -> str | None:
    """
    Prioriza as 3 primeiras sentenças (cabeçalho do CV) para encontrar o cargo.
    Usa entidades MISC como segundo recurso.
    """
    # a) Foco no cabeçalho: primeiras 3 sentenças (ou 3 primeiras linhas, se o
    #    pipeline não segmenta sentenças)
    header = ""
    if doc.has_annotation("SENT_START"):
        for i, sent in enumerate(doc.sents):
            if i >= 3:
                break
            header += sent.text.lower() + " "
    else:
        header = " ".join(texto.lower().splitlines()[:3])

    for cargo in CARGOS_BASE:
        if cargo.lower() in header:
            return _normalizar(cargo)

    # b) Entidades MISC/PER do NER
    for ent in doc.ents:
        if ent.label_ in ("MISC", "PER"):
            for cargo in CARGOS_BASE:
                if cargo.lower() in ent.text.lower():
                    return _normalizar(cargo)

    return None


def _extrair_cargo_regex(texto: str) -> str | None:
    """Fallback por keyword e padrão 'Cargo: ...'."""
    texto_min = texto.lower()
    for cargo in CARGOS_BASE:
        if cargo.lower() in texto_min:
            return _normalizar(cargo)

    m = re.search(
        r"(?:cargo|função|funcao|vaga|objetivo)\s*[:\-]\s*([A-Za-zÀ-ÿ\s]{3,80})",
        texto,
        re.IGNORECASE,
    )
    if m:
        return m.group(1).strip().split("\n")[0].strip()
    return None


# =============================================================================
# Extração de experiência
# =============================================================================

def extrair_experiencia(texto: str) -> float:
    texto_min = texto.lower().replace(",", ".")
    padroes = [
        r"(\d+(?:\.\d+)?)\s*anos?\s+de\s+experi[êe]ncia",
        r"experi[êe]ncia\s+de\s+(\d+(?:\.\d+)?)\s*anos?",
        r"(\d+(?:\.\d+)?)\s*anos?\s+na\s+[áa]rea",
        r"(\d+(?:\.\d+)?)\s*anos?\s+atuando",
        r"atuo\s+h[áa]\s+(\d+(?:\.\d+)?)\s*anos?",
    ]
    valores: list[float] = []
    for padrao in padroes:
        for match in re.findall(padrao, texto_min):
            try:
                valores.append(float(match))
            except ValueError:
                continue
    return max(valores) if valores else 0.0


# =============================================================================
# Extração de habilidades
# =============================================================================

def _extrair_habilidades_spacy(doc: Any, texto: str) -> list[str]:
    """
    Combina keyword matching direto com stem matching via tokens spaCy.

    Stem matching (token.lemma_[:6]) captura variações morfológicas:
      "equipes" → lemma "equipe" → stem "equip" → match "gestão de equipe"
      "máquinas" → lemma "máquina" → stem "maquin" → match "operador de máquinas"
    """
    encontradas: set[str] = set()
    texto_lower = texto.lower()

    # Método A: keyword direto
    for h in HABILIDADES_BASE:
        if h.lower() in texto_lower:
            encontradas.add(_normalizar(h))

    # Método B: stem dos tokens spaCy
    stems: set[str] = set()
    for token in doc:
        if (
            token.pos_ in ("NOUN", "PROPN", "ADJ", "VERB")
            and not token.is_stop
            and len(token.text) >= 4
        ):
            lemma = (token.lemma_ or token.text).lower()
            stems.add(lemma[:6])

    for h in HABILIDADES_BASE:
        termos_chave = [w.lower() for w in h.split() if len(w) >= 4]
        if not termos_chave:
            continue
        if all(any(s.startswith(t[:5]) for s in stems) for t in termos_chave):
            normalizada = _normalizar(h)
            if normalizada not in encontradas:
                encontradas.add(normalizada)

    return sorted(encontradas)


def _extrair_habilidades_regex(texto: str) -> list[str]:
    """Fallback por keyword puro, sem spaCy."""
    texto_lower = texto.lower()
    encontradas: set[str] = set()
    for h in HABILIDADES_BASE:
        if h.lower() in texto_lower:
            encontradas.add(_normalizar(h))
    return sorted(encontradas)


# =============================================================================
# Resumo local (sem LLM)
# =============================================================================

def gerar_resumo_local(
    nome: str,
    cargo: str | None,
    experiencia: float,
    habilidades: list[str],
) -> str:
    cargo_txt = cargo or "cargo não identificado"
    hab_txt = (
        ", ".join(habilidades[:6])
        if habilidades
        else "habilidades não identificadas automaticamente"
    )
    exp_txt = f"{experiencia:.1f} ano(s)" if experiencia >= 1 else "experiência inicial"
    return (
        f"{nome} possui perfil relacionado a {cargo_txt}, com {exp_txt} de experiência. "
        f"Habilidades identificadas: {hab_txt}."
    )


# =============================================================================
# Mascaramento de dados pessoais e sensíveis (achado A-15, LGPD arts. 6º III e 11)
# =============================================================================
#
# O currículo é mascarado ANTES da extração e só a versão mascarada é guardada.
# Cargo, experiência ("6 anos de experiência") e habilidades não usam nenhum
# destes padrões, então a triagem continua igual. Dado sensível sem rótulo só é
# mascarado com contexto em 1ª pessoa ("sou", "filiado ao"), para não apagar
# experiência de obra ("Reforma da Igreja Matriz", "Rodovia dos Bandeirantes").
# É uma heurística: o texto mascarado ainda é lido por pessoas, e o resíduo
# conhecido está registrado no risco R-03.

MARCA_REMOVIDO = "[removido]"

# Todos os quantificadores são limitados ({m,n}) e nenhum padrão aninha
# repetições: o custo cresce de forma linear com o tamanho do texto, mesmo em
# PDFs de 5 MB (revisão do priv-3).

_MESES = r"janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro"

# Rótulos cujo valor não interessa à seleção. O valor para em vírgula, ponto,
# ponto e vírgula, barra vertical ou quebra de linha (no máximo 60 caracteres),
# para não apagar o restante de um currículo escrito em uma linha só.
_ROTULOS_PESSOAIS = (
    r"estado\s+civil|religi[ãa]o|cren[çc]a|ra[çc]a(?:\s*/\s*cor)?|etnia|sexo|g[êe]nero"
    r"|orienta[çc][ãa]o\s+sexual|data\s+de\s+nascimento|nascimento|nacionalidade"
    r"|filia[çc][ãa]o|nome\s+d[ao]\s+(?:m[ãa]e|pai)|bairro|tipo\s+sangu[íi]neo|defici[êe]ncia"
)
# Palavras comuns em currículo de obra ("cor-de-rosa", "Saúde - NR-18"): só com dois-pontos.
_ROTULOS_SO_DOIS_PONTOS = r"cor|sa[úu]de|naturalidade"

# Valor de um rótulo: a 1ª palavra e até duas seguintes em minúscula ("união estável",
# "de São Paulo" não). Uma palavra com maiúscula inicia outro trecho ("Cor: parda Pedreiro...").
_VALOR_ROTULO = r"[^\s|;.,]{1,30}(?:[ \t]{1,3}(?-i:[a-zà-ÿ])[^\s|;.,]{0,29}){0,2}"

_PADROES_MASCARA: list[tuple[re.Pattern[str], str]] = [
    # ── 1. Identificadores (antes dos rótulos, para "CPF: 123.456..." não sobrar em pedaços) ──
    (re.compile(r"(?<![\w.+-])[\w.+-]{1,128}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,5}"), MARCA_REMOVIDO),  # e-mail
    (re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b"), MARCA_REMOVIDO),                     # CNPJ (MEI)
    (re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"), MARCA_REMOVIDO),                             # CPF (e números de 11 dígitos, como a CNH)
    (re.compile(r"\bCPF\b\.?\s{0,3}[:\-]?\s{0,3}\d{3}[. ]?\d{3}[. ]?\d{3}[- ]?\d{2}\b", re.IGNORECASE),
     "CPF " + MARCA_REMOVIDO),                                                                      # CPF com rótulo e espaços
    (re.compile(r"\b\d{1,2}\.\d{3}\.\d{3}-[\dXx]\b"), MARCA_REMOVIDO),                             # RG formatado
    (re.compile(r"\bRG\b\.?\s{0,3}(?:n[º°o.]?\s{0,3})?[:\-]?\s{0,3}[\dXx.\-]{5,15}", re.IGNORECASE),
     "RG " + MARCA_REMOVIDO),                                                                       # RG com rótulo
    (re.compile(r"(?:\+?55\s{0,2})?\(\d{2}\)\s{0,2}9?\s?\d{4}[-\s]?\d{4}\b"), MARCA_REMOVIDO),      # telefone com DDD entre parênteses
    (re.compile(r"(?:\+?55\s{0,2})?\b\d{2}\s9\s?\d{4}[-\s]?\d{4}\b"), MARCA_REMOVIDO),              # celular "31 99999-9999"
    (re.compile(r"\b(?:tel|telefone|fone|celular|cel|whatsapp|whats|contato)\b\.?\s{0,3}[:\-]?\s{0,3}"
                r"(?:\+?55\s{0,2})?\(?\d{2}\)?\s{0,2}9?\s?\d{4}[-\s]?\d{4}\b", re.IGNORECASE),
     MARCA_REMOVIDO),                                                                              # telefone com rótulo (inclui fixo sem parênteses)
    (re.compile(r"\b(?:tel|telefone|fone|celular|cel|whatsapp|whats)\b\.?\s{0,3}[:\-]?\s{0,3}9?\d{4}-\d{4}\b",
                re.IGNORECASE), MARCA_REMOVIDO),                                                   # telefone com rótulo e sem DDD
    (re.compile(r"\b9\d{4}-\d{4}\b"), MARCA_REMOVIDO),                                             # celular sem DDD
    (re.compile(r"\b\d{5}-\d{3}\b"), MARCA_REMOVIDO),                                              # CEP
    (re.compile(r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b"), MARCA_REMOVIDO),                          # data completa (conservador: inclui vínculos)
    (re.compile(rf"\b\d{{1,2}}\s+de\s+(?:{_MESES})\s+de\s+\d{{4}}\b", re.IGNORECASE), MARCA_REMOVIDO),  # data por extenso
    # ── 2. Idade (nunca "10 anos de experiência", "8 anos na área", "há 8 anos") ──
    (re.compile(r"\b\d{1,3}\s+anos\s+de\s+idade\b", re.IGNORECASE), MARCA_REMOVIDO),
    (re.compile(r"\b(idade)\s{0,3}[:\-]\s{0,3}\d{1,3}(?:\s+anos)?\b", re.IGNORECASE), rf"\1: {MARCA_REMOVIDO}"),
    (re.compile(r",\s{0,3}\d{1,2}\s+anos\b"
                r"(?!\s+(?:de\s+experi|de\s+atua|de\s+trabalho|de\s+carreira|de\s+profiss|na\s|no\s|em\s|como\s|atuando|trabalhando))",
                re.IGNORECASE), ", " + MARCA_REMOVIDO),
    (re.compile(r"\btenho\s+\d{1,2}\s+anos\b"
                r"(?!\s+(?:de\s+experi|de\s+atua|de\s+trabalho|de\s+carreira|de\s+profiss|na\s|no\s|em\s|como\s|atuando|trabalhando))",
                re.IGNORECASE), MARCA_REMOVIDO),
    # ── 3. Endereço sem rótulo: só com número (sem número não identifica a residência) ──
    (re.compile(r"\b(?:rua|r\.|avenida|av\.?|travessa|alameda|pra[çc]a)\s+[A-Za-zÀ-ÿ ]{1,40}?,?\s{0,3}"
                r"(?:n[º°o.]?\s{0,3})?\d{1,5}\b(?!\s*anos?\b)", re.IGNORECASE), MARCA_REMOVIDO),
    # ── 4. Rótulos (endereço até " - " ou fim do trecho; demais até vírgula ou ponto) ──
    (re.compile(r"\b(endere[çc]o|resid[êe]ncia)\s{0,3}[:\-]\s{0,3}[^\n|;.]{1,80}?(?=\s+-\s+|[\n|;.]|$)", re.IGNORECASE),
     rf"\1: {MARCA_REMOVIDO}"),
    (re.compile(rf"\b({_ROTULOS_PESSOAIS})(?:\s{{0,3}}:\s{{0,3}}|\s{{1,3}}-\s{{1,3}}){_VALOR_ROTULO}", re.IGNORECASE),
     rf"\1: {MARCA_REMOVIDO}"),
    (re.compile(rf"\b({_ROTULOS_SO_DOIS_PONTOS})\s{{0,3}}:\s{{0,3}}{_VALOR_ROTULO}", re.IGNORECASE),
     rf"\1: {MARCA_REMOVIDO}"),
    # ── 5. Estado civil sem rótulo: só com contexto ("sou casada") ──
    (re.compile(r"\b(?:sou|estado\s+civil)\s+(?:solteir[oa]|casad[oa]|divorciad[oa]|separad[oa]|vi[úu]v[oa])\b",
                re.IGNORECASE), MARCA_REMOVIDO),
    (re.compile(r"\buni[ãa]o\s+est[áa]vel\b", re.IGNORECASE), MARCA_REMOVIDO),
    # ── 6. Dados sensíveis (art. 5º II) sem rótulo: só com contexto em 1ª pessoa ──
    (re.compile(r"\b(?:sou|me\s+declaro|autodeclarad[oa])\s+(?:cat[óo]lic[oa]|evang[ée]lic[oa]|protestante|esp[íi]rita"
                r"|umbandista|candomblecista|judeu|judia|mu[çc]ulman[oa]|budista|ateu|ateia)\b", re.IGNORECASE),
     MARCA_REMOVIDO),
    (re.compile(r"\b(?:membro|frequentador[a]?|fiel|congrego|frequento|participo)\s+(?:d[aoe]s?\s+|n[ao]\s+|a\s+)?igreja"
                r"[^\n,.;|]{0,50}", re.IGNORECASE), MARCA_REMOVIDO),
    (re.compile(r"\b(?:sou|me\s+declaro|autodeclarad[oa])\s+(?:negr[oa]|pret[oa]|pard[oa]|branc[oa]|ind[íi]gena|amarel[oa])\b",
                re.IGNORECASE), MARCA_REMOVIDO),
    (re.compile(r"\bsou\s+(?:heterossexual|homossexual|gay|l[ée]sbica|bissexual|transg[êe]nero|trans)\b", re.IGNORECASE),
     MARCA_REMOVIDO),
    (re.compile(r"\bCID[\s-]?(?:10[\s-]?)?[A-Z]\d{2}(?:\.\d)?\b", re.IGNORECASE), MARCA_REMOVIDO),
    (re.compile(r"\b(?:PcD|pessoa\s+com\s+defici[êe]ncia|defici[êe]ncia\s+(?:f[íi]sica|auditiva|visual|intelectual|mental|m[úu]ltipla))\b",
                re.IGNORECASE), MARCA_REMOVIDO),
    (re.compile(r"\b(?:portador[a]?\s+de\s+|tenho\s+|diagn[óo]stico\s+de\s+)"
                r"(?:hiv|aids|diabetes|epilepsia|c[âa]ncer|depress[ãa]o|esquizofrenia|transtorno[^\n,.;|]{0,30}"
                r"|s[íi]ndrome[^\n,.;|]{0,30}|doen[çc]a[^\n,.;|]{0,30}|defici[êe]ncia[^\n,.;|]{0,30})", re.IGNORECASE),
     MARCA_REMOVIDO),
    (re.compile(r"\b(?:hiv|soropositiv[oa])\b", re.IGNORECASE), MARCA_REMOVIDO),
    (re.compile(r"\b(?:sindicalizad[oa]|(?:filiad[oa]|associad[oa]|membro)\s+(?:a[oa]\s+|d[oa]\s+)?sindicato[^\n,.;|]{0,60})",
                re.IGNORECASE), MARCA_REMOVIDO),
    (re.compile(r"\b(?:filiad[oa]|membro|militante)\s+(?:a[oa]\s+|d[oa]\s+)?partido[^\n,.;|]{0,60}", re.IGNORECASE),
     MARCA_REMOVIDO),
    (re.compile(r"\b(?i:filiad[oa]\s+a[oa])\s+(?!CREA\b|CAU\b|CRT\b|CFT\b|CONFEA\b|CRQ\b|SINDUSCON\b|SENAI\b|IBAPE\b|IBRACON\b|ABNT\b|CRECI\b|ABECE\b)[A-Z]{2,8}\b"),
     MARCA_REMOVIDO),
]


def mascarar_dados_pessoais(texto: str) -> str:
    """Troca por [removido] os dados pessoais e sensíveis que a seleção não usa."""
    if not texto:
        return texto
    for padrao, substituto in _PADROES_MASCARA:
        texto = padrao.sub(substituto, texto)
    return texto


# =============================================================================
# Pipeline principal (síncrono)
# =============================================================================

def processar_curriculo(nome: str, texto: str) -> DadosCurriculo:
    """
    Executa extração de cargo, experiência, habilidades e resumo.

    Síncrono por design — chamado via asyncio.to_thread no router async.
    """
    nlp = _get_nlp()
    texto_nlp = texto[:8_000]  # limite seguro para o modelo pt

    cargo: str | None = None
    habilidades: list[str] | None = None
    if nlp is not None:
        try:
            doc = nlp(texto_nlp)
            cargo       = _extrair_cargo_spacy(doc, texto) or _extrair_cargo_regex(texto)
            habilidades = _extrair_habilidades_spacy(doc, texto)
        except Exception as exc:
            # o NLP nunca derruba o cadastro: cai na extração por regex (A-21).
            # Só tipo e local do erro: a mensagem pode trazer trecho do currículo (A-25).
            logger.warning("NLP falhou; usando extração por regex: %s", descrever_erro(exc))
            cargo = habilidades = None
    if habilidades is None:
        cargo       = _extrair_cargo_regex(texto)
        habilidades = _extrair_habilidades_regex(texto)

    experiencia = extrair_experiencia(texto)
    resumo = gerar_resumo_local(nome, cargo, experiencia, habilidades)

    return DadosCurriculo(
        texto=texto,
        cargo=cargo,
        experiencia_anos=experiencia,
        habilidades=habilidades,
        resumo=resumo,
    )


# =============================================================================
# Scoring de compatibilidade
# =============================================================================

def calcular_score(
    vaga_habilidades: str,
    vaga_requisitos: str,
    candidato_habilidades: str,
    experiencia_anos: float,
) -> tuple[float, list[str]]:
    alvo = set(_normalizar_lista(vaga_habilidades + "," + vaga_requisitos))
    cand = set(_normalizar_lista(candidato_habilidades))

    if not alvo:
        return 0.0, ["A vaga não possui habilidades suficientes para comparação."]

    intersecao    = alvo & cand
    score_hab     = len(intersecao) / len(alvo)
    bonus_exp     = min(experiencia_anos / 10, 0.25)
    score         = min(1.0, score_hab * 0.75 + bonus_exp)

    motivos: list[str] = []
    if intersecao:
        motivos.append("Compatibilidade em: " + ", ".join(sorted(intersecao)))
    else:
        motivos.append("Poucas habilidades em comum com a vaga.")
    if experiencia_anos > 0:
        motivos.append(f"Experiência informada: {experiencia_anos:.1f} ano(s).")

    return round(score * 100, 1), motivos


def _normalizar_lista(texto: str) -> list[str]:
    partes = re.split(r"[,;\n\|/]", texto.lower())
    return [p.strip() for p in partes if len(p.strip()) >= 3]