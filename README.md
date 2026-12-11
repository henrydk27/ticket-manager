# Ticket Manager Web

Sistema de chamados e inventário de TI acessado pelo navegador, para **qualquer setor** da
empresa: T.I, Manutenção, RH, Compras... Feito em Python (Flask) com banco **PostgreSQL**, para
rodar num servidor **Ubuntu**. Refeito do zero a partir das funções da versão Lazarus.

Apresentação com prints de todas as telas: [docs/APRESENTACAO.md](docs/APRESENTACAO.md).

## Chamados

- Ao abrir um chamado, a pessoa escolhe **para qual setor** é o pedido e, em seguida, o
  **funcionário** desse setor que vai atender.
- Na tela **Usuários**, o administrador define o setor de cada pessoa e marca quem
  **atende chamados**. Só essas pessoas aparecem na lista de funcionários.
- **Todos que atendem o setor veem os chamados dele** e podem assumir (se o colega faltar,
  por exemplo) ou **encaminhar** para outra pessoa ou outro setor.

**Telas.** Todos veem **Chamados**, **Indicadores** e **Relatório**. As outras são liberadas conta a
conta em **Usuários** → **Editar** → **Telas que pode acessar**: **Documentos**, **Preventivas** (com as
Tarefas da T.I), **Diagramas** e **Inventário**. Conta nova começa só com as de todos. O
**Administrador** vê todas, inclusive **Usuários**, que é só dele. Quem não tem a tela não a vê no menu
e recebe "acesso negado" se digitar o endereço.

**Perfil.** Decide **quais chamados** a pessoa enxerga (nas três telas de todos):

| | Chamados | Indicadores e Relatório |
|---|---|---|
| **Usuário** | os que abriu (+ os do setor, se atende) | do setor, se atende; senão, os que abriu |
| **Supervisor** | os do seu setor + os que abriu | do seu setor |
| **Administrador** | todos | todos os setores (com filtro) |

**Atende chamados** é independente: define quem aparece na lista de funcionários ao abrir um chamado
e quem atende (assume, muda status, encaminha) os chamados do próprio setor. O supervisor vê os
chamados do setor mesmo sem atender. Quem atende a T.I também reclassifica chamados e entra na
equipe das Tarefas da T.I, com ou sem a tela Preventivas.

Quem **atende chamados** do setor (qualquer nível) assume, muda status (Aberto, Em andamento,
Aguardando usuário, Fechado), reabre e encaminha para outra pessoa ou outro setor. Em "Aguardando
usuário", quem abriu recebe o e-mail "Precisamos da sua resposta"; quando responde no chamado, ele
volta sozinho para "Em andamento" e o responsável é avisado. Todos abrem
chamados com anexos, comentam, avaliam os encerrados e alteram nome, e-mail e senha em Minha conta.
Só o administrador define setor, nível e quem atende, cadastra, **edita** (nome, usuário, e-mail)
e desativa contas, libera nova senha e **apaga** chamados, equipamentos e contas desativadas sem
histórico. Tudo isso fica na tela **Editar** de cada conta.

- Quem atende e abre um pedido para **outro** setor acompanha esse chamado como solicitante.
- A **primeira conta criada** no sistema vira administrador.
- O setor de cada pessoa só é alterado pelo administrador (é ele que define o que ela vê).
- **Categoria (ITIL):** ao abrir, a pessoa escolhe **Incidente** (algo parou ou falhou) ou **Solicitação**
  (pedido ou dúvida). Só a T.I (administradores e quem atende a T.I) reclassifica no chamado, inclusive
  como **Problema** (causa de incidentes que se repetem); a mudança fica no histórico. A lista filtra por
  categoria e ela aparece nos e-mails, no relatório e nos indicadores.
- **Pesquisa de satisfação da T.I** (identificada): abre sozinha em 1º de junho e 1º de dezembro, por 30 dias,
  para todas as contas ativas fora da T.I (convite por e-mail, aviso no sistema e lembrete a cada 6 dias
  para quem não respondeu; `python manage.py avisos-pesquisa`, todo dia no cron). Três perguntas:
  chamados resolvidos, nota de 0 a 10 e sugestão. Resultado só para o administrador (Indicadores → Qualidade → Pesquisas de
  satisfação): nota média, NPS, gráficos, respostas com nome, comparação com a anterior, Excel e PDF.
- **Prioridade por impacto × urgência (ITIL):** quem abre responde "quem está sendo afetado?" e "quanto isso
  atrapalha?", e o sistema calcula Alta, Média ou Baixa. A T.I pode ajustar depois. Catálogo de exemplos
  em docs/SLA.md.
