"""Indicadores e relatório (quem atende) e gestão de usuários (administrador)."""

from datetime import date, datetime, timedelta

from flask import (Blueprint, abort, flash, g, redirect, render_template, request,
                   send_file, url_for)

from .. import exportacao, notificacoes, servicos, sla
from ..banco import db
from ..modelos import AVALIACOES, PAPEIS, SETOR_TI, SETORES, Usuario, agora
from ..seguranca import admin_obrigatorio, login_obrigatorio

bp = Blueprint("admin", __name__)

MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro",
         "Outubro", "Novembro", "Dezembro"]
ANO_INTEIRO = "todos"
ABAS = {"geral": "Visão geral", "sla": "SLA", "demanda": "Demanda", "qualidade": "Qualidade"}


def _periodo_indicadores(anos: list[int]) -> dict:
    """Período dos indicadores: um mês (?ano=&mes=1..12) ou o ano inteiro (?mes=todos).
    Sem filtro, o mês vigente. Fim exclusivo, nunca depois de agora."""
    a = request.args
    momento = agora()
    hoje = momento.date()
    try:
        ano = int(a.get("ano", hoje.year))
    except ValueError:
        ano = hoje.year
    ano = ano if ano in anos else hoje.year
    mes = a.get("mes", str(hoje.month))
    if mes == ANO_INTEIRO:
        inicio, fim, nome = datetime(ano, 1, 1), datetime(ano + 1, 1, 1), f"Ano de {ano}"
    else:
        try:
            m = int(mes)
        except ValueError:
            m = hoje.month
        limite = hoje.month if ano == hoje.year else 12
        m = m if 1 <= m <= limite else limite
        mes = str(m)
        inicio = datetime(ano, m, 1)
        fim = datetime(ano + (m == 12), m % 12 + 1, 1)
        nome = f"{MESES[m - 1]} de {ano}"
    fim = min(fim, momento + timedelta(seconds=1))
    ultimo = (fim - timedelta(seconds=1)).date()
    return {"ano": ano, "mes": mes, "inicio": inicio, "fim": fim, "nome": nome, "ultimo": ultimo,
            "meses": MESES[:hoje.month if ano == hoje.year else 12],
            "texto": f"{inicio:%d/%m/%Y} a {ultimo:%d/%m/%Y}" if inicio.date() != ultimo else f"{ultimo:%d/%m/%Y}"}


def _setor_do_filtro() -> str | None:
    """Só o admin escolhe o setor (?setor=); quem atende vê sempre o próprio setor."""
    setor = request.args.get("setor", "")
    return setor if g.usuario.is_admin and setor in SETORES else None


@bp.route("/painel")
@login_obrigatorio
def painel():
    """Endereço antigo: os favoritos continuam funcionando."""
    return redirect(url_for("admin.indicadores", **request.args), 301)


@bp.route("/indicadores")
@login_obrigatorio
def indicadores():
    setor = _setor_do_filtro()
    anos = servicos.anos_com_chamados(db())
    per = _periodo_indicadores(anos)
    u = g.usuario
    abas = dict(ABAS)
    if not (u.is_admin or u.setor == SETOR_TI):       # SLA só existe nos chamados da T.I
        abas.pop("sla")
    aba = request.args.get("aba", "geral")
    aba = aba if aba in abas else "geral"
    # parâmetros do filtro, repassados às abas
    filtro = {"ano": per["ano"], "mes": per["mes"]}
    if setor:
        filtro["setor"] = setor
    return render_template(
        "admin/indicadores.html", d=servicos.indicadores(db(), per["inicio"], per["fim"], u, setor),
        atencao=servicos.atencao(db(), u, setor) if aba == "geral" else [],
        per=per, anos=anos, ANO_INTEIRO=ANO_INTEIRO, setor=setor,
        filtro_aval=request.args.get("avaliacao", "") if request.args.get("avaliacao") in (*AVALIACOES, "sem") else "", abas=abas, aba=aba, filtro=filtro,
        setores=list(servicos.atendentes_por_setor(db())))


# ─── USUÁRIOS ───────────────────────────────────────────────────────────────

