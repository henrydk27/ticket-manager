"""Testes das rotas, rodando num banco SQLite em memória.

    python -m pytest tests
"""

import io
import os
import re

import pytest
from sqlalchemy import func, select

from app import servicos
from app.modelos import Anexo, Chamado, Comentario, Usuario
from tests.conftest import csrf, entrar


def chamado(s, titulo) -> Chamado:
    s.expire_all()
    return s.scalar(select(Chamado).where(Chamado.titulo == titulo))


def usuario(s, login) -> Usuario:
    s.expire_all()
    return s.scalar(select(Usuario).where(Usuario.login == login))


def abrir(client, s, titulo, setor="T.I", para="carlos", **extra):
    """Abre um chamado pelo formulário e devolve a resposta."""
    dados = {"csrf": csrf(client, "/chamados/novo"), "setor_destino": setor,
             "responsavel": usuario(s, para).id if para else "",
             "titulo": titulo, "descricao": "Detalhes", "prioridade": "Baixa", "categoria": "Incidente"}
    dados.update(extra)
    return client.post("/chamados/novo", content_type="multipart/form-data", data=dados)


def sair(client):
    client.post("/logout", data={"csrf": csrf(client, "/conta/")})


def salvar_usuarios(client, s, linhas: dict):
    """Salva pela tela de edição de cada conta: {login: (setor, atende, papel)}."""
    r = None
    for login, (setor, atende, papel) in linhas.items():
        u = usuario(s, login)
        dados = {"csrf": csrf(client, f"/usuarios/{u.id}/editar"), "nome": u.nome, "login": u.login,
                 "email": u.email or "", "setor": setor, "papel": papel}
        if atende:
            dados["atende"] = "1"
        r = client.post(f"/usuarios/{u.id}/editar", data=dados, follow_redirects=True)
    return r


def salvar_usuario(client, s, login, setor, atende, papel="usuario"):
    return salvar_usuarios(client, s, {login: (setor, atende, papel)})


# ─── cadastro e login ───────────────────────────────────────────────────────

def cadastrar(client, **campos):
    dados = {"nome": "Maria Teste", "login": "maria", "email": "maria@empresa.com.br", "setor": "RH",
             "senha": "senha123", "confirmar": "senha123"}
    dados.update(campos)
    return client.post("/cadastro", data=dict(dados, csrf=csrf(client, "/cadastro")))


def test_primeira_conta_vira_admin_e_as_outras_usuario(client, s):
    r = cadastrar(client)
    assert r.status_code == 302
    assert usuario(s, "maria").is_admin
    sair(client)
    cadastrar(client, login="joao", nome="João")
    joao = usuario(s, "joao")
    assert joao.papel == "usuario" and not joao.atende   # ninguém atende sem o admin marcar


def test_cadastro_valida(client, contas):
    assert "já está em uso" in cadastrar(client, login="ana").get_data(as_text=True)
    assert "não conferem" in cadastrar(client, confirmar="outra123").get_data(as_text=True)
    assert "8 caracteres" in cadastrar(client, senha="abc1", confirmar="abc1").get_data(as_text=True)
    assert "letras e números" in cadastrar(client, senha="somenteletras", confirmar="somenteletras").get_data(as_text=True)
    assert "Usuário: de 3 a 50" in cadastrar(client, login="a b").get_data(as_text=True)


def test_login_normaliza_maiusculas_e_senha_fica_em_hash(client, s, contas):
    assert usuario(s, "ana").senha_hash != "ana12345"
    r = entrar(client, "ANA", "ana12345")
    assert r.status_code == 302


def test_exige_login(client):
    r = client.get("/chamados")
    assert r.status_code == 302 and "/login" in r.location


def test_login_invalido_e_bloqueio(client, contas):
    assert "inválidos" in entrar(client, "ana", "errada").get_data(as_text=True)
    for _ in range(4):
        entrar(client, "ana", "errada")
    assert "Muitas tentativas" in entrar(client, "ana", "ana12345").get_data(as_text=True)


def test_sem_csrf_recusado(client, contas):
    assert client.post("/login", data={"login": "ana", "senha": "ana12345"}).status_code == 400


def test_redirect_externo_bloqueado(client, contas):
    r = client.post("/login", data={"login": "admin", "senha": "admin123", "csrf": csrf(client),
                                    "proximo": "//site-malicioso.com"})
    assert r.location.endswith("/chamados")


def test_conta_desativada_perde_acesso_na_hora(client, s, contas):
    entrar(client, "ana", "ana12345")
    assert client.get("/chamados").status_code == 200
    u = usuario(s, "ana")
    u.ativo = False
    s.commit()
    assert client.get("/chamados").status_code == 302


def test_usuario_nao_muda_o_proprio_setor(client, s, contas):
    entrar(client, "ana", "ana12345")
    client.post("/conta/", data={"csrf": csrf(client, "/conta/"), "nome": "Ana S.",
                                 "email": "ana@empresa.com.br", "setor": "RH"})
    ana = usuario(s, "ana")
    assert ana.nome == "Ana S." and ana.setor == "Fiscal"


# ─── administração de contas ────────────────────────────────────────────────

def test_admin_define_setor_atende_e_perfil(client, s, contas):
    entrar(client, "admin", "admin123")
    salvar_usuario(client, s, "bruno", "Manutenção", True)
    bruno = usuario(s, "bruno")
    assert bruno.setor == "Manutenção" and bruno.atende and not bruno.is_admin
    salvar_usuario(client, s, "bruno", "Manutenção", True, papel="admin")
    assert usuario(s, "bruno").is_admin


def test_nao_remove_ultimo_admin(s, contas):
    with pytest.raises(servicos.ErroValidacao):
        servicos.atualizar_usuario(s, usuario(s, "admin"), "T.I", True, "usuario")
    with pytest.raises(servicos.ErroValidacao):
        servicos.definir_ativo(s, usuario(s, "admin"), False)


def test_tirar_atendimento_ou_desativar_libera_chamados(s, contas):
    servicos.atualizar_usuario(s, usuario(s, "carlos"), "T.I", False, "usuario")
    assert chamado(s, "Sem acesso à pasta da rede").responsavel_id is None
    assert chamado(s, "Trocar teclado").responsavel.login == "carlos"   # fechado: histórico fica
    servicos.definir_ativo(s, usuario(s, "marta"), False)
    assert chamado(s, "Tomada queimada na recepção").responsavel_id is None


# Telas que dependem do cadastro (o resto é de todos, menos Usuários, que é do administrador)
TELAS_LIBERAVEIS = {"documentos": "/documentos/", "preventivas": "/preventivas/", "diagramas": "/diagramas/",
                    "inventario": "/inventario/"}
TELAS_DE_TODOS = ("/chamados", "/indicadores", "/relatorio")


def test_telas_de_todos_e_liberadas_no_cadastro(client, s, contas):
    """Chamados, Indicadores e Relatório são de todos; as outras dependem do que foi marcado no cadastro,
    não do perfil nem de "Atende chamados"."""
    for login, senha in (("ana", "ana12345"), ("marta", "marta123")):
        entrar(client, login, senha)
        for url in TELAS_DE_TODOS:
            assert client.get(url).status_code == 200, (login, url)
        for url in (*TELAS_LIBERAVEIS.values(), "/usuarios", "/tarefas/"):
            assert client.get(url).status_code == 403, (login, url)       # bloqueado mesmo digitando
        menu = client.get("/chamados").get_data(as_text=True)
        assert ">Indicadores<" in menu and ">Relatório<" not in menu and ">Documentos<" not in menu
        ind = client.get("/indicadores").get_data(as_text=True)
        assert ">Relatório</a>" in ind and "/relatorio?de=" in ind                  # botão nos indicadores
        sair(client)

    # supervisor sem telas marcadas: perfil não libera tela
    marta = usuario(s, "marta")
    servicos.atualizar_usuario(s, marta, "Manutenção", False, "supervisor", [])
    entrar(client, "marta", "marta123")
    assert client.get("/documentos/").status_code == 403
    sair(client)

    # cada tela liberada sozinha
    for tela, url in TELAS_LIBERAVEIS.items():
        servicos.atualizar_usuario(s, usuario(s, "ana"), "Fiscal", False, "usuario", [tela])
        entrar(client, "ana", "ana12345")
        assert client.get(url).status_code == 200, tela
        outras = [u for t2, u in TELAS_LIBERAVEIS.items() if t2 != tela]
        assert all(client.get(u).status_code == 403 for u in outras), tela
        menu = client.get("/chamados").get_data(as_text=True)
        assert f">{TELAS_NOMES[tela]}<" in menu
        sair(client)

    entrar(client, "admin", "admin123")
    for url in (*TELAS_DE_TODOS, *TELAS_LIBERAVEIS.values(), "/usuarios"):
        assert client.get(url).status_code == 200, ("admin", url)


