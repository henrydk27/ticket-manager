# Ticket Manager · versão 2

Sistema de chamados interno da empresa. A primeira versão foi um programa desktop em
**Lazarus (Pascal)** com banco **Oracle**. A versão 2 foi reescrita do zero como **sistema web**,
usando a primeira como referência: abre no navegador, roda num servidor Ubuntu da própria
empresa e atende **todos os setores**, não só a T.I.

> Os prints são do modo de demonstração, com nomes e dados fictícios.

![Lista de chamados](prints/02-chamados.png)

## Antes e agora

| | Versão 1 (desktop) | Versão 2 (web) |
|---|---|---|
| Acesso | Programa instalado em cada computador | Navegador; nada para instalar |
| Atualização | Máquina por máquina | Uma vez no servidor; todos recebem na hora |
| Linguagem | Lazarus / Pascal | Python (Flask), HTML, CSS e JavaScript |
| Banco de dados | Oracle | PostgreSQL, com migrações versionadas |
| Quem recebe chamados | A T.I | Qualquer setor, direto para um funcionário |
| Avisos | Só na abertura do chamado | Chamado novo, resposta, mudança de status, encaminhamento e encerramento |
| Além dos chamados | — | Indicadores, relatórios Excel/PDF, inventário de TI e documentos internos |

## Funcionalidades

### Chamados para qualquer setor

Quem abre escolhe o **setor de destino** e o **funcionário** que vai atender, a **categoria** (incidente ou solicitação, como no ITIL; a T.I pode reclassificar como problema), a prioridade
e pode anexar prints, PDFs e planilhas. A lista tem busca, filtros e ordenação, e quem pediu
avalia o atendimento quando o chamado é encerrado.

![Novo chamado](prints/04-novo-chamado.png)

### Atendimento com histórico

Cada chamado tem conversa, anexos e o histórico de tudo o que aconteceu. Quem atende muda o
status (Aberto, Em andamento, Aguardando usuário, Fechado) e pode encaminhar para outra pessoa
ou outro setor; o status também muda direto na lista, sem abrir o chamado. Todos que atendem um
setor veem os chamados dele.

![Detalhe do chamado](prints/03-chamado-detalhe.png)

### Prioridade e SLA (ITIL)

Quem abre o chamado responde duas perguntas: quem está sendo afetado e quanto isso atrapalha o
trabalho. O sistema calcula a prioridade com a matriz impacto × urgência. Assim, uma internet fora
do ar para a empresa vira Alta e um mouse com defeito vira Baixa, sem depender de cada um marcar
"urgente". A T.I pode ajustar a prioridade depois.

Os chamados da T.I têm dois prazos, contados só no expediente: **primeiro atendimento** e
**solução**. A solução pausa enquanto o chamado aguarda o usuário. As metas são por categoria e
prioridade, editáveis pelo administrador. A lista mostra quanto tempo falta, os indicadores mostram a % no
prazo, e o responsável e o CPD recebem e-mail quando o prazo está em risco ou estoura.

### Avisos por e-mail

O servidor de e-mail da empresa avisa automaticamente: o funcionário quando recebe um chamado,
quem pediu quando há resposta ou mudança de status, e o novo responsável quando o chamado é
encaminhado. O CPD é avisado quando alguém cria uma conta ou pede nova senha. Ninguém recebe aviso
da própria ação.

### Indicadores e relatórios

Tela organizada em abas (Visão geral, SLA, Equipe, Demanda e Qualidade), com o quadro **Atenção
agora** no topo: o que está com SLA estourado ou em risco, sem responsável ou parado. Números com comparação ao período anterior e linha de tendência (em aberto, abertos,
encerrados, tempo médio e satisfação) e gráficos para a gestão: abertos x encerrados por semana,
status, **há quanto tempo os chamados estão em aberto**, fila por setor e prioridade, **horários de
pico** (dia da semana x hora) e desempenho por responsável. O tempo médio conta só o **horário de
expediente** (segunda a sexta, das 7h às 18h): um chamado aberto na sexta às 17h e fechado na
segunda às 8h levou 2 horas. O relatório do período sai em **Excel** ou **PDF**, e o PDF começa
com o mesmo resumo e gráficos (supervisores e administradores).

![Painel](prints/05-painel.png)