@bp.route("/usuarios")
@admin_obrigatorio
def usuarios():
    a = request.args
    f = servicos.FiltrosUsuarios(
        texto=a.get("q", "").strip()[:100],
        setor=a.get("setor", "") if a.get("setor") in SETORES else "",
        papel=a.get("papel", "") if a.get("papel") in PAPEIS else "",
        situacao=a.get("situacao", "") if a.get("situacao") in servicos.SITUACOES_CONTA else "",
    )
    filtrado = any((f.texto, f.setor, f.papel, f.situacao))
    return render_template("admin/usuarios.html", usuarios=servicos.listar_usuarios(db(), f), f=f,
                           filtrado=filtrado, contagem=servicos.contagem_de_contas(db()),
                           SITUACOES_CONTA=servicos.SITUACOES_CONTA,
                           pedidos=servicos.listar_usuarios(db(), servicos.FiltrosUsuarios(situacao="senha")))


def _alvo(usuario_id: int) -> Usuario:
    u = db().get(Usuario, usuario_id)
    if u is None:
        abort(404)
    return u


@bp.route("/usuarios/novo", methods=["GET", "POST"])
@admin_obrigatorio
def usuario_novo():
    """Cadastro pelo admin (ex.: para atribuir equipamentos a quem ainda não tem conta)."""
    f = request.form
    if request.method == "POST":
        try:
            u = servicos.cadastrar_pelo_admin(db(), f.get("nome", ""), f.get("login", ""), f.get("email", ""),
                                              f.get("setor", ""), f.get("atende") == "1", f.get("papel", ""),
                                              f.getlist("telas"))
        except servicos.ErroValidacao as e:
            flash(str(e), "erro")
        else:
            flash(f"Conta de {u.nome} criada. No primeiro acesso, a pessoa digita só o usuário "
                  f"\u201c{u.login}\u201d e clica em Entrar para criar a própria senha (prazo de 7 dias).", "ok")
            return redirect(url_for("admin.usuarios", _anchor=f"u{u.id}"))
    return render_template("admin/usuario.html", conta=None, form=f,
                           telas=f.getlist("telas") if request.method == "POST" else [])


@bp.route("/usuarios/<int:usuario_id>/editar", methods=["GET", "POST"])
@admin_obrigatorio
def usuario_editar(usuario_id: int):
    """Corrige nome, usuário, e-mail, setor, perfil, "atende chamados" e as telas de uma conta."""
    u = _alvo(usuario_id)
    if request.method == "POST":
        f = request.form
        try:
            servicos.editar_usuario(db(), u, g.usuario, f.get("nome", ""), f.get("login", ""),
                                    f.get("email", ""), f.get("setor", ""), f.get("atende") == "1",
                                    f.get("papel", ""), f.getlist("telas"))
        except servicos.ErroValidacao as e:
            db().rollback()
            flash(str(e), "erro")
            return render_template("admin/usuario.html", conta=u, form=f, telas=f.getlist("telas"))
        flash(f"Dados de {u.nome} salvos.", "ok")
        return redirect(url_for("admin.usuarios", _anchor=f"u{u.id}"))
    form = {"nome": u.nome, "login": u.login, "email": u.email or "", "setor": u.setor,
            "papel": u.papel, "atende": "1" if u.atende else ""}
    return render_template("admin/usuario.html", conta=u, form=form, telas=(u.telas or "").split(","))


@bp.route("/usuarios/<int:usuario_id>/ativo", methods=["POST"])
@admin_obrigatorio
def usuario_ativo(usuario_id: int):
    u = _alvo(usuario_id)
    ativar = request.form.get("ativo") == "1"
    try:
        servicos.definir_ativo(db(), u, ativar)
        flash(f"Conta de {u.nome} {'reativada' if ativar else 'desativada'}.", "ok")
    except servicos.ErroValidacao as e:
        flash(str(e), "erro")
    return redirect(url_for("admin.usuario_editar", usuario_id=u.id))


@bp.route("/usuarios/<int:usuario_id>/apagar", methods=["POST"])
@admin_obrigatorio
def usuario_apagar(usuario_id: int):
    u = _alvo(usuario_id)
    nome = u.nome
    try:
        servicos.apagar_usuario(db(), u, g.usuario)
    except servicos.ErroValidacao as e:
        flash(str(e), "erro")
        return redirect(url_for("admin.usuario_editar", usuario_id=u.id))
    flash(f"Conta de {nome} apagada.", "ok")
    return redirect(url_for("admin.usuarios"))


