# Operação do dia a dia

Como o sistema funciona depois de instalado e o que fazer em cada situação.
A instalação em si está em [INSTALACAO-UBUNTU.md](INSTALACAO-UBUNTU.md).

## Como funciona

```
Navegador  →  Nginx  →  Ticket Manager (Gunicorn)  →  PostgreSQL
                               ↓
                     /var/lib/ticket-manager/anexos
```

- **Nginx** recebe os acessos em `http://IP-DO-SERVIDOR` e repassa ao sistema.
- **Ticket Manager** roda como serviço (`ticket-manager`): liga sozinho quando o servidor
  reinicia e se reinicia sozinho se travar. Não precisa de ninguém logado no servidor.
- **PostgreSQL** guarda contas, chamados, comentários, o inventário e o cadastro dos documentos.
  Os **anexos** e os arquivos dos **documentos** ficam em disco (na pasta de anexos).
- **Backup** automático todo dia às 2h30, guardando 14 dias.

Os usuários não instalam nada: acessam pelo navegador (computador ou celular). No canto da
tela, um botão alterna entre modo claro e escuro e outro (o círculo colorido) escolhe o tema de
cor da tela (Padrão ou 8 cores) e a intensidade, de Suave a Intensa. Cada navegador lembra a
escolha da pessoa.

## Tarefas do administrador (pelo navegador)

| Situação | O que fazer |
|---|---|
| Pessoa nova | Ela mesma cria a conta em **Crie sua conta** na tela de login, ou o admin cadastra (abaixo) |
| Cadastrar alguém que ainda não tem conta | **Usuários** → **+ Cadastrar usuário** → nome, usuário, setor (e-mail opcional). Avise a pessoa: no primeiro acesso ela digita **só o usuário**, clica em **Entrar** e cria a senha (prazo de 7 dias) |
| Alguém vai atender chamados do setor | **Usuários** → **Editar** → confira o **Setor** → marque **Atende chamados** → **Salvar alterações** |
| Alguém deixou de atender | **Editar** → desmarque **Atende chamados** → **Salvar alterações**; os chamados em aberto com ela ficam sem responsável |
| Mudou de setor | **Usuários** → **Editar** → troque o **Setor** → **Salvar alterações** (a pessoa não consegue mudar sozinha) |
| Achar uma conta | **Usuários** → busque por nome, usuário ou e-mail, ou filtre por setor, perfil e situação (os números do topo também filtram) |
| Cadastro com dado errado | **Usuários** → **Editar** → corrija nome, usuário, e-mail, setor, perfil ou telas → **Salvar alterações** (a senha não muda; se trocar o usuário, avise a pessoa) |
| Esqueceu a senha | A pessoa clica em **Solicitar nova senha** no login e o CPD recebe um e-mail (o menu **Usuários** mostra um contador). Confirme com ela → **Usuários** → **Editar** → **Liberar nova senha**. Ela recebe um e-mail com o passo a passo e entra digitando **só o usuário** e cria a senha nova (prazo de 7 dias; vencido, libere de novo) |
| Saiu da empresa | **Usuários** → **Editar** → **Desativar conta** (o acesso é cortado na hora; os chamados dela continuam no histórico) |
| Conta criada por engano ou duplicada | **Editar** → **Desativar conta** → **Apagar usuário**. Só funciona para quem não tem chamados, comentários, anexos nem equipamentos; quem tem continua desativado |
| Liberar uma tela (Documentos, Preventivas, Diagramas, Inventário) | **Usuários** → **Editar** → em **Telas que pode acessar**, marque ou desmarque → **Salvar alterações** (vale no próximo clique da pessoa) |
| Supervisor de um setor | **Usuários** → **Editar** → confira o **Setor** → perfil **Supervisor** → **Salvar alterações** (vê os chamados do setor; as telas extras são marcadas à parte) |
| Outro administrador | **Usuários** → **Editar** → perfil **Administrador** → **Salvar alterações** (vê todos os chamados; o sistema sempre mantém pelo menos um) |
| Mudar o status rápido | Na lista de **Chamados**, troque o status na própria linha (só nos chamados que você atende); salva na hora e manda o mesmo aviso por e-mail |
| Apagar um chamado | Só o administrador: abra o chamado → **Apagar chamado** (permanente) |
| Corrigir um comentário | Só o administrador: no histórico do chamado, **Editar** embaixo do comentário → **Salvar**. Fica escrito "editado por … em …". Registros automáticos (status, encaminhamento) não são editáveis |

