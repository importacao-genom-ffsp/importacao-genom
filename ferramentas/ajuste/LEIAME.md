# Ajuste de arquivos não lidos — roteiro da verificação automática

Este roteiro é seguido pela verificação automática do Claude. O administrador (Gabriel, setor 612010) faz tudo pela aba **Arquivos** do app Estoque FFSP (estoque-ffsp.github.io). Ninguém fala com o Claude pelo chat. **Nunca** publique nada no HTML oficial sem a validação dele no app.

## Onde está cada coisa
- Supabase, projeto `hrqsohrhebynjsnmxjkb`. Use a ferramenta de SQL do Supabase.
  - `arquivos_recebidos`: id, criado_em, nome, caminho (no bucket `arquivos-nao-lidos`), erro, setor, cliente, status, solicitado_em, aprovado_em.
  - `arquivo_log`: o histórico que aparece no app (arquivo_id, em, autor = sistema|administrador|claude, texto, imagens).
  - Token das ferramentas: `select v from app_secrets where k = 'claude_ajuste_token'`. Exporte como `AJUSTE_TOKEN`. Nunca o escreva em arquivos, commits ou mensagens.
- HTML de importação: repositório `importacao-genom-ffsp/importacao-genom`, arquivo `index.html` (branch `main` = site oficial, publicado pelo GitHub Pages).
- Ferramentas: esta pasta (`ferramentas/ajuste/`).

## Status
`novo` → (Gabriel toca em Ajustar) `ajuste_solicitado` → (você começa) `em_ajuste` → (você entrega) `aguardando_validacao`
→ Gabriel toca em **Validar** → `aprovado` → (você publica) `validado`.
Se Gabriel tocar em **Pedir correção**, volta para `ajuste_solicitado`, com o texto dele no log ("Pediu correção: …").

## 1. Ver se há trabalho
```sql
select id, status, nome, cliente, setor, erro, caminho from arquivos_recebidos
 where status in ('ajuste_solicitado','aprovado') order by id;
```
Se não houver nenhum, termine sem fazer mais nada e sem mandar mensagem.
Se houver um `em_ajuste` com `solicitado_em` mais antigo que 2 horas (uma verificação anterior caiu), trate-o como `ajuste_solicitado`.

## 2. Ajustar (status `ajuste_solicitado`)
1. Marque que começou:
   `update arquivos_recebidos set status='em_ajuste' where id=N and status='ajuste_solicitado' returning id;`
   Se não voltar nenhuma linha, outra verificação já pegou esse arquivo: pule.
   `insert into arquivo_log(arquivo_id, autor, texto) values (N, 'claude', 'Comecei o ajuste.');`
2. Leia o log do arquivo (`select autor, texto from arquivo_log where arquivo_id=N order by em`). As observações e os pedidos de correção do Gabriel estão ali e mandam no ajuste.
3. Prepare o ambiente: clone o repositório (se precisar, peça acesso com push ao repositório), entre em `ferramentas/ajuste`, rode `npm install` e confira que o Playwright com Chromium funciona em Python.
4. Baixe o arquivo: `AJUSTE_TOKEN=... python3 baixar_arquivo.py "<caminho>" original.<ext>` (pasta própria, fora do repositório).
   Se a rede bloquear `hrqsohrhebynjsnmxjkb.supabase.co`, registre no log que o acesso ao banco está bloqueado nas configurações de rede, volte o status para `ajuste_solicitado` e termine.
5. Reproduza: `python3 testar_leitura.py ../../index.html original.<ext> saida_antes`. Veja `resultado.json` (erros do console, status e colunas lidas).
6. Corrija **só** a leitura desse formato no `index.html`, numa branch `ajuste-N` (use a que já existe, se houver). Não mude nada que afete outros formatos. Prefira consertar o leitor do formato a criar um leitor novo.
   Regras de leitura: EAN com 13 dígitos (tire o zero à esquerda de EAN com 14 dígitos); quantidade inteira; o CNPJ do cliente vem do arquivo e, se não houver, o HTML pede ao representante.
7. Teste de novo (`saida_depois`) e compare item por item com o arquivo original: EAN, quantidade e quantidade de itens. Se não bater, continue corrigindo.
8. Faça o commit na branch `ajuste-N` e dê push **só da branch** (nunca na main nesta etapa).
9. Gere os prints: `python3 print_original.py original.<ext> 1_arquivo.png` e use `saida_depois/html.png` como `2_html.png`. Abra as imagens para conferir que estão legíveis. **Não** coloque prints nem arquivos de cliente no repositório, porque ele é público.
10. Escreva `texto.txt` em português, curto e direto, para o Gabriel: a causa do erro; o que foi corrigido; o resultado (X de Y itens, nº do pedido/OS, CNPJ lido ou "a informar"); a lista resumida de produto e quantidade; os pontos de atenção (item fora da tabela Genom, quantidade estranha, item que não deu para ler). Não use termos técnicos.
11. Entregue: `AJUSTE_TOKEN=... python3 enviar_ajuste.py N texto.txt 1_arquivo.png 2_html.png`. Isso marca `aguardando_validacao` e avisa o Gabriel no celular.
12. Se não conseguir ajustar, registre no log o motivo em linguagem simples, volte o status para `novo` e mande um aviso com
    `insert into alertas(setor, titulo, corpo) values ('612010', '⚠️ Não consegui ajustar o arquivo nº N', '<motivo curto>'); select chamar_avisos();`

## 3. Publicar (status `aprovado`)
1. No repositório: `git fetch --depth=50 origin main ajuste-N`, `git checkout main`, `git merge --ff-only origin/main` e depois `git merge --no-edit origin/ajuste-N`. Se der conflito, resolva mantendo as duas mudanças e teste de novo com `testar_leitura.py`.
2. Rode `testar_leitura.py` na main com o arquivo original, para confirmar que a leitura continua igual à validada.
3. Faça `git push origin main` e tente apagar a branch (`git push origin --delete ajuste-N`; se falhar, ignore).
4. Rode `select validar_arquivo(N);`. Isso marca `validado`, registra no log e avisa o setor que enviou ("✅ Leitura ajustada…").
5. Se a publicação falhar, não rode `validar_arquivo`. Registre o motivo no log e mande um aviso ao 612010.

## Commits
Mensagem em português, dizendo o número do arquivo e o formato. Termine com a linha `Co-Authored-By: Claude <noreply@anthropic.com>`.
