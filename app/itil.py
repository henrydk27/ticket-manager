"""Guias ITIL e de governança da T.I: texto escrito no sistema e, se quiser, um arquivo junto.

Quem tem a tela Preventivas consulta; só administradores cadastram, editam e apagam.
O texto aceita uma formatação simples (veja formatar) e o arquivo fica na pasta dos anexos.
"""

import re

from markupsafe import Markup, escape
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from . import anexos as arquivos_disco
from .anexos import AnexoInvalido, Arquivo
from .documentos import EXTENSOES_DOCUMENTO
from .modelos import CATEGORIAS_ITIL, GuiaItil, Usuario
from .servicos import ErroValidacao, _escapar_like

CONTEUDO_MAX = 100_000


# ─── formatação do texto ─────────────────────────────────────────────────────

_NEGRITO = re.compile(r"\*\*(.+?)\*\*")
_LINK = re.compile(r"(https?://[^\s<]+[^\s<.,;:!?)\]])")
_TITULO = re.compile(r"^(#{1,3})\s+(.*)$")
_ITEM = re.compile(r"^[-*•]\s+(.*)$")
_NUMERADO = re.compile(r"^\d+[.)]\s+(.*)$")
_DESTAQUE = re.compile(r"^>\s?(.*)$")


def _em_linha(texto: str) -> str:
    """Escapa o HTML e aplica **negrito** e links (http/https)."""
    t = str(escape(texto))
    t = _NEGRITO.sub(r"<strong>\1</strong>", t)
    return _LINK.sub(r'<a href="\1" target="_blank" rel="noopener noreferrer">\1</a>', t)


def formatar(texto: str | None) -> Markup:
    """Texto simples → HTML seguro.

    # Título, ## Subtítulo, ### Seção · "- item" (lista) · "1. passo" (lista numerada) ·
    "> texto" (destaque) · **negrito** · links http(s) · linha em branco separa parágrafos.
    """
    if not texto:
        return Markup("")
    saida: list[str] = []
    bloco: list[str] = []          # linhas do parágrafo ou itens da lista atual
    tipo = None                    # "p", "ul", "ol" ou "quote"

    def fechar():
        nonlocal bloco, tipo
        if tipo == "p":
            saida.append("<p>" + "<br>".join(bloco) + "</p>")
        elif tipo in ("ul", "ol"):
            saida.append(f"<{tipo}>" + "".join(f"<li>{i}</li>" for i in bloco) + f"</{tipo}>")
        elif tipo == "quote":
            saida.append('<blockquote class="guia-destaque">' + "<br>".join(bloco) + "</blockquote>")
        bloco, tipo = [], None

    def adicionar(novo_tipo: str, conteudo: str):
        nonlocal tipo
        if tipo != novo_tipo:
            fechar()
            tipo = novo_tipo
        bloco.append(_em_linha(conteudo))

    for linha in texto.replace("\r\n", "\n").split("\n"):
        linha = linha.rstrip()
        if not linha.strip():
            fechar()
        elif m := _TITULO.match(linha):
            fechar()
            nivel = len(m.group(1)) + 1                     # # → h2, ## → h3, ### → h4
            saida.append(f"<h{nivel}>{_em_linha(m.group(2))}</h{nivel}>")
        elif m := _ITEM.match(linha.strip()):
            adicionar("ul", m.group(1))
        elif m := _NUMERADO.match(linha.strip()):
            adicionar("ol", m.group(1))
        elif m := _DESTAQUE.match(linha.strip()):
            adicionar("quote", m.group(1))
        else:
            adicionar("p", linha.strip())
    fechar()
    return Markup("\n".join(saida))


# ─── consulta ────────────────────────────────────────────────────────────────

def listar(s: Session, texto: str = "", categoria: str = "") -> list[GuiaItil]:
    cond = []
    if texto:
        termo = f"%{_escapar_like(texto.strip())}%"
        cond.append(or_(GuiaItil.titulo.ilike(termo, escape="\\"), GuiaItil.resumo.ilike(termo, escape="\\"),
                        GuiaItil.conteudo.ilike(termo, escape="\\"), GuiaItil.nome.ilike(termo, escape="\\")))
    if categoria:
        cond.append(GuiaItil.categoria == categoria)
    return list(s.scalars(select(GuiaItil).where(*cond).order_by(func.lower(GuiaItil.titulo), GuiaItil.id)))


def contagem_por_categoria(s: Session) -> dict[str, int]:
    return dict(s.execute(select(GuiaItil.categoria, func.count(GuiaItil.id)).group_by(GuiaItil.categoria)).all())


def obter(s: Session, guia_id: int) -> GuiaItil | None:
    return s.get(GuiaItil, guia_id)


# ─── cadastro ────────────────────────────────────────────────────────────────

def _validar(dados: dict) -> dict:
    titulo = " ".join((dados.get("titulo") or "").split())
    if not titulo or len(titulo) > 150:
        raise ErroValidacao("Informe o título do guia (até 150 caracteres).")
    if dados.get("categoria") not in CATEGORIAS_ITIL:
        raise ErroValidacao("Escolha a categoria do guia.")
    conteudo = (dados.get("conteudo") or "").replace("\r\n", "\n").strip()
    if len(conteudo) > CONTEUDO_MAX:
        raise ErroValidacao(f"O texto passou do limite de {CONTEUDO_MAX:,} caracteres: divida em mais de um guia."
                            .replace(",", "."))
    return {"titulo": titulo, "categoria": dados["categoria"], "conteudo": conteudo or None,
            "resumo": " ".join((dados.get("resumo") or "").split())[:300] or None}


def salvar(s: Session, atual: GuiaItil | None, dados: dict, arq: Arquivo | None, autor: Usuario) -> GuiaItil:
    """Cria (atual=None) ou atualiza. Precisa de texto ou arquivo; um arquivo novo substitui o anterior
    e "remover_arquivo" tira o atual."""
    v = _validar(dados)
    if arq is not None and arquivos_disco.extensao(arq.nome) not in EXTENSOES_DOCUMENTO:
        raise AnexoInvalido(f"Tipo de arquivo não aceito: {arq.nome} (use PDF, Word, Excel, PowerPoint, "
                            "texto ou imagem).")
    remover = arq is None and atual is not None and dados.get("remover_arquivo") == "1"
    tera_arquivo = arq is not None or (atual is not None and atual.arquivo and not remover)
    if not v["conteudo"] and not tera_arquivo:
        raise ErroValidacao("Escreva o conteúdo do guia ou anexe um arquivo.")

    guia = atual or GuiaItil()
    for campo, valor in v.items():
        setattr(guia, campo, valor)
    antigo = None
    if arq is not None or remover:
        antigo = guia.arquivo
        guia.arquivo = guia.nome = guia.tipo = guia.tamanho = None
    if arq is not None:
        guia.arquivo = arquivos_disco.gravar(arq)
        guia.nome, guia.tipo, guia.tamanho = arq.nome, arq.tipo[:100], len(arq.conteudo)
    guia.autor_id = autor.id
    if atual is None:
        s.add(guia)
    try:
        s.commit()
    except Exception:
        s.rollback()
        if arq is not None:
            arquivos_disco.remover(guia.arquivo)
        raise
    if antigo:
        arquivos_disco.remover(antigo)
    return guia


def apagar(s: Session, guia: GuiaItil) -> None:
    nome = guia.arquivo
    s.delete(guia)
    s.commit()
    if nome:
        arquivos_disco.remover(nome)
