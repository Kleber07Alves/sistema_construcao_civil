# backend/Dockerfile
# Imagem de produção da API (Render). Roda como usuário comum, sem dependências de teste (ops-5; A-13).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/tmp

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Usuário sem privilégios: sem senha, sem shell de login, uid fixo (fora da faixa de usuários do sistema).
# HOME=/tmp: bibliotecas que criarem cache em ~ escrevem num lugar gravável, sem home de verdade.
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

# Só as dependências de produção (pytest/httpx ficam em requirements-dev.txt)
COPY requirements.txt .
RUN pip install --no-cache-dir --timeout=120 --retries=5 -r requirements.txt

# Sem "|| echo": se o download falhar, o build falha, em vez de publicar uma imagem que
# triaria currículos só pelo fallback sem ninguém saber (A-27). O fallback continua no
# código para o desenvolvimento local sem o modelo (A-21).
# Versão fixa (a mesma do ci.yml): CI e imagem testam e rodam o mesmo modelo.
RUN python -m spacy download pt_core_news_sm-3.8.0 --direct \
    && python -c "import spacy; spacy.load('pt_core_news_sm')"

# Código de propriedade do root e só leitura para o app: o processo não consegue alterar o próprio código
COPY . .
COPY start.sh /start.sh
# bytecode compilado no build (o processo não grava .pyc em tempo de execução)
RUN chmod 0755 /start.sh && python -m compileall -q app alembic

USER app

EXPOSE 8000

CMD ["/start.sh"]