A tela **Usuários** é a lista (com a coluna **Telas** de cada um): tudo o que muda numa conta (dados,
setor, perfil, atende chamados, telas, senha, desativar e apagar) fica na tela que abre em **Editar**. O navegador avisa se
você tentar sair dela sem salvar.

Um setor só aparece na tela de novo chamado quando tem pelo menos uma pessoa marcada como
**Atende chamados**.

### Quem vê o quê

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

Para impedir que qualquer pessoa crie conta, defina `cadastro_aberto = false` no
`config.ini` (veja [Mudar a configuração](#mudar-a-configuração)).

## Inventário de TI

Menu **Inventário**, para quem tem a tela liberada no cadastro (apagar equipamento é só do administrador).

| Situação | O que fazer |
|---|---|
| Cadastrar um equipamento | **+ Novo equipamento** → informe o nº de patrimônio que já está na etiqueta, o tipo e o que souber |
| Entregar a alguém | Abra o equipamento → escolha o **Usuário** (o setor dele é preenchido) → **Salvar alterações** |
| Deixar num setor, sem pessoa | Escolha só o **Setor** (ex.: impressora do Fiscal) |
| Voltou para a T.I | **Usuário** = Ninguém, **Setor** = Nenhum, **Situação** = Em estoque |
| Vários iguais (mesmo lote) | Abra um deles → **Clonar**: tipo, marca, modelo, configuração e setor vêm preenchidos; informe patrimônio, série e rede do novo |
| Foi para conserto | **Situação** = Em manutenção |
| Não serve mais | **Situação** = Descartado (sai da lista, mas continua em "Todas as situações" com o histórico) |
| Planilha do inventário | **Exportar Excel** baixa a lista com os filtros aplicados |

Cada cadastro, troca de usuário, setor ou situação e edição fica no **Histórico** do equipamento,
com data e quem fez. Só o administrador pode apagar um equipamento de vez (prefira "Descartado").
Depois de salvar, o sistema volta para a lista. A coluna Patrimônio ordena pelo número (2, 99, 100...).

## Revisão preventiva

Menu **Preventivas** (com as Tarefas da T.I), para quem tem a tela liberada no cadastro.

| Situação | O que fazer |
|---|---|
| Ver o que está vencido | **Preventivas** → clique em **Atrasadas** ou **Vencem em 15 dias** (filtre por setor ou tipo) |
| Fazer a preventiva | **Registrar** na linha do equipamento → marque cada item (ou **Marcar todos como OK** e ajuste o que não estava) → peças, observações e foto, se quiser → **Registrar preventiva** |
| Encontrou um problema | Marque o item como **Problema** e escreva a anotação: o sistema abre um **chamado para a T.I** com os detalhes |
| Mudar a periodicidade ou o checklist de um tipo | **Preventivas** → **Planos e checklists** (só administrador); 0 meses = o tipo não tem preventiva |
| Um equipamento com período diferente | Ficha do equipamento → **Revisão preventiva** → escolha o período ou "Não faz preventiva" |
| Relatório | **Preventivas** → **Relatório de preventivas feitas** → período → **Baixar Excel** |

Só equipamentos **Em uso** entram nas preventivas. A primeira vence um período depois do cadastro;
as seguintes, um período depois da última feita. Tudo fica no histórico do equipamento.

### Tarefas da T.I

**Preventivas** → **Tarefas**: rotinas que se repetem (conferir backup, atualizar servidores, trocar a
senha do Wi-Fi de visitantes, renovar certificado...). Administradores e quem atende a T.I veem,
cadastram e concluem; só o administrador apaga.

| O que fazer | Onde |
|---|---|
| Cadastrar | **+ Nova tarefa** → título, como fazer, repetição (todo mês no dia X, toda semana, a cada N meses ou uma vez só), data de início, responsável (ou toda a T.I) e quantos dias antes avisar |
| Marcar como feita | **Concluir** na linha da tarefa (observação opcional). A próxima data é calculada sozinha; se ficou atrasada, pula para a próxima depois de hoje |
| Ver quem fez e quando | Clique no nome da tarefa → **Histórico** |
| Mudar a data | Edite **A partir de** (ou marque **Recalcular a próxima data**) |

O botão **Tarefas** mostra quantas estão atrasadas ou para hoje. O aviso por e-mail sai no comando
diário abaixo (para o responsável, ou para toda a T.I) enquanto houver tarefa atrasada, do dia ou
no prazo de aviso; as atrasadas também entram no e-mail semanal do CPD.

### Pesquisa de satisfação da T.I

Abre sozinha em **1º de junho e 1º de dezembro**, fica aberta **30 dias** e vai para todas as contas
ativas fora da T.I: convite por e-mail, aviso "✎ Pesquisa" no topo do sistema e **lembrete a cada 6 dias**
para quem ainda não respondeu (inclusive no fim de semana: na segunda a pessoa vê). Quem faz isso é o
comando `avisos-pesquisa`, que roda **todo dia** às 8h, no cron do `ticketapp`:

```
0 8 * * * cd /opt/ticket-manager && TICKET_MANAGER_CONFIG=/etc/ticket-manager/config.ini .venv/bin/python manage.py avisos-pesquisa
```

 É
identificada e só o administrador vê o resultado: **Indicadores → Qualidade → Pesquisas de satisfação** (nota média, NPS,
gráficos, respostas com nome e comentário, Excel e PDF). Lá também dá para **abrir uma pesquisa agora**
ou **encerrar antes do prazo**. Meses, prazo e intervalo dos lembretes ficam em `MESES`, `PRAZO_DIAS` e
`INTERVALO_LEMBRETE_DIAS` em `app/pesquisas.py`.

### Lembrete de avaliação (sextas)

**Toda sexta às 9h**, quem tem chamado encerrado e ainda sem avaliação recebe **um e-mail com a lista de
todos eles** e o botão **Avaliar agora**. Continua recebendo nas sextas seguintes até avaliar. Os
chamados encerrados no próprio dia ficam para a semana seguinte. No sistema, enquanto houver
pendente, aparece **★ Avaliar** no topo. Agende no cron do usuário do serviço
(`sudo crontab -u ticketapp -e`):

```
0 9 * * 5 cd /opt/ticket-manager && TICKET_MANAGER_CONFIG=/etc/ticket-manager/config.ini .venv/bin/python manage.py lembrar-avaliacoes
```

### Avisos diários (tarefas da T.I)

O comando diário manda os avisos das **Tarefas da T.I**. Agende de segunda a sexta às 8h, no mesmo cron:

```
0 8 * * 1-5 cd /opt/ticket-manager && TICKET_MANAGER_CONFIG=/etc/ticket-manager/config.ini .venv/bin/python manage.py avisos-diarios
```

### Alertas de SLA (a cada 15 minutos)

O SLA dos chamados da T.I (veja docs/SLA.md) avisa por e-mail em dois momentos:

- quando **75% do prazo** foi usado, avisa o responsável;
- quando o prazo **estoura**, avisa o responsável e o CPD.

A verificação é leve. Agende a cada 15 minutos no expediente, no cron do usuário do serviço
(`sudo crontab -u ticketapp -e`):

```
*/15 7-17 * * 1-5 cd /opt/ticket-manager && TICKET_MANAGER_CONFIG=/etc/ticket-manager/config.ini .venv/bin/python manage.py verificar-sla
```

O comando não imprime nada quando não há alerta. As metas ficam em **Indicadores → SLA → Metas de SLA**.

### E-mail semanal (preventivas, contratos e tarefas)

Agende o resumo semanal ao CPD no cron do usuário do serviço:

```bash
sudo crontab -u ticketapp -e
```

Adicione a linha abaixo e salve (toda segunda-feira às 7h):

```
0 7 * * 1 cd /opt/ticket-manager && TICKET_MANAGER_CONFIG=/etc/ticket-manager/config.ini .venv/bin/python manage.py avisar-semanal
```

Para testar na hora:

```bash
cd /opt/ticket-manager
sudo -u ticketapp TICKET_MANAGER_CONFIG=/etc/ticket-manager/config.ini .venv/bin/python manage.py avisar-semanal
```

O e-mail vai para o `avisos_cpd` do `config.ini` (em branco, para o `remetente`) e só é enviado
quando há preventivas atrasadas ou vencendo nos próximos 15 dias, ou contratos vencendo nos próximos
30 dias ou vencidos há até 60, ou tarefas da T.I atrasadas. (Se o cron ainda usa `avisar-preventivas`, o nome antigo, continua
funcionando e manda o mesmo e-mail.)

## ITIL e governança

Em **Preventivas** → botão **ITIL**, para quem tem a tela Preventivas (cadastrar, editar e apagar é do administrador).

| Situação | O que fazer |
|---|---|
| Publicar um guia (admin) | **ITIL** → **+ Novo guia** → título, categoria, resumo (opcional), o texto e/ou um arquivo → **Cadastrar** |
| Formatar o texto | `# Título`, `## Subtítulo`, `- item`, `1. passo`, `**negrito**`, `> destaque`; links `https://` ficam clicáveis (ajuda em **Como formatar o texto**, embaixo do campo) |
| Trocar ou tirar o arquivo (admin) | Abra o guia → **Editar** → escolha outro arquivo, ou marque **Remover o arquivo** → **Salvar alterações** |
| Achar um guia | Busque por palavra (procura também dentro do texto) ou clique na categoria |

## Diagramas

Menu **Diagramas**, para quem tem a tela liberada no cadastro (enviar e editar é do administrador).

| Situação | O que fazer |
|---|---|
| Publicar um diagrama (admin) | No draw.io: **Arquivo → Exportar como → SVG**, marcando **Incluir uma cópia do meu diagrama** (gera um `.drawio.svg`, que é imagem e editável ao mesmo tempo). No sistema: **+ Novo diagrama** → título → envie o arquivo |
| Atualizar o desenho | **Baixar editável** → abra no draw.io → altere → exporte de novo → **Editar** → troque a imagem |
| Ver em detalhe | Botões de zoom, **Ctrl + rolagem do mouse** ou **Abrir em nova aba**; arraste para mover |

Os arquivos ficam no servidor (pasta dos anexos) e entram no backup. Não coloque diagramas da rede
no GitHub: eles mostram IPs e a estrutura interna.

## Documentos

Menu **Documentos**, para quem tem a tela liberada no cadastro: termos, regras, procedimentos
e formulários internos.

| Situação | O que fazer |
|---|---|
| Publicar um documento (admin) | **+ Novo documento** → título, categoria, descrição (opcional) e o arquivo → **Cadastrar** |
| Saiu uma nova versão (admin) | **Editar** → escolha o arquivo novo em **Trocar o arquivo** → **Salvar alterações** (o antigo é apagado) |
| Tirar do ar (admin) | **Editar** → **Apagar documento** |
| Consultar | Clique no título (PDF e imagens abrem no navegador) ou em **Baixar** |

Arquivos aceitos: PDF, Word, Excel, PowerPoint, texto e imagens, até o limite `anexo_max_mb` do
`config.ini` (padrão 10 MB). Os arquivos ficam na pasta de anexos e entram no backup junto com eles.

## Indicadores e relatório

- **Indicadores** (antigo Painel): abas Visão geral, SLA, Demanda e Qualidade. O quadro
  **Atenção agora** mostra o que precisa de ação hoje. Números do setor (ou de todos, para o admin, com
  filtro de setor) do mês vigente, de outro mês escolhido no filtro ou do ano inteiro: em aberto, sem responsável, abertos e encerrados no período e o **tempo
  médio até encerrar** (ex.: "3 h 20 min", "2 d 4 h"). Os gráficos levam à lista já filtrada.
- **Relatório:** botão **Relatório** na tela de Indicadores (já vem com o período e o setor de lá).
  Chamados abertos num período, em **Excel** ou **PDF**.

## Comandos úteis no servidor

| Para | Comando |
|---|---|
| Ver se está rodando | `sudo systemctl status ticket-manager --no-pager` |
| Reiniciar | `sudo systemctl restart ticket-manager` |
| Ver erros recentes | `sudo journalctl -u ticket-manager -n 50 --no-pager` |
| Acompanhar em tempo real | `sudo journalctl -u ticket-manager -f` (Ctrl+C para sair) |
| Ver o IP do servidor | `hostname -I` |
| Espaço em disco | `df -h /` |
| Tamanho dos anexos | `sudo du -sh /var/lib/ticket-manager/anexos` |

## Atualizar o sistema

Quando houver alteração no código (enviada ao GitHub com `git push`):

```bash
cd /opt/ticket-manager
sudo git pull
sudo .venv/bin/pip install -r requirements.txt
sudo -u ticketapp TICKET_MANAGER_CONFIG=/etc/ticket-manager/config.ini .venv/bin/python manage.py migrar
sudo systemctl restart ticket-manager
```

Os dados não se perdem: `migrar` só ajusta a estrutura do banco quando necessário, e pode ser
rodado sempre, mesmo quando não há mudança no banco.

- Se a atualização trouxer uma opção nova de configuração, ela aparece no `config.example.ini`;
  copie para o `/etc/ticket-manager/config.ini` só se quiser usar (sem ela vale o padrão).
- Se mudou algum arquivo de `deploy/` (serviço ou Nginx), o aviso vem junto com a atualização.
- Os navegadores pegam o visual novo sozinhos (não precisa de Ctrl+F5).

## Mudar a configuração

```bash
sudo nano /etc/ticket-manager/config.ini
sudo systemctl restart ticket-manager
```

| Seção | Opção | Para que serve |
|---|---|---|
| `[banco]` | `url` | endereço e senha do PostgreSQL |
| `[servidor]` | `secret_key` | chave que protege as sessões (não compartilhe; trocar desconecta todo mundo) |
| | `anexos_pasta`, `anexo_max_mb` | onde ficam os anexos e o tamanho máximo de cada um |
| | `sessao_horas` | depois de quantas horas a pessoa precisa entrar de novo |
| | `cadastro_aberto` | `false` impede que novas pessoas criem conta sozinhas |
| | `atras_de_proxy`, `cookie_seguro` | `true` com Nginx na frente / com HTTPS |
| `[email]` | ver [Avisos por e-mail](#avisos-por-e-mail) | servidor SMTP dos avisos |

## Avisos por e-mail

O sistema manda e-mail quando:

| Acontece | Quem recebe |
|---|---|
| Chamado aberto | o funcionário escolhido |
| Chamado encaminhado | o novo responsável |
| Comentário | quem abriu e o responsável |
| Mudança de status | quem abriu |
| Chamado encerrado | quem abriu (com link para avaliar) |

| Conta nova criada na tela de login | o CPD: `avisos_cpd` do `config.ini` (em branco, o `remetente`) |
| Pedido de nova senha (tela de login) | o CPD (mesmo endereço) |

Ninguém recebe aviso da própria ação, e contas desativadas não recebem nada.
O e-mail é obrigatório no cadastro; quem tinha conta sem e-mail (ou foi cadastrado pelo admin sem
e-mail) é levado a preencher no próximo acesso.

### Configurar

1. Crie (ou peça ao responsável pelo e-mail da empresa) uma conta só para o sistema,
   por exemplo `chamados@suaempresa.com.br`, e anote a senha.
2. Copie a seção `[email]` do `config.example.ini` para o `config.ini` do servidor, se ainda não
   estiver lá, e preencha:

   ```bash
   sudo nano /etc/ticket-manager/config.ini
   ```

   ```ini
   [email]
   host = smtp.office365.com          ; servidor SMTP do seu provedor (veja a tabela abaixo)
   porta = 587
   seguranca = starttls               ; starttls, ssl ou nenhuma
   usuario = chamados@suaempresa.com.br
   senha = SENHA_DA_CONTA
   remetente = chamados@suaempresa.com.br
   nome = Ticket Manager
   url_site = http://IP-OU-NOME-DO-SERVIDOR
   avisos_cpd = cpd@suaempresa.com.br     ; recebe contas novas e pedidos de nova senha (vazio = remetente)
   ```

3. Teste e reinicie:

   ```bash
   cd /opt/ticket-manager
   sudo -u ticketapp TICKET_MANAGER_CONFIG=/etc/ticket-manager/config.ini .venv/bin/python manage.py testar-email seu@email.com.br
   sudo systemctl restart ticket-manager
   ```

### Servidor de e-mail interno (da própria empresa)

Pergunte ao responsável pelo servidor de e-mail:

1. **Qual o endereço** do servidor (ex.: `mail.suaempresa.local` ou um IP).
2. **Se aceita envio sem senha** vindo do servidor do Ticket Manager (*relay* interno) ou se precisa de usuário e senha.
3. **Se o certificado é próprio** (autoassinado ou de uma autoridade interna da empresa).

Para descobrir sozinho quais portas estão abertas, rode no servidor do Ticket Manager
(troque `mail.suaempresa.local` pelo endereço do servidor de e-mail):

```bash
for p in 25 587 465; do nc -zv -w 3 mail.suaempresa.local $p; done
```

Configurações mais comuns num servidor interno:

```ini
; Envio sem senha pela rede interna (relay)
host = mail.suaempresa.local
porta = 25
seguranca = nenhuma
usuario =
senha =

; Envio com senha
host = mail.suaempresa.local
porta = 587
seguranca = starttls
usuario = chamados@suaempresa.com.br
senha = SENHA_DA_CONTA
```

Se o `testar-email` der **`CERTIFICATE_VERIFY_FAILED`**, o servidor usa certificado próprio.
O jeito seguro é salvar o certificado dele e informar em `ca_arquivo`:

```bash
# porta 587 (starttls); para a porta 465 (ssl), tire o "-starttls smtp" e troque a porta
openssl s_client -starttls smtp -connect mail.suaempresa.local:587 -showcerts </dev/null 2>/dev/null \
  | sudo sh -c 'sed -n "/BEGIN CERTIFICATE/,/END CERTIFICATE/p" > /etc/ticket-manager/certificado-email.crt'
sudo chmod 644 /etc/ticket-manager/certificado-email.crt
```

```ini
ca_arquivo = /etc/ticket-manager/certificado-email.crt
```

Se a empresa tiver uma autoridade certificadora própria, prefira o certificado dela (peça ao TI) ao
salvo pelo comando acima. Em último caso, `verificar_certificado = false` aceita qualquer
certificado; funciona, mas perde a proteção contra alguém se passar pelo servidor de e-mail.

O `host` precisa ser o **mesmo nome que está no certificado**. Se o certificado é de
`mail.suaempresa.local`, use esse nome, não o IP. Se o nome não resolve no servidor do Ticket
Manager, acrescente uma linha em `/etc/hosts`: `192.168.0.10  mail.suaempresa.local`.

### Provedores externos

| Provedor | host | porta | seguranca |
|---|---|---|---|
| Microsoft 365 / Outlook | `smtp.office365.com` | 587 | `starttls` |
| Google Workspace / Gmail | `smtp.gmail.com` | 587 | `starttls` (senha de app) |
| Locaweb | `email-ssl.com.br` | 465 | `ssl` |
| HostGator / cPanel | `mail.seudominio.com.br` | 465 | `ssl` |

Se o `testar-email` falhar:

| Mensagem | O que fazer |
|---|---|
| `SMTPAuthenticationError` | Usuário ou senha errados. No Microsoft 365, o administrador precisa liberar "SMTP autenticado" para a conta; no Google, use uma "senha de app". |
| `ConnectionRefusedError` / `timed out` | `host` ou `porta` errados, ou o provedor/firewall bloqueia a saída nessa porta. |
| `SSL` / `WRONG_VERSION_NUMBER` | Troque `seguranca`: porta 465 usa `ssl`, porta 587 usa `starttls`, porta 25 geralmente `nenhuma`. |
| `CERTIFICATE_VERIFY_FAILED` | Certificado próprio do servidor: veja "Servidor de e-mail interno" acima (`ca_arquivo`). |
| `hostname mismatch` / `doesn't match` | O `host` não é o nome que está no certificado: use o nome do certificado (e `/etc/hosts`, se preciso). |
| `SMTPRecipientsRefused` / `Relay access denied` | O servidor não aceita envio sem senha deste computador: use usuário e senha, ou peça ao TI para liberar o IP do servidor do Ticket Manager. |
| `STARTTLS extension not supported` | O servidor não oferece criptografia nessa porta: use `seguranca = nenhuma` (só dentro da rede interna). |
| `SMTPSenderRefused` | O `remetente` precisa ser a mesma conta do `usuario` (ou uma que ela possa usar). |

Se um aviso não chegar depois de configurado, o motivo aparece no log:
`sudo journalctl -u ticket-manager -n 50 --no-pager | grep -i e-mail`.

## Backup

- **Onde:** `/var/backups/ticket-manager` (só o root lê).
- **Arquivos:** `banco_DATA.dump` (banco) e `anexos_DATA.tar.gz` (anexos), um par por dia.
- **Conferir:** `sudo ls -lh /var/backups/ticket-manager` — deve haver arquivos de hoje (ou de ontem, antes das 2h30).
- **Rodar agora:** `sudo bash /opt/ticket-manager/deploy/backup.sh`

### Cópia para o NAS (backup diário e logs semanais)

Segue o padrão da IT "Cópia semanal de logs para o NAS", o mesmo usado no dc01 e no emailproxy.
São dois scripts, copiados para `/usr/local/bin` no servidor:

| Script | Quando | O que faz | Pasta no NAS | Registro |
|---|---|---|---|---|
| `deploy/copia-logs-nas.sh` | Domingo, 6h45 | Script padrão da IT, com `PASTAS` de servidor web e banco: `auth.log*`, `nginx` e `postgresql`, mais o journal da semana | `cpd-log/<servidor>` | `/var/log/copia-logs-nas.log` |
| `deploy/copia-backup-nas.sh` | Todo dia, 3h00 (depois do `backup.sh` das 2h30) | Envia `banco_*.dump` e `anexos_*.tar.gz` com o `.sha256`. **Lê de volta do NAS, confere o hash e só então apaga do servidor.** Se falhar, o arquivo fica para a próxima execução. | `cpd-backup/<servidor>` | `/var/log/copia-backup-nas.log` |

O backup vai para uma pasta própria (`cpd-backup`), com um usuário próprio, porque contém os dados
dos chamados e os anexos. Os backups com mais de 90 dias são apagados do NAS (`RETENCAO_DIAS` no
script; 0 = nunca).

**Instalação (uma vez):**

```bash
sudo apt install -y cifs-utils
sudo install -m 700 /opt/ticket-manager/deploy/copia-logs-nas.sh /usr/local/bin/
sudo install -m 700 /opt/ticket-manager/deploy/copia-backup-nas.sh /usr/local/bin/
sudo nano /usr/local/bin/copia-logs-nas.sh      # NAS_IP
sudo nano /usr/local/bin/copia-backup-nas.sh    # NAS_IP e COMPART
```

Crie as credenciais, uma para cada pasta, no formato `username=...` e `password=...`, sem espaços
ao redor do `=`:

```bash
sudo nano /root/.cred-nas-logs       # usuário cpd-log
sudo nano /root/.cred-nas-backup     # usuário da pasta de backup
sudo chmod 600 /root/.cred-nas-logs /root/.cred-nas-backup
```

Teste à mão:

```bash
sudo /usr/local/bin/copia-logs-nas.sh
sudo /usr/local/bin/copia-backup-nas.sh
sudo ls -lh /var/backups/ticket-manager     # os backups enviados somem daqui
```

Agende no cron do root:

```bash
(sudo crontab -l 2>/dev/null; echo "45 6 * * 0 /usr/local/bin/copia-logs-nas.sh >> /var/log/copia-logs-nas.log 2>&1"; echo "0 3 * * * /usr/local/bin/copia-backup-nas.sh >> /var/log/copia-backup-nas.log 2>&1") | sudo crontab -
sudo crontab -l
```

Para acompanhar:

```bash
sudo tail -3 /var/log/copia-logs-nas.log
sudo tail -5 /var/log/copia-backup-nas.log
```

**Restaurar a partir do NAS:** copie o `banco_...dump` e o `anexos_...tar.gz` da pasta
`cpd-backup/<servidor>` para `/var/backups/ticket-manager/` e siga "Restaurar um backup" abaixo.
Antes, confira o arquivo com `sha256sum -c arquivo.sha256`.

**Atualização:** depois de um `git pull` que mude os scripts, copie-os de novo para `/usr/local/bin`
e ajuste outra vez o `NAS_IP` (e o `COMPART`).

### Copiar para fora do servidor (manual)

Os backups ficam no mesmo disco do servidor; copie-os regularmente para outro lugar.
Para levar o mais recente para o seu computador (ex.: com WinSCP ou `scp`):

```bash
sudo bash -c 'cd /var/backups/ticket-manager && cp "$(ls -t banco_* | head -1)" "$(ls -t anexos_* | head -1)" "$1"' _ "$HOME"
sudo chown $USER ~/banco_* ~/anexos_*
```

Depois de copiar, apague do seu home: `rm ~/banco_* ~/anexos_*`.

### Restaurar um backup

Isso **substitui** os dados atuais pelos do backup.

```bash
sudo systemctl stop ticket-manager

# banco (troque pelo nome do arquivo)
sudo bash -c "sudo -u postgres pg_restore --clean --if-exists -d ticket_manager \
    < /var/backups/ticket-manager/banco_AAAAMMDD_HHMM.dump"

# anexos
sudo tar -xzf /var/backups/ticket-manager/anexos_AAAAMMDD_HHMM.tar.gz -C /var/lib/ticket-manager
sudo chown -R ticketapp:ticketapp /var/lib/ticket-manager

sudo systemctl start ticket-manager
```

## Se algo der errado

| Sintoma | O que verificar |
|---|---|
| Página não abre | O servidor está ligado? `sudo systemctl status nginx ticket-manager --no-pager` |
| Visual antigo ou botão que não responde depois de atualizar | Recarregue com **Ctrl+F5** (só pode acontecer com quem abriu o sistema antes da atualização que passou a versionar os arquivos) |
| Menu (Documentos, Preventivas, Diagramas, Inventário) não aparece | **Usuários** → **Editar** → marque a tela em **Telas que pode acessar** |
| `502 Bad Gateway` | Serviço parado ou com erro: veja os erros com `journalctl` (tabela acima) |
| Ninguém consegue entrar como administrador | `sudo -u ticketapp TICKET_MANAGER_CONFIG=/etc/ticket-manager/config.ini .venv/bin/python manage.py tornar-admin LOGIN` (dentro de `/opt/ticket-manager`) |
| Disco cheio | `df -h /`; anexos antigos e backups ocupam espaço |