def test_cadastro_marca_as_telas(client, s, contas):
    entrar(client, "admin", "admin123")
    ana = usuario(s, "ana")
    ana_id = ana.id
    html = client.get(f"/usuarios/{ana_id}/editar").get_data(as_text=True)
    assert "Telas que pode acessar" in html and 'name="telas" value="inventario"' in html
    dados = {"csrf": csrf(client, "/usuarios"), "nome": ana.nome, "login": "ana", "email": ana.email,
             "setor": "Fiscal", "papel": "usuario", "telas": ["inventario", "documentos", "invalida"]}
    client.post(f"/usuarios/{ana_id}/editar", data=dados)
    assert usuario(s, "ana").telas == "documentos,inventario"
    lista = client.get("/usuarios").get_data(as_text=True)
    assert "Documentos, Inventário" in lista and "Todas" in lista               # coluna Telas
    html = client.get(f"/usuarios/{ana_id}/editar").get_data(as_text=True)
    import re
    assert re.search(r'value="documentos"[^>]*checked', html) and not re.search(r'value="diagramas"[^>]*checked', html)

    # virou administrador: vê tudo; a seleção fica guardada se voltar a ser usuário
    client.post(f"/usuarios/{ana_id}/editar", data={**dados, "papel": "admin", "telas": []})
    ana = usuario(s, "ana")
    assert ana.is_admin and ana.telas == "documentos,inventario" and ana.pode("preventivas")

    # conta nova começa só com as telas de todos, a não ser que marque
    client.post("/usuarios/novo", data={"csrf": csrf(client, "/usuarios"), "nome": "Paulo Novo", "login": "paulo",
                                        "email": "", "setor": "Vendas", "papel": "usuario"})
    assert usuario(s, "paulo").telas == "" and usuario(s, "paulo").telas_liberadas == []
    client.post("/usuarios/novo", data={"csrf": csrf(client, "/usuarios"), "nome": "Paula Nova", "login": "paula",
                                        "email": "", "setor": "Vendas", "papel": "usuario", "telas": ["diagramas"]})
    assert usuario(s, "paula").telas_liberadas == ["diagramas"]


def test_tarefas_e_classificacao_seguem_a_equipe_da_ti(s, contas):
    """Liberar Preventivas a alguém de fora da T.I não o põe na equipe das Tarefas nem deixa reclassificar."""
    from app import tarefas
    servicos.atualizar_usuario(s, usuario(s, "ana"), "Fiscal", False, "usuario", ["preventivas"])
    ana = usuario(s, "ana")
    assert ana.ve_preventivas and not ana.classifica_chamados
    equipe = {u.login for u in tarefas.equipe_ti(s)}
    assert equipe == {"admin", "carlos"}
    # e quem atende a T.I sem a tela continua na equipe, mas sem o menu
    servicos.atualizar_usuario(s, usuario(s, "carlos"), "T.I", True, "usuario", [])
    carlos = usuario(s, "carlos")
    assert carlos.classifica_chamados and not carlos.ve_preventivas
    assert "carlos" in {u.login for u in tarefas.equipe_ti(s)}


def test_relatorio_de_usuario_comum_so_traz_os_dele(client, s, contas):
    entrar(client, "ana", "ana12345")
    html = client.get("/relatorio").get_data(as_text=True)
    assert "Somente os chamados que você abriu" in html
    from datetime import date, timedelta
    r = client.get(f"/relatorio/excel?de={(date.today() - timedelta(days=60)).isoformat()}&ate={date.today().isoformat()}")
    assert r.status_code == 200
    from io import BytesIO
    from openpyxl import load_workbook
    ws = load_workbook(BytesIO(r.data)).active
    textos = " ".join(str(c.value) for row in ws.iter_rows() for c in row if c.value)
    assert "Impressora do fiscal" in textos and "Sem acesso à pasta da rede" not in textos   # o do Bruno não


TELAS_NOMES = {"documentos": "Documentos", "preventivas": "Preventivas", "diagramas": "Diagramas",
               "inventario": "Inventário"}


def test_supervisor_ve_os_chamados_do_setor_sem_atender(client, s, contas):
    servicos.atualizar_usuario(s, usuario(s, "carlos"), "T.I", False, "supervisor")
    entrar(client, "carlos", "carlos123")
    html = client.get("/chamados").get_data(as_text=True)
    assert "Impressora do fiscal não imprime" in html and "Dúvida sobre saldo de férias" not in html
    c = chamado(s, "Impressora do fiscal não imprime")
    assert client.get(f"/chamados/{c.id}").status_code == 200
    # ver não é atender: sem "Atende chamados" não muda status nem some na lista de funcionários
    token = csrf(client, f"/chamados/{c.id}")
    assert client.post(f"/chamados/{c.id}/status", data={"csrf": token, "status": "Fechado"}).status_code == 403


# ─── abrir chamado: setor e funcionário ─────────────────────────────────────

def test_novo_chamado_lista_so_quem_atende(client, contas):
    entrar(client, "ana", "ana12345")
    html = client.get("/chamados/novo").get_data(as_text=True)
    assert "Carlos Técnico" in html and "Marta Manutenção" in html and "Rita Recursos Humanos" in html
    assert "Bruno Lima" not in html                   # não atende chamados
    assert '<option >Fiscal</option>' not in html      # setor sem ninguém atendendo não aparece


def test_funcionario_obrigatorio_e_do_setor_certo(client, s, contas):
    entrar(client, "ana", "ana12345")
    assert "Escolha um funcionário do setor T.I" in abrir(client, s, "Sem pessoa", para=None).get_data(as_text=True)
    r = abrir(client, s, "Pessoa errada", setor="T.I", para="marta")   # marta é da Manutenção
    assert "Escolha um funcionário do setor T.I" in r.get_data(as_text=True)
    r = abrir(client, s, "Não atende", setor="Vendas", para="bruno")   # bruno não atende
    assert "Escolha um funcionário do setor Vendas" in r.get_data(as_text=True)
    assert chamado(s, "Pessoa errada") is None


def test_abrir_chamado_para_outro_setor(client, s, contas):
    entrar(client, "ana", "ana12345")
    assert abrir(client, s, "Cadeira quebrada", setor="Manutenção", para="marta").status_code == 302
    c = chamado(s, "Cadeira quebrada")
    assert c.setor_destino == "Manutenção" and c.responsavel.login == "marta"
    assert c.setor == "Fiscal"                         # setor de quem pediu vem do cadastro


# ─── visibilidade ───────────────────────────────────────────────────────────

def test_usuario_ve_so_os_proprios(client, s, contas):
    entrar(client, "ana", "ana12345")
    html = client.get("/chamados").get_data(as_text=True)
    assert "Impressora do fiscal" in html and "Tomada queimada" in html   # dela, em setores diferentes
    assert "Trocar teclado" not in html
    assert client.get(f"/chamados/{chamado(s, 'Trocar teclado').id}").status_code == 403


def test_todos_que_atendem_o_setor_veem_o_chamado(client, s, contas):
    entrar(client, "admin", "admin123")               # admin também atende T.I
    salvar_usuario(client, s, "admin", "T.I", True, papel="admin")
    sair(client)
    entrar(client, "carlos", "carlos123")
    c = chamado(s, "Erro ao emitir nota fiscal")      # responsável é o admin
    assert client.get(f"/chamados/{c.id}").status_code == 200           # carlos, colega do setor, vê
    client.post(f"/chamados/{c.id}/assumir", data={"csrf": csrf(client, "/chamados")})
    assert chamado(s, "Erro ao emitir nota fiscal").responsavel.login == "carlos"


def test_quem_atende_ve_so_o_proprio_setor(client, s, contas):
    entrar(client, "marta", "marta123")               # Manutenção
    html = client.get("/chamados").get_data(as_text=True)
    assert "Ar-condicionado da sala" in html and "Tomada queimada" in html
    assert "Impressora do fiscal" not in html and "Dúvida sobre saldo" not in html
    c = chamado(s, "Impressora do fiscal não imprime")
    assert client.get(f"/chamados/{c.id}").status_code == 403
    r = client.post(f"/chamados/{c.id}/status", data={"csrf": csrf(client, "/chamados"), "status": "Fechado"})
    assert r.status_code == 403 and chamado(s, "Impressora do fiscal não imprime").status == "Aberto"


def test_admin_ve_todos(client, contas):
    entrar(client, "admin", "admin123")
    html = client.get("/chamados").get_data(as_text=True)
    assert "Impressora do fiscal" in html and "Tomada queimada" in html and "Dúvida sobre saldo" in html
    html = client.get("/chamados?setor=RH").get_data(as_text=True)
    assert "Dúvida sobre saldo" in html and "Impressora do fiscal" not in html


def test_quem_atende_e_pede_para_outro_setor_ve_como_solicitante(client, s, contas):
    entrar(client, "marta", "marta123")
    abrir(client, s, "Computador da manutenção travando", setor="T.I", para="carlos")
    c = chamado(s, "Computador da manutenção travando")
    assert client.get(f"/chamados/{c.id}").status_code == 200           # vê: é dela
    r = client.post(f"/chamados/{c.id}/assumir", data={"csrf": csrf(client, "/chamados")})
    assert r.status_code == 403                                         # mas não atende T.I


