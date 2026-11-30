# backend/app/models/__init__.py
"""
Pacote de modelos — re-exporta todos os símbolos dos submódulos de domínio.
A ordem de importação é obrigatória para evitar erros circulares de runtime.
"""

# 1. Core (Base estável sem dependências)
from .core import (
    Obra,
    PerfilUsuario,
    Prioridade,
    StatusObra,
    Usuario,
)

# 2. Logístico (Depende do Core)
from .logistico import (
    Fornecedor,
    HistoricoEntrega,
    NivelAlerta,
    Pedido,
    StatusPedido,
)

# 3. RH (Independente)
from .rh import (
    BaseLegalCandidato,
    Candidato,
    DecisaoCandidato,
    DecisaoSelecao,
    StatusVaga,
    Vaga,
)

# 4. Trilha de auditoria (A-04): importar registra os listeners de gravação
from .auditoria import AcaoAuditoria, AuditLog

# 5. Solicitações do titular (priv-8)
from .privacidade import RelacaoTitular, SolicitacaoTitular, StatusSolicitacao, TipoSolicitacao

# 6. Central de Serviços (svc-1)
from .chamados import Chamado, PrioridadeChamado, StatusChamado, TipoChamado

__all__ = [
    "PerfilUsuario", "Prioridade", "StatusObra", "Usuario", "Obra",
    "StatusPedido", "NivelAlerta", "Fornecedor", "HistoricoEntrega", "Pedido",
    "StatusVaga", "Vaga", "Candidato", "BaseLegalCandidato", "DecisaoCandidato", "DecisaoSelecao",
    "AuditLog", "AcaoAuditoria",
    "SolicitacaoTitular", "RelacaoTitular", "TipoSolicitacao", "StatusSolicitacao",
    "Chamado", "PrioridadeChamado", "StatusChamado", "TipoChamado",
]