- **SLA da T.I:** dois prazos em horário de expediente. O primeiro atendimento para quando a T.I assume,
  muda o status ou comenta. A solução para no Fechado e pausa em "Aguardando usuário". As metas são por
  categoria × prioridade e o administrador as edita em `/sla`. Tem selo e filtros na lista, prazos no
  chamado, % no prazo nos indicadores, PDF e Excel, e alertas por e-mail a 75% e ao estourar
  (`python manage.py verificar-sla`, cron a cada 15 min).
- Quem atende pode **mudar o status direto na lista** de chamados, sem abrir o chamado.
- Mudanças de status, responsável e setor ficam registradas no histórico do chamado.
- O administrador pode **corrigir o texto de um comentário**; o histórico mostra quem editou e quando.
- **Avaliação com comentário:** ao avaliar como **Regular** ou **Ruim**, quem pediu precisa escrever o que
  não foi bom ou uma sugestão de melhoria. O comentário aparece no chamado, em Indicadores → Qualidade e
  no Excel do relatório. Avaliação **Ruim** manda e-mail na hora para o responsável e o CPD, com o comentário.
- **Lembrete de avaliação:** **toda sexta**, quem tem chamado encerrado sem avaliação recebe um e-mail
  com a lista de todos eles, até avaliar; no sistema vê **★ Avaliar** no topo
  (`python manage.py lembrar-avaliacoes`, agendado no cron).
- **Indicadores** (antigo Painel; `/painel` redireciona): abas **Visão geral, SLA, Demanda e Qualidade**; quadro **Atenção agora** (SLA estourado ou em risco, sem responsável, aguardando o
  usuário há mais de 3 dias úteis, em aberto há mais de 15 dias), cada item abrindo a lista filtrada;
  abre no **mês vigente**, com filtro de mês e ano ou o **ano inteiro**; números (em aberto,
  abertos, encerrados, **1º atendimento**, tempo médio e satisfação); **tempo de solução por
  prioridade** e **tempo esperando o usuário**; **setores que mais abrem** chamados com comparação ao período anterior e linha de tendência; gráficos de abertos x
  encerrados por semana ou mês, status, há quanto tempo estão em aberto, setor x prioridade,
  horários de pico (dia x hora), avaliações, desempenho por responsável e **por categoria**
  (incidente, solicitação, problema: abertos, em aberto e tempo médio de cada uma). Os gráficos são SVG
  gerados no servidor (`app/graficos.py`), sem biblioteca externa. O tempo
  médio conta **só o expediente** (segunda a sexta, das 7h às 18h; ajuste em
  `EXPEDIENTE_INICIO`, `EXPEDIENTE_FIM` e `DIAS_EXPEDIENTE` em `app/servicos.py`).
  **Relatório** do período em Excel ou PDF (botão **Relatório** nos Indicadores, já com o mês e o
  setor escolhidos; cada um com os chamados que enxerga); o PDF começa com o resumo e os mesmos gráficos, incluindo 1º
  atendimento, tempo por prioridade e setores que mais abrem
  (`app/graficos_pdf.py`).

## Inventário de TI

Para quem tem a tela **Inventário** liberada (apagar é só do administrador): equipamentos cadastrados com o **nº de
patrimônio que já têm** (editável e único), tipo, marca/modelo, série, configuração do
computador (com a **licença do Windows** e se **já está no domínio**, com filtro "fora do domínio" na lista) e rede (hostname, IP, MAC; os ":" do MAC e os "-" da
licença entram sozinhos ao digitar). Cada equipamento fica com um **usuário** e/ou um
**setor**, e toda troca de usuário, setor ou situação vai para o **histórico**, com data e quem
fez. A lista tem busca, filtros e **exportação para Excel**; o patrimônio é ordenado pelo
número (2, 99, 100...).

## Revisão preventiva

Menu **Preventivas** (tela liberada no cadastro do usuário):

- **Plano por tipo**: de quantos em quantos meses (ex.: computadores a cada 6, impressoras a cada
  3, nobreaks a cada 12) e o **checklist** de cada tipo, editáveis em **Planos e checklists**.
  Cada equipamento pode ter a própria periodicidade (ou "não faz") na ficha.
- Só equipamentos **Em uso** entram. A próxima preventiva é a data da última (ou do cadastro,
  se nunca teve) mais o período; a lista mostra **Atrasadas**, **Vencem em 15 dias** e **Em dia**.
