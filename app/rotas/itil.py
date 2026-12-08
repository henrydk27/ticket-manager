"""Guias ITIL e governança (Preventivas → ITIL): quem tem a tela Preventivas consulta;
administradores cadastram, editam e apagam."""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, send_file, url_for

from .. import anexos as arquivos_disco
from .. import itil
from ..anexos import TIPOS_EXIBIVEIS, AnexoInvalido, ler_anexos
from ..banco import db
from ..documentos import EXTENSOES_DOCUMENTO
from ..modelos import CATEGORIAS_ITIL
from ..seguranca import admin_obrigatorio, tela_obrigatoria
from ..servicos import ErroValidacao

bp = Blueprint("itil", __name__, url_prefix="/itil")


def _obter(guia_id: int):
    guia = itil.obter(db(), guia_id)
    if guia is None:
        abort(404)
    return guia


def _formulario(guia):
    """Cadastro (guia=None) e edição usam o mesmo formulário."""
    if request.method == "POST":
        try:
            arquivos = ler_anexos(request.files.getlist("arquivo"))[:1]
            salvo = itil.salvar(db(), guia, request.form, arquivos[0] if arquivos else None, g.usuario)
        except (ErroValidacao, AnexoInvalido) as e:
            flash(str(e), "erro")
        else:
            flash(f"Guia “{salvo.titulo}” {'salvo' if guia else 'cadastrado'}.", "ok")
            return redirect(url_for("itil.guia", guia_id=salvo.id))
        dados = request.form
    elif guia:
        dados = {"titulo": guia.titulo, "categoria": guia.categoria, "resumo": guia.resumo or "",
                 "conteudo": guia.conteudo or ""}
    else:
        dados = {"categoria": request.args.get("categoria", "")}
    return render_template("itil/editar.html", guia=guia, dados=dados, CATEGORIAS=CATEGORIAS_ITIL,
                           extensoes=",".join(sorted(EXTENSOES_DOCUMENTO)))


@bp.route("/")
@tela_obrigatoria("preventivas")
def lista():
    texto = request.args.get("q", "").strip()[:100]
    categoria = request.args.get("categoria", "")
    categoria = categoria if categoria in CATEGORIAS_ITIL else ""
    return render_template("itil/lista.html", itens=itil.listar(db(), texto, categoria), texto=texto,
                           categoria=categoria, CATEGORIAS=CATEGORIAS_ITIL,
                           contagem=itil.contagem_por_categoria(db()))


@bp.route("/<int:guia_id>")
@tela_obrigatoria("preventivas")
def guia(guia_id: int):
    g_ = _obter(guia_id)
    return render_template("itil/guia.html", guia=g_, conteudo=itil.formatar(g_.conteudo))


@bp.route("/novo", methods=["GET", "POST"])
@admin_obrigatorio
def novo():
    return _formulario(None)


@bp.route("/<int:guia_id>/editar", methods=["GET", "POST"])
@admin_obrigatorio
def editar(guia_id: int):
    return _formulario(_obter(guia_id))


@bp.route("/<int:guia_id>/apagar", methods=["POST"])
@admin_obrigatorio
def apagar(guia_id: int):
    g_ = _obter(guia_id)
    itil.apagar(db(), g_)
    flash(f"Guia “{g_.titulo}” apagado.", "ok")
    return redirect(url_for("itil.lista"))


@bp.route("/<int:guia_id>/arquivo")
@tela_obrigatoria("preventivas")
def arquivo(guia_id: int):
    g_ = _obter(guia_id)
    if not g_.arquivo:
        abort(404)
    ext = arquivos_disco.extensao(g_.nome)
    exibir = ext in TIPOS_EXIBIVEIS and request.args.get("baixar") is None
    try:
        return send_file(arquivos_disco.caminho(g_.arquivo),
                         mimetype=TIPOS_EXIBIVEIS.get(ext, "application/octet-stream"),
                         as_attachment=not exibir, download_name=g_.nome, max_age=0)
    except FileNotFoundError:
        abort(404)