def test_visoes_e_busca(client, contas):
    entrar(client, "carlos", "carlos123")
    html = client.get("/chamados?visao=atribuidos&status=abertos").get_data(as_text=True)
    assert "Sem acesso à pasta" in html and "Erro ao emitir nota" not in html
    html = client.get("/chamados?visao=setor").get_data(as_text=True)
    assert "Erro ao emitir nota" in html and "Tomada queimada" not in html
    html = client.get("/chamados?visao=meus").get_data(as_text=True)
    assert "Nenhum chamado com esses filtros" in html                  # carlos não abriu nenhum
    html = client.get("/chamados?q=NOTA").get_data(as_text=True)
    assert "Erro ao emitir nota" in html and "Impressora" not in html
    html = client.get("/chamados?q=%25").get_data(as_text=True)        # "%" não casa com tudo
    assert "Nenhum chamado com esses filtros" in html
    for coluna in ("titulo", "para", "status", "abertura", "responsavel", "prioridade"):
        for direcao in ("asc", "desc"):
            assert client.get(f"/chamados?ordenar={coluna}&direcao={direcao}").status_code == 200


# ─── atendimento ────────────────────────────────────────────────────────────

def test_fluxo_completo(client, s, app, contas):
    entrar(client, "ana", "ana12345")
    r = abrir(client, s, "Mouse quebrado", anexos=(io.BytesIO(b"\x89PNG foto"), "foto.png"))
    assert r.status_code == 302
    c = chamado(s, "Mouse quebrado")
    assert c.status == "Aberto" and c.solicitante.login == "ana" and c.responsavel.login == "carlos"
    anexo = c.anexos[0]
    assert os.path.exists(os.path.join(app.config["ANEXOS_PASTA"], anexo.arquivo))
    assert client.get(f"/anexos/{anexo.id}").data == b"\x89PNG foto"

    token = csrf(client, "/chamados")
    client.post(f"/chamados/{c.id}/comentar", content_type="multipart/form-data",
                data={"csrf": token, "texto": "Urgente!", "anexos": (io.BytesIO(b"log"), "erro.log")})
    c = chamado(s, "Mouse quebrado")
    assert c.comentarios[-1].texto == "Urgente!" and c.comentarios[-1].anexos[0].nome == "erro.log"
    assert client.post(f"/chamados/{c.id}/status", data={"csrf": token, "status": "Fechado"}).status_code == 403

    # carlos atende e fecha
    sair(client)
    entrar(client, "carlos", "carlos123")
    token = csrf(client, f"/chamados/{c.id}")
    client.post(f"/chamados/{c.id}/status", data={"csrf": token, "status": "Em andamento"})
    client.post(f"/chamados/{c.id}/status", data={"csrf": token, "status": "Fechado"})
    c = chamado(s, "Mouse quebrado")
    assert c.fechado_em is not None
    assert [m.texto for m in c.comentarios if m.evento] == [
        'Status alterado de "Aberto" para "Em andamento".',
        'Status alterado de "Em andamento" para "Fechado".',
    ]

    # outro usuário não baixa o anexo nem avalia
    sair(client)
    entrar(client, "bruno", "bruno123")
    assert client.get(f"/anexos/{anexo.id}").status_code == 403
    client.post(f"/chamados/{c.id}/avaliar", data={"csrf": csrf(client, "/chamados"), "avaliacao": "Bom"})
    assert chamado(s, "Mouse quebrado").avaliacao is None

    # a dona avalia
    sair(client)
    entrar(client, "ana", "ana12345")
    client.post(f"/chamados/{c.id}/avaliar", data={"csrf": csrf(client, "/avaliacoes"), "avaliacao": "Bom"})
    assert chamado(s, "Mouse quebrado").avaliacao == "Bom"


def test_encaminhar_para_outro_setor(client, s, contas):
    entrar(client, "carlos", "carlos123")
    c = chamado(s, "Sem acesso à pasta da rede")                  # T.I, com carlos
    r = client.post(f"/chamados/{c.id}/encaminhar",
                    data={"csrf": csrf(client, "/chamados"), "setor_destino": "Manutenção",
                          "responsavel": usuario(s, "marta").id})
    assert r.location.endswith("/chamados")                      # carlos não atende Manutenção: volta à lista
    c = chamado(s, "Sem acesso à pasta da rede")
    assert c.setor_destino == "Manutenção" and c.responsavel.login == "marta"
    assert "Encaminhado de T.I para Manutenção (Marta Manutenção)." in [m.texto for m in c.comentarios]
    assert client.get(f"/chamados/{c.id}").status_code == 403    # e deixa de ver
    sair(client)
    entrar(client, "marta", "marta123")
    assert client.get(f"/chamados/{c.id}").status_code == 200


def test_encaminhar_exige_funcionario_do_setor(client, s, contas):
    entrar(client, "carlos", "carlos123")
    c = chamado(s, "Impressora do fiscal não imprime")
    for setor, pessoa in (("Manutenção", "carlos"), ("T.I", "bruno"), ("T.I", "marta")):
        html = client.post(f"/chamados/{c.id}/encaminhar", follow_redirects=True,
                           data={"csrf": csrf(client, "/chamados"), "setor_destino": setor,
                                 "responsavel": usuario(s, pessoa).id}).get_data(as_text=True)
        assert f"Escolha um funcionário do setor {setor}" in html
    c = chamado(s, "Impressora do fiscal não imprime")
    assert c.setor_destino == "T.I" and c.responsavel.login == "carlos"


def test_reabrir_limpa_fechamento_e_avaliacao(client, s, contas):
    entrar(client, "carlos", "carlos123")
    c = chamado(s, "E-mail não sincroniza no celular")
    assert c.avaliacao == "Bom"
    client.post(f"/chamados/{c.id}/status", data={"csrf": csrf(client, "/chamados"), "status": "Em andamento"})
    c = chamado(s, "E-mail não sincroniza no celular")
    assert c.fechado_em is None and c.avaliacao is None


def test_so_admin_apaga(client, s, app, contas):
    entrar(client, "ana", "ana12345")
    abrir(client, s, "Apagar-me", anexos=(io.BytesIO(b"abc"), "a.txt"))
    c = chamado(s, "Apagar-me")
    arquivo = os.path.join(app.config["ANEXOS_PASTA"], c.anexos[0].arquivo)
    cid = c.id
    sair(client)

    entrar(client, "carlos", "carlos123")                      # atende o setor: não apaga
    assert client.post(f"/chamados/{cid}/apagar", data={"csrf": csrf(client, "/chamados")}).status_code == 403
    sair(client)

    entrar(client, "admin", "admin123")
    client.post(f"/chamados/{cid}/apagar", data={"csrf": csrf(client, "/chamados")})
    s.expire_all()
    assert s.get(Chamado, cid) is None
    assert not s.scalars(select(Comentario).where(Comentario.chamado_id == cid)).all()
    assert not s.scalars(select(Anexo).where(Anexo.chamado_id == cid)).all()
    assert not os.path.exists(arquivo)


# ─── painel e relatório ─────────────────────────────────────────────────────

def test_painel_relatorio_por_setor(client, s, contas):
    servicos.atualizar_usuario(s, usuario(s, "marta"), "Manutenção", True, "supervisor")
    entrar(client, "marta", "marta123")
    assert client.get("/indicadores").status_code == 200
    r = client.get("/relatorio/excel?de=2000-01-01&ate=2100-01-01&setor=T.I")   # setor ignorado: não é admin
    assert r.status_code == 200 and r.data[:2] == b"PK"
    from openpyxl import load_workbook
    ws = load_workbook(io.BytesIO(r.data)).active
    assert {row[2] for row in ws.iter_rows(min_row=2, values_only=True)} == {"Manutenção"}

    sair(client)
    entrar(client, "admin", "admin123")
    for url in ("/indicadores", "/indicadores?dias=365", "/indicadores?setor=T.I", "/usuarios", "/relatorio", "/conta/"):
        assert client.get(url).status_code == 200, url
    r = client.get("/relatorio/pdf?de=2000-01-01&ate=2100-01-01")
    assert r.status_code == 200 and r.data[:4] == b"%PDF"
    assert client.get("/relatorio/pdf?de=2100-01-01&ate=2000-01-01").status_code == 302


# ─── anexos e segurança ─────────────────────────────────────────────────────

def test_anexo_proibido_ou_grande(client, s, contas):
    entrar(client, "ana", "ana12345")
    r = abrir(client, s, "X", anexos=(io.BytesIO(b"MZ"), "virus.exe"))
    assert "não permitido" in r.get_data(as_text=True)
    r = abrir(client, s, "X", anexos=(io.BytesIO(b"0" * (1024 * 1024 + 1)), "grande.txt"))
    assert "limite" in r.get_data(as_text=True)


def test_anexo_nao_exibivel_sempre_baixado(client, s, contas):
    entrar(client, "ana", "ana12345")
    abrir(client, s, "Com xml", anexos=(io.BytesIO(b"<script>alert(1)</script>"), "dados.xml", "text/html"))
    a = chamado(s, "Com xml").anexos[0]
    r = client.get(f"/anexos/{a.id}")
    assert r.headers["Content-Disposition"].startswith("attachment")
    assert r.mimetype == "application/octet-stream"


def test_cabecalhos_seguranca(client):
    r = client.get("/login")
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]
    assert r.headers["X-Frame-Options"] == "DENY"


# ─── avisos por e-mail ──────────────────────────────────────────────────────

def para_quem(emails):
    return [m.para for m in emails]


