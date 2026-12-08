"""Testes da tela ITIL (Preventivas → ITIL): guias com texto formatado e arquivo opcional."""

import io
import os

from sqlalchemy import select

from app import itil
from app.modelos import GuiaItil
from tests.conftest import csrf, entrar


def guia(s, titulo) -> GuiaItil:
    s.expire_all()
    return s.scalar(select(GuiaItil).where(GuiaItil.titulo == titulo))


def enviar(client, url="/itil/novo", arquivo=None, **campos):
    dados = {"csrf": csrf(client, "/chamados"), "titulo": "Gerenciamento de incidentes", "categoria": "Incidentes",
             "resumo": "Do registro ao encerramento.", "conteudo": "# Objetivo\nRestaurar o serviço."}
    dados.update(campos)
    if arquivo:
        dados["arquivo"] = (io.BytesIO(arquivo[1]), arquivo[0])
    return client.post(url, data=dados, content_type="multipart/form-data", follow_redirects=True)


def sair(client):
    client.post("/logout", data={"csrf": csrf(client, "/conta/")})


def test_formatar_texto_seguro():
    html = str(itil.formatar(
        "# Objetivo\nRestaurar **rápido** o serviço.\nSegunda linha.\n\n## Passos\n1. Registrar\n2. Classificar\n"
        "- impacto\n- urgência\n\n> Atenção: <script>alert(1)</script>\nVeja https://exemplo.com/itil."))
    assert "<h2>Objetivo</h2>" in html and "<h3>Passos</h3>" in html
    assert "<p>Restaurar <strong>rápido</strong> o serviço.<br>Segunda linha.</p>" in html
    assert "<ol><li>Registrar</li><li>Classificar</li></ol>" in html
    assert "<ul><li>impacto</li><li>urgência</li></ul>" in html
    assert "<blockquote" in html and "<script>" not in html and "&lt;script&gt;" in html
    assert '<a href="https://exemplo.com/itil" target="_blank"' in html     # ponto final fica fora do link
    assert str(itil.formatar("")) == "" and str(itil.formatar(None)) == ""


def test_quem_ve_e_quem_cadastra(client, s, app, contas):
    # sem a tela Preventivas: bloqueado
    entrar(client, "ana", "ana12345")
    assert client.get("/itil/").status_code == 403
    sair(client)

    # carlos atende a T.I e tem Preventivas: vê o botão e a tela, mas não cadastra
    entrar(client, "carlos", "carlos123")
    assert 'href="/itil/"' in client.get("/preventivas/").get_data(as_text=True)
    html = client.get("/itil/").get_data(as_text=True)
    assert "Nenhum guia cadastrado" in html and "/itil/novo" not in html
    assert client.get("/itil/novo").status_code == 403
    sair(client)

    entrar(client, "admin", "admin123")
    r = enviar(client, arquivo=("incidentes.pdf", b"%PDF-1.4 guia"))
    assert "cadastrado" in r.get_data(as_text=True) and "<h2>Objetivo</h2>" in r.get_data(as_text=True)
    g = guia(s, "Gerenciamento de incidentes")
    assert g.nome == "incidentes.pdf" and g.autor.login == "admin"
    caminho = os.path.join(app.config["ANEXOS_PASTA"], g.arquivo)
    assert os.path.exists(caminho)
    enviar(client, titulo="Governança de T.I", categoria="Governança", conteudo="Papéis e responsabilidades.")
    sair(client)

    entrar(client, "carlos", "carlos123")
    html = client.get("/itil/").get_data(as_text=True)
    assert "Gerenciamento de incidentes" in html and "Governança de T.I" in html
    html = client.get("/itil/?categoria=Governança").get_data(as_text=True)
    assert "Governança de T.I" in html and "Gerenciamento de incidentes" not in html
    html = client.get("/itil/?q=restaurar").get_data(as_text=True)                  # busca no texto
    assert "Gerenciamento de incidentes" in html and "Governança de T.I" not in html
    ver = client.get(f"/itil/{g.id}").get_data(as_text=True)
    assert "Restaurar o serviço." in ver and "incidentes.pdf" in ver and f"/itil/{g.id}/editar" not in ver
    r = client.get(f"/itil/{g.id}/arquivo")
    assert r.status_code == 200 and r.data.startswith(b"%PDF")
    r.close()                       # no Windows o arquivo fica preso enquanto a resposta está aberta
    assert client.post(f"/itil/{g.id}/apagar", data={"csrf": csrf(client, "/chamados")}).status_code == 403
    sair(client)

    # admin tira o arquivo, depois apaga o guia
    entrar(client, "admin", "admin123")
    enviar(client, url=f"/itil/{g.id}/editar", remover_arquivo="1")
    assert guia(s, "Gerenciamento de incidentes").arquivo is None and not os.path.exists(caminho)
    client.post(f"/itil/{g.id}/apagar", data={"csrf": csrf(client, "/chamados")})
    assert guia(s, "Gerenciamento de incidentes") is None


def test_validacoes(client, s, app, contas):
    entrar(client, "admin", "admin123")
    assert "Escreva o conteúdo do guia ou anexe" in enviar(client, conteudo="").get_data(as_text=True)
    assert "Escolha a categoria" in enviar(client, categoria="").get_data(as_text=True)
    assert "não aceito" in enviar(client, arquivo=("x.zip", b"PK")).get_data(as_text=True)
    assert s.scalar(select(GuiaItil.id)) is None
    # só arquivo, sem texto: vale
    enviar(client, conteudo="", arquivo=("mudancas.pptx", b"PK apresentacao"), titulo="Mudanças")
    g = guia(s, "Mudanças")
    assert g.conteudo is None and g.nome == "mudancas.pptx"
    # não dá para tirar o arquivo e ficar sem texto
    r = enviar(client, url=f"/itil/{g.id}/editar", titulo="Mudanças", conteudo="", remover_arquivo="1")
    assert "Escreva o conteúdo" in r.get_data(as_text=True) and guia(s, "Mudanças").arquivo
