"""
limite_login.py — Limite de tentativas de login (achado A-06).

Cada tentativa de login para um e-mail é contada ANTES de verificar a senha.
Depois de MAX_FALHAS tentativas sem sucesso dentro de JANELA_S segundos, as
próximas são recusadas por BLOQUEIO_S segundos, mesmo com a senha certa.
Um login bem-sucedido zera o contador.

Decisões:
  • Reserva atômica: checar o bloqueio e contar a tentativa acontecem sob o
    mesmo lock. Assim, requisições simultâneas (a verificação PBKDF2 é lenta e
    roda no threadpool) não conseguem passar todas antes de a contagem subir.
  • A chave é o e-mail normalizado, não o IP: no Render a API recebe o IP do
    proxy, e limitar por IP bloquearia todos os usuários juntos.
  • E-mails inexistentes contam igual aos existentes.
  • O estado fica na memória do processo. Basta porque a API roda com um único
    worker (start.sh); com mais workers, o contador precisaria ir para o banco
    ou para um cache compartilhado.
"""
from __future__ import annotations

import hashlib
import logging
import math
import threading
import time
from collections.abc import Callable

logger = logging.getLogger(__name__)

MAX_FALHAS = 5
JANELA_S = 15 * 60
BLOQUEIO_S = 15 * 60
LIMITE_CHAVES = 10_000  # acima disso, poda imediata de chaves vencidas


class LimiteTentativas:
    def __init__(
        self,
        max_falhas: int = MAX_FALHAS,
        janela_s: float = JANELA_S,
        bloqueio_s: float = BLOQUEIO_S,
        limite_chaves: int = LIMITE_CHAVES,
        descricao: str = "Login",
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_falhas = max_falhas
        self._janela_s = janela_s
        self._bloqueio_s = bloqueio_s
        self._limite_chaves = limite_chaves
        self._relogio = relogio
        self._descricao = descricao
        self._tentativas: dict[str, list[float]] = {}
        self._bloqueado_ate: dict[str, float] = {}
        self._ultima_poda = relogio()
        self._lock = threading.Lock()

    @staticmethod
    def _chave(email: str) -> str:
        return email.strip().lower()

    def tentativa(self, email: str) -> int:
        """
        Reserva uma tentativa de login para o e-mail.

        Retorna 0 se a tentativa pode prosseguir (e ela já fica contada como
        falha até `registrar_sucesso`), ou os segundos restantes de bloqueio.
        """
        chave = self._chave(email)
        with self._lock:
            agora = self._relogio()
            self._podar_se_preciso(agora)

            ate = self._bloqueado_ate.get(chave)
            if ate is not None:
                if ate > agora:
                    return math.ceil(ate - agora)
                del self._bloqueado_ate[chave]

            recentes = [t for t in self._tentativas.get(chave, []) if agora - t < self._janela_s]
            if len(recentes) >= self._max_falhas:
                self._bloqueado_ate[chave] = agora + self._bloqueio_s
                self._tentativas.pop(chave, None)
                logger.warning(
                    "%s bloqueado por %d s após %d tentativas (chave %s).",
                    self._descricao, self._bloqueio_s, self._max_falhas, _identificador(chave),
                )
                return math.ceil(self._bloqueio_s)

            recentes.append(agora)
            self._tentativas[chave] = recentes
            return 0

    def registrar_sucesso(self, email: str) -> None:
        chave = self._chave(email)
        with self._lock:
            self._tentativas.pop(chave, None)
            self._bloqueado_ate.pop(chave, None)

    def limpar(self) -> None:
        with self._lock:
            self._tentativas.clear()
            self._bloqueado_ate.clear()

    def _podar_se_preciso(self, agora: float) -> None:
        """Remove chaves vencidas a cada janela ou quando há chaves demais (chamado com o lock)."""
        total = len(self._tentativas) + len(self._bloqueado_ate)
        if total <= self._limite_chaves and agora - self._ultima_poda < self._janela_s:
            return
        self._ultima_poda = agora
        for chave in [c for c, ts in self._tentativas.items() if agora - ts[-1] >= self._janela_s]:
            del self._tentativas[chave]
        for chave in [c for c, ate in self._bloqueado_ate.items() if ate <= agora]:
            del self._bloqueado_ate[chave]


def _identificador(chave: str) -> str:
    """Identificador curto para log, sem expor o e-mail (LGPD, item P5)."""
    return hashlib.sha256(chave.encode()).hexdigest()[:10]


limite_login = LimiteTentativas()