def test_email_obrigatorio_no_cadastro(client, contas):
    assert "Informe seu e-mail" in cadastrar(client, email="").get_data(as_text=True)
    assert "E-mail inválido" in cadastrar(client, email="nao-e-email").get_data(as_text=True)


def test_conta_sem_email_precisa_cadastrar(client, s, contas):
    ana = usuario(s, "ana")
    ana.email = None
    s.commit()
    entrar(client, "ana", "ana12345")
    r = client.get("/chamados")
    assert r.status_code == 302 and r.location.endswith("/conta/")
    client.post("/conta/", data={"csrf": csrf(client, "/conta/"), "nome": "Ana Souza",
                                 "email": "Ana.Nova@Empresa.com.br"})
    assert usuario(s, "ana").email == "ana.nova@empresa.com.br"
    assert client.get("/chamados").status_code == 200


def test_email_ao_abrir_chamado(client, s, contas, emails):
    entrar(client, "ana", "ana12345")
    abrir(client, s, "Mouse <b>quebrado</b>", setor="T.I", para="carlos", descricao="Não clica\nnada")
    c = chamado(s, "Mouse <b>quebrado</b>")
    assert para_quem(emails) == ["carlos@empresa.com.br"]
    m = emails[0]
    assert m.assunto == f"[Chamado #{c.id}] Novo chamado: Mouse <b>quebrado</b>"
    assert "Ana Souza (Fiscal) abriu um chamado para você." in m.texto
    assert f"/chamados/{c.id}" in m.texto and "Não clica\nnada" in m.texto
    assert "Mouse &lt;b&gt;quebrado&lt;/b&gt;" in m.html and "<b>quebrado</b>" not in m.html


def test_ninguem_recebe_aviso_da_propria_acao(client, s, contas, emails):
    entrar(client, "carlos", "carlos123")          # carlos abre para ele mesmo
    abrir(client, s, "Lembrete meu", setor="T.I", para="carlos")
    assert emails == []


def test_email_de_comentario_vai_para_o_outro_lado(client, s, contas, emails):
    c = chamado(s, "Impressora do fiscal não imprime")   # ana pediu, carlos responsável
    entrar(client, "ana", "ana12345")
    client.post(f"/chamados/{c.id}/comentar", data={"csrf": csrf(client, "/chamados"), "texto": "Alguma novidade?"})
    assert para_quem(emails) == ["carlos@empresa.com.br"]
    assert "Alguma novidade?" in emails[0].texto and "Nova resposta" in emails[0].assunto
    emails.clear()
    sair(client)
    entrar(client, "carlos", "carlos123")
    client.post(f"/chamados/{c.id}/comentar", data={"csrf": csrf(client, "/chamados"), "texto": "Troquei o toner."})
    assert para_quem(emails) == ["ana@empresa.com.br"]


def test_colega_que_comenta_avisa_solicitante_e_responsavel(client, s, contas, emails):
    c = chamado(s, "Erro ao emitir nota fiscal")          # ana pediu, admin responsável
    entrar(client, "carlos", "carlos123")
    client.post(f"/chamados/{c.id}/comentar", data={"csrf": csrf(client, "/chamados"), "texto": "Vou olhar."})
    assert sorted(para_quem(emails)) == ["admin@empresa.com.br", "ana@empresa.com.br"]


def test_email_de_status_e_de_encerramento(client, s, contas, emails):
    c = chamado(s, "Impressora do fiscal não imprime")
    entrar(client, "carlos", "carlos123")
    token = csrf(client, "/chamados")
    client.post(f"/chamados/{c.id}/status", data={"csrf": token, "status": "Aguardando usuário"})
    assert para_quem(emails) == ["ana@empresa.com.br"]
    assert emails[0].assunto.startswith(f"[Chamado #{c.id}] Precisamos da sua resposta")
    emails.clear()
    client.post(f"/chamados/{c.id}/status", data={"csrf": token, "status": "Fechado"})
    assert para_quem(emails) == ["ana@empresa.com.br"]
    assert "Chamado encerrado" in emails[0].assunto
    assert "Avaliar atendimento: " in emails[0].texto and "/avaliacoes" in emails[0].texto


def test_assumir_avisa_solicitante_da_mudanca_de_status(client, s, contas, emails):
    c = chamado(s, "Dúvida sobre saldo de férias")        # bruno pediu, rita responsável, Aberto
    entrar(client, "rita", "rita1234")
    client.post(f"/chamados/{c.id}/assumir", data={"csrf": csrf(client, "/chamados")})
    assert para_quem(emails) == ["bruno@empresa.com.br"]
    assert "Em andamento" in emails[0].assunto


def test_email_ao_encaminhar(client, s, contas, emails):
    c = chamado(s, "Sem acesso à pasta da rede")
    entrar(client, "carlos", "carlos123")
    client.post(f"/chamados/{c.id}/encaminhar", data={"csrf": csrf(client, "/chamados"),
                                                      "setor_destino": "Manutenção",
                                                      "responsavel": usuario(s, "marta").id})
    assert para_quem(emails) == ["marta@empresa.com.br"]
    assert "Carlos Técnico encaminhou este chamado para você (Manutenção)." in emails[0].texto


def test_conta_desativada_nao_recebe_aviso(client, s, contas, emails):
    c = chamado(s, "Impressora do fiscal não imprime")
    ana = usuario(s, "ana")
    ana.ativo = False
    s.commit()
    entrar(client, "carlos", "carlos123")
    client.post(f"/chamados/{c.id}/comentar", data={"csrf": csrf(client, "/chamados"), "texto": "Oi"})
    assert emails == []


def test_link_usa_url_site_configurada(client, s, app, contas, emails):
    app.extensions["email"].url_site = "http://chamados.empresa.local"
    entrar(client, "ana", "ana12345")
    abrir(client, s, "Com link fixo")
    c = chamado(s, "Com link fixo")
    assert f"http://chamados.empresa.local/chamados/{c.id}" in emails[0].texto


def test_config_email_do_ini(tmp_path, monkeypatch):
    from app.config import carregar_config
    ini = tmp_path / "config.ini"
    ini.write_text("[banco]\nurl = sqlite://\n[servidor]\nsecret_key = " + "x" * 40 + "\n"
                   "[email]\nhost = smtp.office365.com\nporta = 587\nseguranca = STARTTLS\n"
                   "usuario = chamados@empresa.com.br\nsenha = a%b\nremetente = chamados@empresa.com.br\n"
                   "url_site = http://chamados.local/\n", encoding="utf-8")
    monkeypatch.setenv("TICKET_MANAGER_CONFIG", str(ini))
    e = carregar_config().email
    assert e.ativo and e.seguranca == "starttls" and e.senha == "a%b" and e.url_site == "http://chamados.local"


def test_mensagem_montada_para_smtp():
    from app.config import ConfigEmail
    from app.correio import Mensagem, _montar
    cfg = ConfigEmail(host="smtp", remetente="chamados@empresa.com.br")
    m = _montar(cfg, Mensagem(para="ana@empresa.com.br", assunto="Título com\nquebra",
                              texto="oi", html="<p>oi</p>"))
    assert m["Subject"] == "Título com quebra"
    assert m["From"] == "Ticket Manager <chamados@empresa.com.br>"
    assert m.get_body(("html",)).get_content().strip() == "<p>oi</p>"


