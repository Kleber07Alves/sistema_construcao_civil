"use client";
// ─────────────────────────────────────────────────────────────────────────────
// Página pública de privacidade (passo priv-8; achado A-19; risco R-21).
// Resumo da política (docs/governanca/lgpd/04-politica-privacidade.md), aviso de coleta
// (Anexo A) e formulário de solicitação do titular (LGPD arts. 18 e 19). Abre com e sem login.
// ─────────────────────────────────────────────────────────────────────────────
import { useState, type FormEvent } from "react";
import { apiJson } from "@/lib/api";

type Recebida = { protocolo: string; prazo_resposta: string };

const TIPOS: { valor: string; rotulo: string }[] = [
  { valor: "acesso", rotulo: "Saber quais dados vocês têm sobre mim" },
  { valor: "portabilidade", rotulo: "Receber meus dados em arquivo" },
  { valor: "correcao", rotulo: "Corrigir dados" },
  { valor: "eliminacao", rotulo: "Apagar (anonimizar) meus dados" },
  { valor: "revogacao_consentimento", rotulo: "Retirar a autorização do banco de talentos" },
  { valor: "revisao_decisao", rotulo: "Pedir revisão de uma decisão sobre mim" },
  { valor: "informacao", rotulo: "Saber com quem meus dados são compartilhados" },
  { valor: "outro", rotulo: "Outro assunto de privacidade" },
];

const RELACOES: { valor: string; rotulo: string }[] = [
  { valor: "candidato", rotulo: "Sou candidato a uma vaga" },
  { valor: "funcionario", rotulo: "Sou funcionário e uso o sistema" },
  { valor: "fornecedor", rotulo: "Sou contato de um fornecedor" },
  { valor: "outro", rotulo: "Outro" },
];

const EMAIL_PRIVACIDADE = "privacidade@construtora.test"; // endereço do cenário (lgpd/01 §5)