- **Registrar preventiva**: cada item do checklist como OK, Corrigido, Problema ou Não se aplica,
  com anotação, peças trocadas, observações e uma foto/arquivo. Vai para o histórico do equipamento
  e recalcula a próxima data.
- Item com **Problema** abre um **chamado para a T.I** automaticamente.
- **Relatório** das preventivas do período em Excel e **e-mail semanal** ao CPD com as pendentes (e os contratos vencendo)
  (`python manage.py avisar-semanal`, agendado no cron; veja deploy/OPERACAO.md).


### Tarefas da T.I

Em **Preventivas** → **Tarefas**: rotinas que se repetem (todo mês no dia X, toda semana, a cada N
meses ou uma vez só), com responsável (ou toda a T.I) e aviso por e-mail no dia, alguns dias antes e
enquanto estiver atrasada (`python manage.py avisos-diarios`). Concluir registra quem fez, quando e
uma observação, e calcula a próxima data. As atrasadas também vão no e-mail semanal do CPD.
## ITIL e governança

Em **Preventivas** → **ITIL**: guias, métodos e boas práticas de ITIL e governança, por categoria
(Incidentes, Problemas, Mudanças, Governança...), com busca no título e no texto. Cada guia tem um
texto escrito no próprio sistema (títulos com `#`, listas, **negrito**, destaque com `>` e links) e, se
quiser, um arquivo junto (PDF, Word, PowerPoint...). Quem tem a tela **Preventivas** consulta; só o
administrador cadastra, edita e apaga (`app/itil.py`).

## Diagramas

Menu **Diagramas** (tela liberada no cadastro do usuário): mapa da rede, câmeras e outros desenhos
da infraestrutura, com zoom e arrastar. O administrador envia a imagem exportada do draw.io (SVG ou
PNG) e o arquivo editável (`.drawio`), ou um `.drawio.svg`, que é as duas coisas. Os arquivos ficam
no servidor (pasta dos anexos, entram no backup) e **nunca no repositório**: o `.gitignore` bloqueia
`*.drawio`, porque os diagramas mostram IPs e a estrutura da rede.

## Documentos

Termos, regras, procedimentos, formulários e contratos internos da empresa. Quem tem a tela
**Documentos** liberada consulta, abrem (PDF e imagens no navegador) e baixam; só administradores
cadastram, trocam o arquivo e apagam. Contratos podem ter **data de vencimento**: a lista avisa quando faltam 30 dias e quando venceu. Cada documento tem título, categoria, descrição opcional e um arquivo
(PDF, Word, Excel, PowerPoint, texto ou imagem), guardado na mesma pasta dos anexos.

## Outros