def test_config_email_servidor_interno(tmp_path, monkeypatch):
    import ssl

    from app.config import carregar_config
    from app.correio import _contexto_ssl
    base = "[banco]\nurl = sqlite://\n[servidor]\nsecret_key = " + "x" * 40 + "\n"
    ini = tmp_path / "config.ini"
    monkeypatch.setenv("TICKET_MANAGER_CONFIG", str(ini))

    # relay interno sem senha, porta 25
    ini.write_text(base + "[email]\nhost = mail.empresa.local\nporta = 25\nseguranca = nenhuma\n"
                   "remetente = chamados@empresa.com.br\n", encoding="utf-8")
    e = carregar_config().email
    assert e.ativo and e.porta == 25 and not e.usuario and e.verificar_certificado

    # certificado próprio: arquivo precisa existir
    ini.write_text(base + "[email]\nhost = mail\nremetente = a@b.com\nca_arquivo = /nao/existe.crt\n", encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        carregar_config()

    # verificação desligada
    ini.write_text(base + "[email]\nhost = mail\nremetente = a@b.com\nverificar_certificado = false\n", encoding="utf-8")
    ctx = _contexto_ssl(carregar_config().email)
    assert ctx.verify_mode == ssl.CERT_NONE and not ctx.check_hostname



# ─── ajustes de interface ───────────────────────────────────────────────────

def test_lista_de_usuarios_so_tem_o_botao_editar(client, s, contas):
    entrar(client, "admin", "admin123")
    html = client.get("/usuarios").get_data(as_text=True)
    bruno = usuario(s, "bruno")
    assert f'href="/usuarios/{bruno.id}/editar"' in html
    assert 'name="setor_' not in html and 'name="papel_' not in html                # sem edição na própria lista
    assert "Liberar nova senha</button>" not in html and "Desativar</button>" not in html
    html = client.get(f"/usuarios/{bruno.id}/editar").get_data(as_text=True)
    assert "Liberar nova senha" in html and "Desativar conta" in html and "Apagar usuário" not in html


def test_edicao_nao_muda_o_proprio_perfil(client, s, contas):
    entrar(client, "admin", "admin123")
    salvar_usuarios(client, s, {"admin": ("T.I", True, "usuario")})
    assert usuario(s, "admin").is_admin
    html = client.get(f"/usuarios/{usuario(s, 'admin').id}/editar").get_data(as_text=True)
    assert "Desativar conta" not in html          # a própria conta não tem as ações de senha e conta


def test_apagar_so_usuario_desativado_e_sem_historico(client, s, contas):
    from tests.test_contas import cadastrar_pelo_admin
    entrar(client, "admin", "admin123")
    cadastrar_pelo_admin(client, nome="Cadastro Duplicado", login="duplicado")
    dup = usuario(s, "duplicado")
    token = csrf(client, f"/usuarios/{dup.id}/editar")
    html = client.post(f"/usuarios/{dup.id}/apagar", data={"csrf": token}, follow_redirects=True).get_data(as_text=True)
    assert "Desative a conta antes de apagar" in html and usuario(s, "duplicado") is not None

    client.post(f"/usuarios/{dup.id}/ativo", data={"csrf": token, "ativo": "0"})
    assert "Apagar usuário" in client.get(f"/usuarios/{dup.id}/editar").get_data(as_text=True)
    html = client.post(f"/usuarios/{dup.id}/apagar", data={"csrf": token}, follow_redirects=True).get_data(as_text=True)
    assert "Conta de Cadastro Duplicado apagada." in html and usuario(s, "duplicado") is None

    # quem tem chamados no histórico não é apagado, mesmo desativado
    bruno = usuario(s, "bruno")
    client.post(f"/usuarios/{bruno.id}/ativo", data={"csrf": token, "ativo": "0"})
    html = client.post(f"/usuarios/{bruno.id}/apagar", data={"csrf": token}, follow_redirects=True).get_data(as_text=True)
    assert "tem chamados" in html and usuario(s, "bruno") is not None


def test_tempo_medio_em_dias_horas_e_minutos():
    from app.formatos import duracao
    minuto = 1 / (24 * 60)
    assert duracao(None) == "—"
    assert duracao(0) == "0 min"
    assert duracao(45 * minuto) == "45 min"
    assert duracao(3 / 24 + 20 * minuto) == "3 h 20 min"
    assert duracao(2 / 24) == "2 h"
    assert duracao(2 + 4 / 24 + 10 * minuto) == "2 d 4 h"
    assert duracao(1) == "1 d"


def test_botao_de_tema_e_script_no_cabecalho(client, contas):
    html = client.get("/login").get_data(as_text=True)
    assert "data-alternar-tema" in html and "tema.js" in html
    assert html.index("tema.js") < html.index("style.css")   # aplica o tema antes de desenhar



def test_estaticos_com_versao_para_nao_usar_cache_antigo(client, app):
    import os
    html = client.get("/login").get_data(as_text=True)
    for arquivo in ("style.css", "app.js", "tema.js", "logo.png"):
        mtime = int(os.stat(os.path.join(app.static_folder, arquivo)).st_mtime)
        assert f"/static/{arquivo}?v={mtime}" in html, arquivo
    assert client.get(f"/static/style.css?v=123").status_code == 200   # a versão não atrapalha o arquivo



def test_icone_do_site(client):
    html = client.get("/login").get_data(as_text=True)
    assert "/static/favicon.ico?v=" in html and "/static/icone-180.png?v=" in html
    r = client.get("/favicon.ico")
    assert r.status_code == 200 and r.data[:4] == b"\x00\x00\x01\x00"   # arquivo .ico de verdade



def test_logo_embutido_no_email():
    from app.config import ConfigEmail
    from app.correio import CID_MARCA, Mensagem, _montar
    cfg = ConfigEmail(host="smtp", remetente="chamados@empresa.com.br")
    m = _montar(cfg, Mensagem(para="ana@empresa.com.br", assunto="Teste", texto="oi",
                              html=f'<img src="cid:{CID_MARCA}"><p>oi</p>'))
    tipos = [p.get_content_type() for p in m.walk()]
    assert tipos == ["multipart/alternative", "text/plain", "multipart/related", "text/html", "image/png"]
    imagem = [p for p in m.walk() if p.get_content_type() == "image/png"][0]
    assert imagem["Content-ID"] == f"<{CID_MARCA}>" and imagem.get_payload(decode=True)[:4] == b"\x89PNG"


def test_aviso_usa_logo_embutido(client, s, contas, emails):
    from app.correio import CID_MARCA
    entrar(client, "ana", "ana12345")
    abrir(client, s, "Com logo")
    assert f'src="cid:{CID_MARCA}"' in emails[0].html
    assert "/static/marca.png" in client.get("/chamados").get_data(as_text=True)   # cabeçalho do sistema



def test_cores_css_gerado_de_temas_py():
    from app import temas
    with open(temas.CAMINHO_CSS, encoding="utf-8") as f:
        assert f.read() == temas.gerar_css(), "rode: python -m app.temas"


def test_todas_as_cores_e_intensidades_com_contraste_legivel():
    from app import temas
    for cor in temas.CORES:
        for n in temas.INTENSIDADES:
            for escuro in (False, True):
                assert temas.verificar(cor, n, escuro) == [], (cor, n, escuro)
    for escuro in (False, True):                       # Padrão sobre os fundos do style.css
        v = temas.variaveis_padrao(escuro)
        assert temas.contraste(v["primaria"], v["sobre-primaria"]) >= 4.5
        assert temas.contraste(v["primaria"], "#1b1e22" if escuro else "#ffffff") >= 4.5


def test_intensidade_muda_o_fundo_da_tela():
    from app import temas
    suave, intensa = temas.variaveis("verde", 1, False), temas.variaveis("verde", 5, False)
    assert suave["fundo"] != intensa["fundo"] and suave["borda"] != intensa["borda"]
    css = temas.gerar_css()
    assert ':root[data-cor="verde"][data-intensidade="5"][data-theme="dark"]' in css
    assert css.count("--fundo:") == len(temas.CORES) * len(temas.INTENSIDADES) * 3


def test_seletor_de_cor_na_pagina(client):
    from app import temas
    html = client.get("/login").get_data(as_text=True)
    assert "cores.css?v=" in html and "data-abrir-paleta" in html and "data-intensidade-cor" in html
    for chave, *_ in temas.opcoes():
        assert f'data-cor="{chave}"' in html


# ─── tempo em horário de expediente ─────────────────────────────────────────

def test_segundos_expediente():
    from datetime import datetime as dt
    h = lambda inicio, fim: servicos.segundos_expediente(inicio, fim) / 3600
    # segunda 2026-10-12
    assert h(dt(2026, 10, 12, 9), dt(2026, 10, 12, 11, 30)) == 2.5          # dentro do expediente
    assert h(dt(2026, 10, 12, 17), dt(2026, 10, 13, 8)) == 2                # 17h-18h + 7h-8h (noite não conta)
    assert h(dt(2026, 10, 12, 5), dt(2026, 10, 12, 20)) == 11               # antes e depois não contam
    assert h(dt(2026, 10, 16, 17), dt(2026, 10, 19, 8)) == 2                # sexta 17h → segunda 8h: fim de semana não conta
    assert h(dt(2026, 10, 17, 10), dt(2026, 10, 18, 15)) == 0               # aberto e fechado no fim de semana
    assert h(dt(2026, 10, 12, 7), dt(2026, 10, 16, 18)) == 55               # semana inteira: 5 × 11 h
    assert h(dt(2026, 10, 12, 10), dt(2026, 10, 12, 9)) == 0


def test_painel_tempo_medio_em_expediente(client, s, contas):
    from datetime import datetime as dt
    c = chamado(s, "Trocar teclado")
    c.aberto_em, c.fechado_em = dt(2026, 10, 16, 17), dt(2026, 10, 19, 8)    # sexta 17h → segunda 8h
    for outro in s.scalars(select(Chamado).where(Chamado.status == "Fechado", Chamado.id != c.id)):
        outro.fechado_em = dt(2000, 1, 1)                                      # fora do período
    s.commit()
    d = servicos.painel(s, 365, usuario(s, "admin"))
    assert d["resumo"]["fechados"] == 1 and d["resumo"]["tempo_medio"] == 2
    entrar(client, "admin", "admin123")
    html = client.get("/indicadores?dias=365").get_data(as_text=True)
    assert "em horário de expediente" in html


def test_painel_do_usuario_comum_mostra_os_chamados_que_ele_abriu(s, contas):
    ana = usuario(s, "ana")
    abertos_ana = s.scalar(select(func.count(Chamado.id)).where(Chamado.solicitante_id == ana.id,
                                                                Chamado.status != "Fechado"))
    assert servicos.painel(s, 30, ana)["resumo"]["abertos"] == abertos_ana


def test_setor_administracao():
    from app.modelos import SETORES
    assert SETORES[0] == "Administração" and SETORES == sorted(SETORES, key=lambda x: x.lower().replace("á", "a"))


# ─── editar comentário (só admin) ───────────────────────────────────────────

def test_admin_edita_comentario_e_fica_registrado(client, s, contas):
    c = chamado(s, "Impressora do fiscal não imprime")
    m = next(x for x in c.comentarios if not x.evento)
    url = f"/chamados/{c.id}/comentarios/{m.id}/editar"

    entrar(client, "carlos", "carlos123")              # atende o chamado, mas não é admin
    assert "editar-comentario" not in client.get(f"/chamados/{c.id}").get_data(as_text=True)
    assert client.post(url, data={"csrf": csrf(client, f"/chamados/{c.id}"), "texto": "x"}).status_code == 403
    sair(client)

    entrar(client, "admin", "admin123")
    html = client.get(f"/chamados/{c.id}").get_data(as_text=True)
    assert 'class="editar-comentario"' in html
    r = client.post(url, data={"csrf": csrf(client, f"/chamados/{c.id}"), "texto": "  Texto corrigido.  "})
    assert r.location.endswith(f"#m{m.id}")
    s.expire_all()
    m = s.get(Comentario, m.id)
    assert m.texto == "Texto corrigido." and m.editado_por.login == "admin" and m.editado_em
    html = client.get(f"/chamados/{c.id}").get_data(as_text=True)
    assert "editado por Administrador do Sistema" in html

    html = client.post(url, data={"csrf": csrf(client, f"/chamados/{c.id}"), "texto": "   "},
                       follow_redirects=True).get_data(as_text=True)
    assert "não pode ficar vazio" in html and s.get(Comentario, m.id).texto == "Texto corrigido."


def test_registro_automatico_nao_e_editavel(client, s, contas):
    entrar(client, "admin", "admin123")
    c = chamado(s, "Impressora do fiscal não imprime")
    servicos.alterar_status(s, c, "Aguardando usuário", usuario(s, "admin"))   # gera um registro automático
    evento = next(x for x in chamado(s, "Impressora do fiscal não imprime").comentarios if x.evento)
    r = client.post(f"/chamados/{c.id}/comentarios/{evento.id}/editar",
                    data={"csrf": csrf(client, f"/chamados/{c.id}"), "texto": "outro"}, follow_redirects=True)
    assert "não podem ser editados" in r.get_data(as_text=True)
    outro = chamado(s, "Trocar teclado")                 # comentário de outro chamado: 404
    assert client.post(f"/chamados/{outro.id}/comentarios/{evento.id}/editar",
                       data={"csrf": csrf(client, f"/chamados/{c.id}"), "texto": "x"}).status_code == 404


# ─── mudar status direto na lista ───────────────────────────────────────────

def test_mudar_status_direto_na_lista(client, s, contas, emails):
    c = chamado(s, "Impressora do fiscal não imprime")            # T.I, aberto, responsável carlos
    entrar(client, "carlos", "carlos123")
    html = client.get("/chamados?status=abertos&pagina=1").get_data(as_text=True)
    assert f'aria-label="Status do chamado #{c.id}"' in html
    rh = chamado(s, "Dúvida sobre saldo de férias")                # RH: carlos não atende
    assert f'aria-label="Status do chamado #{rh.id}"' not in html

    voltar = "/chamados?status=abertos&pagina=1"
    r = client.post(f"/chamados/{c.id}/status",
                    data={"csrf": csrf(client, "/chamados"), "status": "Em andamento", "voltar": voltar})
    assert r.location.endswith(f"{voltar}#c{c.id}")                # volta para a mesma lista, na linha
    assert chamado(s, "Impressora do fiscal não imprime").status == "Em andamento"
    assert any("Em andamento" in m.assunto for m in emails)         # mesmo aviso de quando muda pelo chamado
    assert f"Chamado #{c.id}: status alterado para Em andamento." in client.get(r.location).get_data(as_text=True)

    # destino de fora do sistema é ignorado
    r = client.post(f"/chamados/{c.id}/status",
                    data={"csrf": csrf(client, "/chamados"), "status": "Aberto", "voltar": "//outro.site/x"})
    assert r.location.endswith(f"/chamados/#c{c.id}") or r.location.endswith(f"/chamados#c{c.id}")


def test_quem_so_abriu_o_chamado_nao_muda_status_na_lista(client, s, contas):
    entrar(client, "ana", "ana12345")
    html = client.get("/chamados").get_data(as_text=True)
    assert 'class="status-rapido' not in html and "badge-aberto" in html


# ─── painel com gráficos ────────────────────────────────────────────────────

def test_indicadores_do_painel(client, s, contas):
    from datetime import datetime as dt, timedelta as td
    admin = usuario(s, "admin")
    agora_ = dt.now().replace(microsecond=0)
    # dois encerrados neste período e um no anterior, para a comparação
    cs = s.scalars(select(Chamado).order_by(Chamado.id)).all()
    for c, (abre, fecha) in zip(cs[:3], [(3, 2), (5, 4), (45, 40)]):
        c.status, c.aberto_em, c.fechado_em = "Fechado", agora_ - td(days=abre), agora_ - td(days=fecha)
    for c in cs[3:]:
        if c.status == "Fechado":
            c.fechado_em = dt(2000, 1, 1)
    s.commit()
    d = servicos.painel(s, 30, admin)
    r = d["resumo"]
    assert r["fechados"] == 2 and r["fechados_var"] == 100.0          # 2 agora x 1 no período anterior
    assert d["agrupamento"] == "semana" and len(d["serie"]) in (5, 6)
    assert sum(b["encerrados"] for b in d["serie"]) == 2
    assert [rot for rot, _n in d["idade"]] == ["Até 4 h", "4 h a 1 dia", "1 a 3 dias", "Mais de 3 dias"]
    assert sum(n for _r, n in d["idade"]) == r["abertos"] == sum(n for _s, n in d["por_status"])
    assert sum(sum(v) for _n, v in d["setor_prioridade"]) == r["abertos"] and d["por_destino"]
    assert [dia for dia, _v in d["calor"]["dias"]][:5] == ["Seg", "Ter", "Qua", "Qui", "Sex"]
    assert servicos.painel(s, 365, admin)["agrupamento"] == "mês"

    entrar(client, "admin", "admin123")
    anterior = agora_.replace(day=1) - td(days=1)                    # mês completo: série com várias semanas
    for c, dias in zip(cs[:2], (12, 5)):                             # garante movimento no mês, seja qual for o dia
        c.aberto_em, c.fechado_em = anterior - td(days=dias), anterior - td(days=dias - 1)
    s.commit()
    paginas = {aba: client.get(f"/indicadores?ano={anterior.year}&mes={anterior.month}&aba={aba}").get_data(as_text=True)
               for aba in ("geral", "demanda", "qualidade")}
    for aba, trecho in (("geral", "Abertos x encerrados por semana"), ("geral", "Em aberto por status"),
                        ("geral", "Há quanto tempo estão em aberto"), ("geral", 'class="spark"'),
                        ("geral", '<svg class="grafico-svg"'), ("geral", '<svg class="rosca"'),
                        ("demanda", "Quando os chamados chegam"), ("qualidade", "Avaliação do atendimento"),
                        ("geral", "Tempo de solução por prioridade"), ("geral", "Tempo médio de 1º atendimento"),
                        ("demanda", "Setores que mais abrem chamados")):
        assert trecho in paginas[aba], (aba, trecho)


def test_pdf_do_relatorio_com_graficos(client, s, contas):
    from app import exportacao, graficos_pdf
    from datetime import date as d_, datetime as dt
    from reportlab.lib.styles import getSampleStyleSheet
    d = servicos.indicadores(s, dt(2000, 1, 1), dt(2100, 1, 1), usuario(s, "admin"))
    partes = graficos_pdf.resumo(d, getSampleStyleSheet(), 270)
    assert len(partes) >= 6
    com = exportacao.gerar_pdf([], d_(2026, 1, 1), d_(2026, 1, 31), d, "Todos os setores").getvalue()
    sem = exportacao.gerar_pdf([], d_(2026, 1, 1), d_(2026, 1, 31)).getvalue()
    assert com[:4] == b"%PDF" and len(com) > len(sem) + 3000



# ─── lembrete de avaliação ──────────────────────────────────────────────────

def test_lembrete_de_avaliacao(client, s, app, contas):
    from datetime import datetime as dt, timedelta as td
    from app import notificacoes
    agora_ = dt.now().replace(microsecond=0)
    for c in s.scalars(select(Chamado).where(Chamado.status == "Fechado")):
        c.avaliacao = "Bom"                                   # zera o cenário
    s.commit()
    a, b = chamado(s, "Impressora do fiscal não imprime"), chamado(s, "Erro ao emitir nota fiscal")
    a.status, a.fechado_em, a.avaliacao = "Fechado", agora_ - td(days=2), None     # ana, já pode lembrar
    b.status, b.fechado_em, b.avaliacao = "Fechado", agora_ - td(hours=5), None    # ana, encerrado agora há pouco
    s.commit()

    pend = servicos.lembretes_de_avaliacao(s)
    ana = usuario(s, "ana")
    hoje = agora_.replace(hour=0, minute=0, second=0)
    # entra o encerrado antes de hoje; o encerrado hoje fica para a próxima sexta
    esperado = [x.id for x in (a, b) if x.fechado_em < hoje]
    assert list(pend) == [ana] and [c.id for c in pend[ana]] == esperado
    with app.test_request_context():
        msg = notificacoes.mensagem_lembrete_avaliacao(ana, pend[ana])
    assert msg.para == "ana@empresa.com.br" and "/avaliacoes" in msg.texto and "Regular ou Ruim" in msg.texto

    # sem limite de lembretes: continua lembrando toda semana até avaliar
    servicos.registrar_lembretes(s, pend[ana])
    servicos.registrar_lembretes(s, pend[ana])
    servicos.registrar_lembretes(s, pend[ana])
    assert [c.id for c in servicos.lembretes_de_avaliacao(s)[usuario(s, "ana")]] == esperado
    assert chamado(s, "Impressora do fiscal não imprime").lembretes_avaliacao == 3
    a = chamado(s, "Impressora do fiscal não imprime")
    a.avaliacao = "Bom"
    s.commit()
    assert a.id not in [c.id for cs in servicos.lembretes_de_avaliacao(s).values() for c in cs]

    # aviso fixo no topo enquanto houver pendente
    entrar(client, "ana", "ana12345")
    assert "★ Avaliar" in client.get("/conta/").get_data(as_text=True)
    token = csrf(client, "/avaliacoes")
    for c in (a, chamado(s, "Erro ao emitir nota fiscal")):
        client.post(f"/chamados/{c.id}/avaliar", data={"csrf": token, "avaliacao": "Bom"})
    assert "★ Avaliar" not in client.get("/conta/").get_data(as_text=True)


def test_categoria_do_chamado(client, s, contas):
    entrar(client, "ana", "ana12345")
    r = abrir(client, s, "Sem categoria", categoria="")
    assert "Escolha a categoria" in r.get_data(as_text=True)
    assert abrir(client, s, "Instalar o Excel", categoria="Solicitação").status_code == 302
    assert abrir(client, s, "Como mapear a pasta?", categoria="Incidente").status_code == 302
    # Problema e Dúvida não estão disponíveis para quem abre
    assert "Escolha a categoria" in abrir(client, s, "Classificado", categoria="Problema").get_data(as_text=True)
    assert "Escolha a categoria" in abrir(client, s, "Antiga", categoria="Dúvida").get_data(as_text=True)
    c = s.scalar(select(Chamado).where(Chamado.titulo == "Instalar o Excel"))
    assert c.categoria == "Solicitação"
    assert "Solicitação" in client.get(f"/chamados/{c.id}").get_data(as_text=True)
    html = client.get("/chamados?categoria=Incidente").get_data(as_text=True)
    assert "Como mapear a pasta?" in html and "Instalar o Excel" not in html


def test_painel_por_categoria(client, s, contas):
    from datetime import datetime, timedelta
    admin = usuario(s, "admin")
    s.add(Chamado(titulo="Antigo sem categoria", descricao="x", prioridade="Baixa", setor="Fiscal",
                  setor_destino="T.I", solicitante_id=admin.id, aberto_em=datetime.now() - timedelta(hours=2)))
    s.commit()
    d = servicos.indicadores(s, datetime.now() - timedelta(days=30), datetime.now() + timedelta(minutes=1), admin)
    cats = {x["nome"]: x for x in d["por_categoria"]}
    assert list(cats)[:3] == ["Incidente", "Solicitação", "Problema"] and cats["Sem categoria"]["em_aberto"] == 1
    assert sum(x["abertos"] for x in d["por_categoria"]) == d["resumo"]["novos"]
    assert cats["Problema"]["abertos"] == 1
    entrar(client, "admin", "admin123")
    html = client.get("/indicadores?aba=demanda").get_data(as_text=True)
    assert "Por categoria" in html and "categoria=Incidente" in html


def test_so_a_ti_classifica_como_problema(client, s, contas):
    entrar(client, "ana", "ana12345")
    abrir(client, s, "Impressora parou de novo", categoria="Incidente")
    c = s.scalar(select(Chamado).where(Chamado.titulo == "Impressora parou de novo"))
    pagina = client.get(f"/chamados/{c.id}").get_data(as_text=True)
    assert 'name="categoria"' not in pagina
    assert client.post(f"/chamados/{c.id}/categoria",
                       data={"categoria": "Problema", "csrf": csrf(client, "/chamados")}).status_code in (403, 404)
    sair(client)

    entrar(client, "carlos", "carlos123")                     # atende a T.I
    assert 'name="categoria"' in client.get(f"/chamados/{c.id}").get_data(as_text=True)
    client.post(f"/chamados/{c.id}/categoria", data={"categoria": "Problema", "csrf": csrf(client, "/chamados")})
    s.expire_all()
    c = s.get(Chamado, c.id)
    assert c.categoria == "Problema"
    assert any("Incidente" in m.texto and "Problema" in m.texto for m in c.comentarios if m.evento)


def test_aguardando_usuario_pede_resposta_e_volta_quando_ele_responde(client, s, contas, emails):
    c = chamado(s, "Impressora do fiscal não imprime")   # ana pediu, carlos responsável
    entrar(client, "carlos", "carlos123")
    token = csrf(client, "/chamados")
    client.post(f"/chamados/{c.id}/comentar", data={"csrf": token, "texto": "Qual o modelo da impressora?"})
    emails.clear()
    client.post(f"/chamados/{c.id}/status", data={"csrf": token, "status": "Aguardando usuário"})
    assert para_quem(emails) == ["ana@empresa.com.br"]
    assert "Precisamos da sua resposta" in emails[0].assunto
    assert "Qual o modelo da impressora?" in emails[0].texto and "#comentarios" in emails[0].texto
    # comentário da própria T.I não tira do "Aguardando usuário"
    client.post(f"/chamados/{c.id}/comentar", data={"csrf": token, "texto": "Pode mandar foto também."})
    s.expire_all()
    assert chamado(s, "Impressora do fiscal não imprime").status == "Aguardando usuário"
    sair(client)
    emails.clear()
    entrar(client, "ana", "ana12345")
    assert "Precisamos de uma informação sua" in client.get(f"/chamados/{c.id}").get_data(as_text=True)
    html = client.post(f"/chamados/{c.id}/comentar", data={"csrf": csrf(client, "/chamados"), "texto": "HP M404"},
                       follow_redirects=True).get_data(as_text=True)
    assert "voltou para o atendimento" in html
    s.expire_all()
    c = chamado(s, "Impressora do fiscal não imprime")
    assert c.status == "Em andamento" and c.pausado_em is None
    textos = [m.texto for m in c.comentarios]
    assert textos[textos.index("HP M404") + 1] == (
        'Status alterado automaticamente de "Aguardando usuário" para "Em andamento": o solicitante respondeu.')
    assert para_quem(emails) == ["carlos@empresa.com.br"]
    assert "Usuário respondeu" in emails[0].assunto and "HP M404" in emails[0].texto


def test_indicadores_abas_periodos_e_atencao(client, s, contas):
    from datetime import datetime, timedelta
    entrar(client, "admin", "admin123")
    r = client.get("/painel?dias=90&setor=T.I")                       # endereço antigo
    assert r.status_code == 301 and "/indicadores?" in r.headers["Location"] and "dias=90" in r.headers["Location"]
    html = client.get("/indicadores").get_data(as_text=True)
    assert "<h1>Indicadores</h1>" in html and "Atenção agora" in html
    for rotulo in ("Visão geral", "SLA", "Demanda", "Qualidade"):
        assert f">{rotulo}</a>" in html
    assert ">Equipe</a>" not in html
    # sem responsável: aparece no quadro e o link filtra de verdade
    c = chamado(s, "Impressora do fiscal não imprime")
    c.responsavel_id = None
    s.commit()
    html = client.get("/indicadores").get_data(as_text=True)
    assert "Sem responsável" in html and "responsavel=nenhum" in html
    lista = client.get("/chamados?status=abertos&responsavel=nenhum").get_data(as_text=True)
    assert f"#{c.id}" in lista and "1 encontrado" in lista and "sem responsável" in lista
    # aguardando o usuário há dias e em aberto há mais de 15 dias
    carlos_id = usuario(s, "carlos").id
    c = chamado(s, "Impressora do fiscal não imprime")
    c.status, c.aberto_em = "Aguardando usuário", datetime.now() - timedelta(days=20)
    s.add(Comentario(chamado=c, autor_id=carlos_id, evento=True,
                     criado_em=datetime.now() - timedelta(days=10),
                     texto='Status alterado de "Em andamento" para "Aguardando usuário".'))
    s.commit()
    assert servicos.parado(c, "aguardando", datetime.now()) and servicos.parado(c, "antigos", datetime.now())
    assert f"#{c.id}" in client.get("/chamados?parado=aguardando").get_data(as_text=True)
    assert f"#{c.id}" in client.get("/chamados?parado=antigos").get_data(as_text=True)
    # período: mês vigente por padrão, outro mês ou o ano inteiro
    hoje = datetime.now().date()
    meses = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro",
             "Outubro", "Novembro", "Dezembro"]
    html = client.get("/indicadores").get_data(as_text=True)
    assert f"{meses[hoje.month - 1]} de {hoje.year}" in html and f"{hoje.replace(day=1):%d/%m/%Y} a" in html         or hoje.day == 1
    assert f'<option value="{hoje.month}" selected>' in html
    html = client.get(f"/indicadores?ano={hoje.year}&mes=todos").get_data(as_text=True)
    assert f"Ano de {hoje.year}" in html and "Abertos x encerrados por mês" in html         or hoje.month == 1
    assert f"aba=sla" in html and "mes=todos" in html                                   # as abas mantêm o filtro
    html = client.get(f"/indicadores?ano={hoje.year}&mes=13").get_data(as_text=True)   # mês futuro/inválido
    assert f"{meses[hoje.month - 1]} de {hoje.year}" in html
    for q in ("ano=1990&mes=1", "ano=xyz&mes=abc", "aba=sla", "aba=inexistente", "dias=90"):
        assert client.get(f"/indicadores?{q}").status_code == 200, q
    sair(client)
    # quem só abre chamados: sem abas de equipe e SLA, quadro com os que aguardam a resposta dele
    entrar(client, "ana", "ana12345")
    html = client.get("/indicadores").get_data(as_text=True)
    assert ">SLA</a>" not in html and "Aguardando a sua resposta" in html