export default function PrivacidadePage() {
  const [nome, setNome] = useState("");
  const [email, setEmail] = useState("");
  const [relacao, setRelacao] = useState("candidato");
  const [tipo, setTipo] = useState("acesso");
  const [mensagem, setMensagem] = useState("");
  const [apelidoExtra, setApelidoExtra] = useState(""); // armadilha anti-robô: escondida de pessoas
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");
  const [recebida, setRecebida] = useState<Recebida | null>(null);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setErro("");
    setEnviando(true);
    try {
      const r = await apiJson<Recebida>("/privacidade/solicitacoes", {
        method: "POST",
        body: JSON.stringify({ nome, email, relacao, tipo, mensagem, apelido_extra: apelidoExtra }),
      });
      setRecebida(r);
      setNome(""); setEmail(""); setMensagem("");
    } catch (ex) {
      const texto = ex instanceof Error ? ex.message : "";
      setErro(texto.startsWith("Dados inválidos")
        ? "Confira os dados: e-mail completo (ex.: nome@provedor.com.br) e mensagem com pelo menos 10 caracteres."
        : texto || "Não foi possível enviar o pedido.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="container" style={{ maxWidth: 860 }}>
      <h1>Privacidade e seus dados</h1>
      <p className="muted">
        Resumo da política de privacidade do Sistema de Gestão para Construção Civil. Aqui você vê como seus dados são
        usados e pode fazer um pedido sobre eles.
      </p>

      <section className="card" aria-labelledby="aviso">
        <h2 id="aviso">Se você enviou um currículo</h2>
        <ul>
          <li>Usamos o currículo <strong>só para a seleção</strong> e o guardamos por até <strong>6 meses</strong>.</li>
          <li>
            Antes de guardar, o sistema esconde CPF, RG, endereço, telefone, data de nascimento e informações sensíveis
            (saúde, religião, origem racial, filiação sindical ou partidária). Por isso, não precisa incluí-los.
          </li>
          <li>
            Um sistema sugere uma pontuação comparando suas habilidades e experiência com a vaga, mas{" "}
            <strong>quem decide é sempre uma pessoa</strong>, e a decisão fica registrada. Você pode pedir a revisão.
          </li>
          <li>
            Só guardamos o currículo no banco de talentos (por 12 meses) <strong>se você autorizar</strong>, e você pode
            retirar a autorização quando quiser.
          </li>
          <li>Depois do prazo, os dados que identificam você são apagados (anonimizados) automaticamente.</li>
        </ul>
      </section>

      <section className="card" aria-labelledby="quem">
        <h2 id="quem">Quem vê e com quem compartilhamos</h2>
        <p>
          Só gestores e o RH veem dados de candidatos, e cada consulta fica registrada. Não vendemos dados e não os
          usamos para propaganda. O sistema é hospedado em provedores de tecnologia (Render, nos Estados Unidos; Vercel;
          Neon), que só processam os dados para prestar o serviço. Não enviamos currículos a serviços de inteligência
          artificial de terceiros.
        </p>
      </section>

      <section className="card" aria-labelledby="direitos">
        <h2 id="direitos">Seus direitos</h2>
        <p>
          Você pode pedir: acesso aos seus dados, uma cópia em arquivo, correção, eliminação, retirada da autorização do
          banco de talentos, revisão de uma decisão e informação sobre com quem compartilhamos. Respondemos em até{" "}
          <strong>15 dias</strong>. Você também pode reclamar à Autoridade Nacional de Proteção de Dados (ANPD).
        </p>
        <p className="muted">
          Contato do encarregado de dados: <a href={`mailto:${EMAIL_PRIVACIDADE}`}>{EMAIL_PRIVACIDADE}</a>
        </p>
      </section>

      <section className="card" aria-labelledby="pedido">
        <h2 id="pedido">Fazer um pedido</h2>

        {recebida && (
          <p className="success" role="status">
            Pedido recebido. Protocolo <strong>{recebida.protocolo}</strong>. Responderemos até{" "}
            <strong>{new Date(`${recebida.prazo_resposta}T12:00:00`).toLocaleDateString("pt-BR")}</strong> pelo e-mail
            informado. Guarde o protocolo.
          </p>
        )}
        {erro && <p className="error" role="alert">{erro}</p>}

        <form className="form" onSubmit={enviar}>
          <label>
            Nome
            <input className="input" value={nome} onChange={(e) => setNome(e.target.value)} maxLength={160} required />
          </label>
          <label>
            E-mail para resposta
            <input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} maxLength={180} required />
          </label>
          <label>
            Sua relação com a construtora
            <select className="select" value={relacao} onChange={(e) => setRelacao(e.target.value)}>
              {RELACOES.map((r) => <option key={r.valor} value={r.valor}>{r.rotulo}</option>)}
            </select>
          </label>
          <label>
            O que você quer pedir
            <select className="select" value={tipo} onChange={(e) => setTipo(e.target.value)}>
              {TIPOS.map((t) => <option key={t.valor} value={t.valor}>{t.rotulo}</option>)}
            </select>
          </label>
          <label>
            Explique o pedido (não inclua CPF, RG ou dados de saúde)
            <textarea className="textarea" value={mensagem} onChange={(e) => setMensagem(e.target.value)}
                      minLength={10} maxLength={2000} required />
          </label>
          {/* Armadilha: invisível e fora da navegação por teclado; robôs costumam preenchê-la. */}
          <div aria-hidden="true" style={{ position: "absolute", left: "-10000px", width: 1, height: 1, overflow: "hidden" }}>
            <label>
              Não preencha este campo
              <input name="apelido_extra" tabIndex={-1} autoComplete="off" value={apelidoExtra} onChange={(e) => setApelidoExtra(e.target.value)} />
            </label>
          </div>
          <button type="submit" className="button" disabled={enviando}>
            {enviando ? "Enviando…" : "Enviar pedido"}
          </button>
          <p className="muted" style={{ fontSize: 13 }}>
            Usamos estes dados só para atender e comprovar o atendimento do seu pedido, e os guardamos por 5 anos depois
            de encerrado (LGPD, art. 7º, II). Podemos pedir que você confirme sua identidade antes de entregar ou alterar
            dados.
          </p>
        </form>
      </section>
    </main>
  );
}