- **Avisos por e-mail** (chamado novo, encaminhado, respostas, status e encerramento; e ao CPD,
  contas novas e pedidos de nova senha), pelo
  servidor de e-mail da empresa via SMTP. Configuração em [deploy/OPERACAO.md](deploy/OPERACAO.md#avisos-por-e-mail).
- **Modo claro/escuro e tema de cor:** botões no canto da tela. O tema pinta a tela inteira
  (fundo, cartões, bordas, botões e gráficos): Padrão (o visual original) ou uma de 8 cores
  (Azul, Petróleo, Verde, Roxo, Rosa, Vermelho, Laranja, Grafite), com intensidade de 1 (Suave)
  a 5 (Intensa). As cores de situação e de alerta não mudam. Todas as combinações têm contraste
  conferido nos dois modos. A escolha fica guardada em cada navegador.
- O administrador também **cadastra contas** (ex.: para atribuir equipamentos a quem ainda não
  tem conta). A conta nasce sem senha: no primeiro acesso a pessoa digita só o usuário e cria a
  própria senha (prazo de 7 dias).
- **Esqueceu a senha?** Na tela de login, **Solicitar nova senha** manda um e-mail ao CPD. O
  administrador confere com a pessoa e clica em **Liberar nova senha**; ela recebe por e-mail o passo a passo e entra digitando só o
  usuário e cria a senha nova.
- Funciona no computador e no celular; ninguém precisa instalar nada.

## Servidor

- **[deploy/INSTALACAO-UBUNTU.md](deploy/INSTALACAO-UBUNTU.md)**: passo a passo da instalação
  (PostgreSQL, serviço `systemd` com Gunicorn, Nginx, backup diário e HTTPS).
- **[deploy/OPERACAO.md](deploy/OPERACAO.md)**: dia a dia depois de instalado — como funciona,
  tarefas do administrador, atualizar o sistema, backup e restauração, problemas comuns.

## Desenvolvimento local

Requisitos: Python 3.10+.

```bash
pip install -r requirements.txt pytest
python -m pytest tests          # testes (usam SQLite em memória, não precisam de PostgreSQL)
python -m tests.demo            # demonstração com dados de exemplo em http://127.0.0.1:5057
```

Contas da demonstração: `admin/admin123` (administrador, T.I), `carlos/carlos123` (T.I),
`marta/marta123` (Manutenção) e `rita/rita1234` (RH) atendem chamados; `ana/ana12345` e
`bruno/bruno123` são usuários comuns. A demonstração já vem com chamados e equipamentos.
`python -m tests.demo --limpo` começa sem contas.

Para rodar contra um PostgreSQL local: copie `config.example.ini` para `config.ini`, ajuste
`url`, `secret_key` e `anexos_pasta`, depois `python manage.py migrar` e `python run.py`.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `app/modelos.py` | tabelas (usuários, chamados, comentários, anexos, equipamentos, histórico) e valores fixos |
| `app/servicos.py` | regras do sistema: contas, quem atende, chamados, visibilidade, indicadores, relatório |
| `app/seguranca.py` | sessão, permissões e proteção CSRF |
| `app/anexos.py` | validação e gravação dos anexos em disco |
| `app/inventario.py`, `app/rotas/inventario.py` | inventário de TI: equipamentos, atribuição e histórico |
| `app/documentos.py`, `app/rotas/documentos.py` | documentos internos (termos, regras, procedimentos) |
| `app/preventivas.py`, `app/rotas/preventivas.py` | revisão preventiva: planos, vencimentos, registro e chamado automático |
| `app/pesquisas.py`, `app/rotas/pesquisas.py` | pesquisa de satisfação semestral: abertura, respostas, NPS e lembrete |
| `app/tarefas.py`, `app/rotas/tarefas.py` | tarefas recorrentes da T.I: próxima data, conclusão com histórico e avisos |
| `app/notificacoes.py`, `app/correio.py` | quem recebe cada aviso e o envio por SMTP em segundo plano |
| `app/rotas/` | páginas: `auth` (login/cadastro), `conta`, `chamados`, `admin` (indicadores, relatório, usuários), `inventario` |
| `app/templates/`, `app/static/` | HTML, CSS e JavaScript (sem build, sem CDN); `tema.js` aplica claro/escuro e a cor |
| `app/temas.py` | temas de cor (cor × intensidade × claro/escuro); gera `static/cores.css` (`python -m app.temas`) |
| `migracoes/` | versões da estrutura do banco (Alembic) |
| `manage.py` | `migrar`, `criar-admin`, `tornar-admin`, `testar-email`, `avisar-semanal`, `avisos-diarios`, `avisos-pesquisa`, `lembrar-avaliacoes`, `verificar-sla` |
| `wsgi.py` | ponto de entrada do Gunicorn |
| `deploy/` | serviço systemd, Nginx, backup e guia de instalação |
| `tests/` | testes, dados de exemplo e modo demonstração |

### Mudar a estrutura do banco

Altere `app/modelos.py` e gere a migração:

```bash
python -m alembic revision --autogenerate -m "descrição da mudança"
python manage.py migrar
```

Setores, categorias de chamado, prioridades, status, tipos de equipamento e situações ficam em listas no início de
`app/modelos.py`. Para incluir ou mudar uma cor do tema, edite `CORES` em `app/temas.py` e rode
`python -m app.temas` (o comando aponta combinações sem contraste; um teste confere o `cores.css`). Quem atende cada setor é definido na tela **Usuários**.

### Arquivos estáticos

Sempre gere o endereço de CSS, JS e imagens com `url_for('static', filename=...)`: o sistema
acrescenta `?v=<data do arquivo>` automaticamente, e assim os navegadores baixam a versão nova
depois de cada atualização (o Nginx guarda esses arquivos em cache por 7 dias).

## Segurança

- Senhas guardadas só como hash (scrypt), mínimo de 8 caracteres com letras e números.
- Permissões verificadas no servidor a cada requisição: conta desativada ou rebaixada perde o acesso na hora.
- Formulários protegidos contra CSRF; cookies `HttpOnly`/`SameSite` (e `Secure` com HTTPS).
- Login bloqueado por 5 minutos após 5 senhas erradas (vale para todos os processos do Gunicorn).
- Anexos: só extensões da lista em `app/anexos.py`, gravados com nome aleatório;
  arquivos que não são imagem ou PDF são sempre baixados, nunca abertos no navegador.
- O sistema sempre mantém pelo menos um administrador ativo.