def test_tempos_de_atendimento_espera_e_setores(s, contas):
    from datetime import datetime, timedelta
    seg = datetime(2026, 11, 16, 8, 0)                                  # segunda-feira
    admin, carlos, ana = usuario(s, "admin"), usuario(s, "carlos"), usuario(s, "ana")
    c = Chamado(titulo="Tempo teste", descricao="x", prioridade="Alta", setor="Fiscal", setor_destino="T.I",
                solicitante_id=ana.id, responsavel_id=carlos.id, status="Fechado",
                aberto_em=seg, fechado_em=seg + timedelta(hours=10))
    s.add(c)
    s.flush()
    for horas, autor, texto in ((1, carlos, "Qual o modelo?"),
                                (1, carlos, 'Status alterado de "Aberto" para "Aguardando usuário".'),
                                (4, ana, "HP"),
                                (4, ana, 'Status alterado automaticamente de "Aguardando usuário" para "Em andamento": o solicitante respondeu.'),
                                (10, carlos, 'Status alterado de "Em andamento" para "Fechado".')):
        s.add(Comentario(chamado=c, autor_id=autor.id, texto=texto, evento=texto.startswith("Status"),
                         criado_em=seg + timedelta(hours=horas)))
    s.commit()
    assert servicos.primeiro_atendimento(c) == seg + timedelta(hours=1)
    assert servicos.segundos_aguardando(c, c.fechado_em) == 3 * 3600
    d = servicos.indicadores(s, seg - timedelta(days=1), seg + timedelta(days=1), admin)
    alta = next(x for x in d["tempos"]["prioridades"] if x["nome"] == "Alta")
    assert (alta["n"], alta["atendimento"], alta["solucao"], alta["espera"]) == (1, 1, 10, 3)
    assert round(d["tempos"]["total"]["espera_pct"]) == 30
    assert d["resumo"]["atendimento"] == 1
    assert d["setores_abrem"][0] == {"nome": "Fiscal", "n": 1, "ant": 0, "var": None}