@bp.route("/usuarios/<int:usuario_id>/senha", methods=["POST"])
@admin_obrigatorio
def usuario_senha(usuario_id: int):
    """Libera uma nova senha: a atual deixa de valer e a pessoa cria outra no próximo acesso."""
    u = _alvo(usuario_id)
    if u.id == g.usuario.id:
        flash("Para trocar a sua senha, use Minha conta.", "erro")
        return redirect(url_for("admin.usuario_editar", usuario_id=u.id))
    servicos.liberar_nova_senha(db(), u)
    avisada = notificacoes.senha_liberada(u)
    flash(f"Nova senha liberada para {u.nome}. No próximo acesso, a pessoa digita só o usuário "
          f"“{u.login}” e clica em Entrar para criar a senha (prazo de 7 dias). "
          + (f"Enviamos o passo a passo para {u.email}." if avisada
             else "A pessoa não tem e-mail cadastrado (ou o e-mail do sistema está desligado): avise-a por outro meio."),
          "ok")
    return redirect(url_for("admin.usuario_editar", usuario_id=u.id))


# ─── RELATÓRIO ──────────────────────────────────────────────────────────────

def _periodo() -> tuple[date, date] | None:
    try:
        ini = datetime.strptime(request.args.get("de", ""), "%Y-%m-%d").date()
        fim = datetime.strptime(request.args.get("ate", ""), "%Y-%m-%d").date()
    except ValueError:
        flash("Informe as datas inicial e final.", "erro")
        return None
    if fim < ini:
        flash("A data final não pode ser anterior à data inicial.", "erro")
        return None
    return ini, fim


@bp.route("/relatorio")
@login_obrigatorio
def relatorio():
    """Tela de gerar o relatório. Vindo dos indicadores, já traz o período e o setor de lá."""
    hoje = date.today()
    def data(campo: str, padrao: date) -> str:
        try:
            return date.fromisoformat(request.args.get(campo, "")).isoformat()
        except ValueError:
            return padrao.isoformat()
    return render_template("admin/relatorio.html", setor=_setor_do_filtro(),
                           setores=list(servicos.atendentes_por_setor(db())),
                           de=data("de", hoje - timedelta(days=30)), ate=data("ate", hoje))


@bp.route("/relatorio/<formato>")
@login_obrigatorio
def relatorio_arquivo(formato: str):
    if formato not in ("excel", "pdf"):
        abort(404)
    periodo = _periodo()
    setor = _setor_do_filtro()
    if periodo is None:
        return redirect(url_for("admin.relatorio", setor=setor or ""))

    ini, fim = periodo
    chamados = servicos.chamados_por_periodo(db(), ini, fim, g.usuario, setor)
    if not chamados:
        flash("Nenhum chamado encontrado para o período informado.", "erro")
        return redirect(url_for("admin.relatorio", de=ini.isoformat(), ate=fim.isoformat(),
                                setor=setor or ""))

    nome = f"Chamados_{ini:%Y%m%d}_{fim:%Y%m%d}"
    if formato == "excel":
        return send_file(exportacao.gerar_excel(chamados), as_attachment=True,
                         download_name=nome + ".xlsx",
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    inicio_dt = datetime.combine(ini, datetime.min.time())
    d = servicos.indicadores(db(), inicio_dt, inicio_dt + timedelta(days=(fim - ini).days + 1), g.usuario, setor)
    escopo = (f"Setor {setor}" if setor else "Todos os setores") if g.usuario.is_admin else (
        f"Setor {g.usuario.setor}" if g.usuario.ve_setor else "Chamados que você abriu")
    return send_file(exportacao.gerar_pdf(chamados, ini, fim, d, escopo), as_attachment=True,
                     download_name=nome + ".pdf", mimetype="application/pdf")


# ─── METAS DE SLA ───────────────────────────────────────────────────────────

@bp.route("/sla", methods=["GET", "POST"])
@admin_obrigatorio
def metas_sla():
    atuais = sla.metas(db())
    valores = {}
    if request.method == "POST":
        try:
            for i, chave in enumerate(sla.METAS_PADRAO):
                valores[chave] = (sla.ler_horas(request.form.get(f"at{i}", "")),
                                  sla.ler_horas(request.form.get(f"sol{i}", "")))
            sla.salvar_metas(db(), valores)
        except ValueError as e:
            db().rollback()
            flash(str(e), "erro")
        else:
            flash("Metas de SLA salvas. Valem para os chamados abertos daqui em diante "
                  "e para os que mudarem de categoria ou prioridade.", "ok")
            return redirect(url_for("admin.metas_sla"))

    def horas(minutos):
        return "" if not minutos else f"{minutos / 60:g}".replace(".", ",")
    linhas = [(i, cat, prio, horas(at), horas(sol), sla.texto_meta(at), sla.texto_meta(sol))
              for i, ((cat, prio), (at, sol)) in enumerate(atuais.items())]
    return render_template("admin/sla.html", linhas=linhas, form=request.form)