### Inventário de TI

Equipamentos cadastrados com o **número de patrimônio** que já está na etiqueta, com configuração
do computador (inclusive a licença do Windows) e dados de rede (hostname, IP, MAC). Cada um fica com um usuário, um setor ou em
estoque, e toda troca vai para o histórico, com data e quem fez. Para vários equipamentos do
mesmo lote, **Clonar** copia tipo, modelo e configuração. A lista exporta para Excel.

![Inventário](prints/06-inventario.png)

![Ficha do equipamento](prints/07-equipamento.png)

### Revisão preventiva

Cada tipo de equipamento tem um plano (de quantos em quantos meses e um checklist), e a tela
**Preventivas** mostra o que está atrasado, o que vence nos próximos 15 dias e o que está em dia.
Na preventiva, o técnico marca cada item como OK, Corrigido, Problema ou Não se aplica, anota as
peças trocadas e pode anexar uma foto. Item com **problema abre um chamado para a T.I**
automaticamente, tudo fica no histórico do equipamento e o CPD recebe **toda semana um e-mail**
com as preventivas pendentes. O relatório do período sai em Excel.

![Preventivas](prints/15-preventivas.png)

![Registrar preventiva](prints/16-preventiva-registrar.png)

### Documentos internos

Termos, regras, procedimentos, formulários e contratos da empresa num lugar só. Supervisores e
administradores consultam e baixam; o administrador publica e troca as versões.

![Documentos](prints/08-documentos.png)

### Contas e acesso

O administrador cadastra e edita as contas numa tela só: nome, usuário, e-mail, setor, nível de
acesso (Usuário, Supervisor ou Administrador) e quem atende chamados, além de liberar nova
senha, desativar e apagar contas criadas por engano. Na conta cadastrada pelo administrador, a
pessoa cria a própria senha no primeiro acesso. Quem esquece a senha clica em **Solicitar nova senha** no login, o CPD recebe
um e-mail e libera uma nova.

![Usuários](prints/09-usuarios.png)

![Editar usuário](prints/09b-usuario-editar.png)

### Modo escuro e temas de cor

Cada pessoa escolhe claro ou escuro e uma de 8 cores, com 5 níveis de intensidade. São 80
combinações, e um teste automático confere o contraste de todas pelo padrão de acessibilidade
WCAG. As cores de status e de alerta não mudam.

| Modo escuro | Tema verde | Laranja no escuro |
|---|---|---|
| ![Modo escuro](prints/10-tema-escuro.png) | ![Tema verde](prints/11-tema-verde.png) | ![Laranja no escuro](prints/12-tema-laranja-escuro.png) |

## Quem vê o quê

| | Chamados | Indicadores | Relatório | Documentos | Inventário e Usuários |
|---|---|---|---|---|---|
| **Usuário** | os que abriu (+ os do setor, se atende) | sim | — | — | — |
| **Supervisor** | os do seu setor + os que abriu | sim | do seu setor | consulta | — |
| **Administrador** | todos | todos os setores | todos os setores | consulta e publica | sim |

As telas dependem só do nível de acesso; marcar **Atende chamados** define quem recebe e atende
os chamados do setor.

## Tecnologia

```
Navegador  →  Nginx  →  Gunicorn + Flask (Python)  →  PostgreSQL
                                   └→  SMTP interno (avisos por e-mail)
```

- **Python 3** com Flask, SQLAlchemy 2 e Alembic (migrações do banco)
- **PostgreSQL** em **Ubuntu Server**, com Gunicorn sob systemd e Nginx na frente
- HTML, CSS e JavaScript próprios, sem framework de interface e sem nada carregado de fora
- Relatórios com openpyxl (Excel) e ReportLab (PDF)

### Segurança e operação

- Senhas guardadas com hash e bloqueio após tentativas erradas seguidas
- Proteção CSRF em todos os formulários e política de conteúdo restritiva (CSP)
- Backup diário do banco e dos anexos, guardado por 14 dias
- 100 testes automáticos cobrindo regras, permissões e telas

Instalação e operação: [deploy/INSTALACAO-UBUNTU.md](../deploy/INSTALACAO-UBUNTU.md) e
[deploy/OPERACAO.md](../deploy/OPERACAO.md).