def test_relatorio_vem_com_o_periodo_dos_indicadores(client, s, contas):
    entrar(client, "admin", "admin123")
    html = client.get("/relatorio?de=2026-11-01&ate=2026-11-30&setor=T.I").get_data(as_text=True)
    assert 'value="2026-11-01"' in html and 'value="2026-11-30"' in html and "‹ Indicadores" in html
    assert "lixo" not in client.get("/relatorio?de=lixo").get_data(as_text=True)


def test_aba_qualidade_lista_as_avaliacoes(client, s, contas):
    from datetime import datetime, timedelta
    c = chamado(s, "Impressora do fiscal não imprime")
    c.status, c.fechado_em = "Fechado", datetime.now() - timedelta(hours=1)
    c.avaliacao, c.avaliado_em = "Ruim", datetime.now()
    s.commit()
    entrar(client, "admin", "admin123")
    html = client.get("/indicadores?aba=qualidade").get_data(as_text=True)
    assert "Avaliações dos chamados" in html and f"#{c.id}</a>" in html and "selo-av-ruim" in html
    assert f"#{c.id}</a>" in client.get("/indicadores?aba=qualidade&avaliacao=Ruim").get_data(as_text=True)
    assert f"#{c.id}</a>" not in client.get("/indicadores?aba=qualidade&avaliacao=Bom").get_data(as_text=True)
    assert f"#{c.id}</a>" not in client.get("/indicadores?aba=qualidade&avaliacao=sem").get_data(as_text=True)
    assert client.get("/indicadores?aba=qualidade&avaliacao=xyz").status_code == 200


def test_avaliacao_regular_ou_ruim_pede_comentario(client, s, contas):
    from datetime import datetime, timedelta
    c = chamado(s, "Impressora do fiscal não imprime")          # ana pediu
    c.status, c.fechado_em = "Fechado", datetime.now() - timedelta(hours=1)
    s.commit()
    entrar(client, "ana", "ana12345")
    html = client.get(f"/chamados/{c.id}").get_data(as_text=True)
    assert "data-pede-comentario" in html and 'name="comentario"' in html
    # sem comentário: não grava e volta com a caixa aberta
    r = client.post(f"/chamados/{c.id}/avaliar", data={"csrf": csrf(client, "/chamados"), "avaliacao": "Ruim",
                                                       "voltar": "detalhe"})
    assert r.status_code == 302 and "avaliar=Ruim" in r.headers["Location"]
    html = client.get(r.headers["Location"]).get_data(as_text=True)
    assert "conte em poucas palavras" in html and 'required autofocus' in html
    assert chamado(s, "Impressora do fiscal não imprime").avaliacao is None
    # comentário curto demais também não vale
    client.post(f"/chamados/{c.id}/avaliar", data={"csrf": csrf(client, "/chamados"), "avaliacao": "Regular",
                                                   "comentario": "ruim"})
    assert chamado(s, "Impressora do fiscal não imprime").avaliacao is None
    # com comentário: grava e aparece no chamado e nos indicadores
    texto = "Demorou dois dias para alguém responder."
    html = client.post(f"/chamados/{c.id}/avaliar", data={"csrf": csrf(client, "/chamados"), "avaliacao": "Ruim",
                                                          "comentario": texto, "voltar": "detalhe"},
                       follow_redirects=True).get_data(as_text=True)
    assert "avaliado como Ruim" in html and texto in html
    c = chamado(s, "Impressora do fiscal não imprime")
    assert (c.avaliacao, c.avaliacao_comentario) == ("Ruim", texto)
    sair(client)
    entrar(client, "admin", "admin123")
    assert texto in client.get("/indicadores?aba=qualidade").get_data(as_text=True)


def test_avaliacao_bom_nao_precisa_de_comentario(client, s, contas):
    from datetime import datetime, timedelta
    c = chamado(s, "Impressora do fiscal não imprime")
    c.status, c.fechado_em = "Fechado", datetime.now() - timedelta(hours=1)
    s.commit()
    entrar(client, "ana", "ana12345")
    r = client.post(f"/chamados/{c.id}/avaliar", data={"csrf": csrf(client, "/chamados"), "avaliacao": "Bom"})
    assert r.status_code == 302
    c = chamado(s, "Impressora do fiscal não imprime")
    assert c.avaliacao == "Bom" and c.avaliacao_comentario is None
    # pela tela de pendentes, sem comentário, volta para ela com a caixa aberta naquele chamado
    c.avaliacao = None
    s.commit()
    r = client.post(f"/chamados/{c.id}/avaliar", data={"csrf": csrf(client, "/chamados"), "avaliacao": "Regular"})
    assert f"chamado={c.id}" in r.headers["Location"] and "avaliar=Regular" in r.headers["Location"]


def test_avaliacao_ruim_avisa_responsavel_e_cpd(client, s, contas, emails):
    from datetime import datetime, timedelta
    client.application.extensions["email"].avisos_cpd = "cpd@empresa.com.br"
    c = chamado(s, "Impressora do fiscal não imprime")          # ana pediu, carlos responsável
    c.status, c.fechado_em = "Fechado", datetime.now() - timedelta(hours=1)
    s.commit()
    entrar(client, "ana", "ana12345")
    texto = "Trocaram o toner mas continua falhando."
    client.post(f"/chamados/{c.id}/avaliar", data={"csrf": csrf(client, "/chamados"), "avaliacao": "Ruim",
                                                   "comentario": texto})
    assert sorted(para_quem(emails)) == ["carlos@empresa.com.br", "cpd@empresa.com.br"]
    for m in emails:
        assert "Avaliação ruim" in m.assunto and texto in m.texto and "Ana" in m.texto
    emails.clear()
    # "Regular" e "Bom" não disparam aviso
    c = chamado(s, "Impressora do fiscal não imprime")
    c.avaliacao = c.avaliacao_comentario = None
    s.commit()
    client.post(f"/chamados/{c.id}/avaliar", data={"csrf": csrf(client, "/chamados"), "avaliacao": "Regular",
                                                   "comentario": "Poderia ter sido mais rápido."})
    assert emails == []
