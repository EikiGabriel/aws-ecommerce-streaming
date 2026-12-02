# PLAN.md — Pipeline de Dados na AWS (batch + streaming)

> Projeto de estudo com dados sintéticos (ShadowTraffic + API pública do BCB).
> Objetivo duplo: portfólio no GitHub e preparação para entrevista (Glue, Athena, S3).
> Status: **rascunho v3 aguardando aprovação**.

---

## 1. Como vamos trabalhar

**Você cria os recursos pelo console da AWS; eu guio.** Para cada recurso:
1. Explico o que é e o equivalente no Azure/Databricks.
2. Digo o custo estimado antes de você clicar em "Create".
3. Passo o caminho exato (menu → tela → campo → valor), incluindo as **tags** `project=aws-ecommerce-streaming` e `owner=gabriel`.
4. Mostro onde ver o recurso depois (console, métricas, logs).
5. Validamos juntos (no console ou no **CloudShell**, o terminal Linux do próprio console).
6. Registro o passo a passo em `docs/console/bloco-N.md`, que vira um runbook do portfólio.

**Ver a mesma tela:** posso abrir o console da AWS no navegador integrado deste app. **Você** faz o login (eu nunca digito senha nem código MFA) e eu leio a tela para conferir o que você vê. Assim, se a interface estiver diferente do que eu descrevi, ajusto as instruções. Isso é opcional: também dá para você me mandar prints.

**Divisão de papéis:**

| Quem | O quê |
|---|---|
| Você, no console da AWS | cria e configura todos os recursos e roda as validações no CloudShell |
| Eu, no repositório | escrevo o código (Lambdas, scripts do Glue, SQL, ASL da Step Functions, configs do ShadowTraffic), os testes, os docs e os runbooks; faço os commits |
| Você, no console | cola ou faz upload do código que escrevi (editor da Lambda, editor de script do Glue, upload no S3) |
| GitHub Actions | roda `ruff`, `pytest` (com PySpark) e `gitleaks` a cada push |

**Nada é processado no seu computador.** Localmente só existem o `git` (já instalado) e o `gitleaks`, um binário pequeno que verifica segredos antes do push.

---

## 2. Onde cada coisa roda

| O que | Onde |
|---|---|
| Geração de dados (ShadowTraffic) | ECS Fargate (task sob demanda) |
| Ingestão PTAX e recebimento do streaming | Lambda |
| Transformações PySpark | Glue 6.0 (inclusive o desenvolvimento) |
| Consultas | Athena |
| Comandos de validação | CloudShell (grátis, dentro do console) |
| Testes e lint | GitHub Actions |

---

## 3. Decisões de arquitetura (propostas)

| Tema | Decisão | Por quê |
|---|---|---|
| Região | `sa-east-1` — São Paulo (confira o seletor no canto superior direito **sempre**) | o erro mais comum no console é criar recurso na região errada |
| Buckets | `aws-data-pipeline-data-<account-id>-sa-east-1-an` (prefixos `raw/`, `silver/`, `gold/`, `quarantine/`, `dq_results/`, `_state/`) e `aws-data-pipeline-athena-<account-id>-sa-east-1-an`, no **account regional namespace** | o nome fica reservado à conta (ninguém recria um bucket apagado); grátis |
| Formato de tabela | Apache Iceberg **v2** (Glue 6.0, parâmetro `--datalake-formats iceberg`, `format-version = 2`) | gap a cobrir; o Athena não lê Iceberg v3, padrão do Glue 6.0 |
| Catálogo | Glue Data Catalog: `db_raw`, `db_silver`, `db_gold` | um database por camada |
| ShadowTraffic | ECS Fargate (0,5 vCPU / 1 GB) na VPC default com IP público (sem NAT) | roda na AWS por centavos |
| Credenciais do ShadowTraffic | **task role** só com `s3:PutObject` em `raw/*`; licença no Secrets Manager | substitui o usuário IAM com chave (**aprovado**; se a conexão `s3` do ShadowTraffic exigir chave explícita, volta o usuário IAM restrito a `raw/*`) |
| Lógica de transformação | funções puras em `glue_jobs/lib/`, testadas no CI | testável sem AWS |
| Incremental da silver | Glue Job Bookmarks + `MERGE INTO` por chave | equivalente ao checkpoint do Auto Loader |
| Eventos atrasados | MERGE pela chave usando `event_time` | a partição do Firehose é por hora de chegada |
| Data Quality | `EvaluateDataQuality` dentro do job silver, com resultados em `dq_results/` | evita um segundo job pago |
| Gold / SCD 2 | Glue Job PySpark (`MERGE INTO` Iceberg); consultas no Athena (`sql/`) | SCD 2 testável |
| Streaming | ShadowTraffic → `webhook` → Lambda Function URL (token no header) → Firehose Direct PUT → `raw/transacoes/` com `!{timestamp:...}` | sem dynamic partitioning |
| Silver do streaming | micro-batch com o mesmo job agendado | Glue Streaming fica ligado o tempo todo |
| Segredos | Secrets Manager (excluir com "sem período de recuperação" no teardown) | paralelo com Key Vault |
| Orquestração | Step Functions Standard + EventBridge Scheduler | MWAA fora |
| Alertas | EventBridge → SNS e-mail | |
| Logs | CloudWatch com retenção de 7 dias (o padrão do console é "nunca expira": precisa mudar) | |
| IaC | **Terraform depois do console**: no Bloco 8 importamos o que você criou à mão (`import` + `-generate-config-out`) | aprende o console primeiro e ainda cobre o gap de IaC |

---

## 4. Blocos

Em **todo** bloco: guia no console → validação → commit (Conventional Commits) → `docs/console/bloco-N.md` → `docs/aws_vs_azure.md` → 2–3 perguntas em `docs/interview_notes.md` (só local, fora do git) → o que aprendi + custo acumulado (Billing → Bills / Cost Explorer) → perguntar se desligamos e apagamos o que custa.

### Bloco 0 — Conta, acesso e repositório (US$ 0)
- [ ] Root com MFA; nunca usar root no dia a dia.
- [x] **Usuário IAM administrador com MFA** (`gabriel-admin`, no grupo `admins` com `AdministratorAccess`), usado no dia a dia. **Não usamos o IAM Identity Center:** ele exige uma AWS Organization, e entrar numa Organization tira a conta do *Free plan* automaticamente, fazendo perder os créditos.
- [x] Plano da conta: **Free plan**, com ~US$ 100 em créditos. O Free plan vence em 6 meses; a conta fecha se não for atualizada para Paid.
- [x] Abrir o CloudShell e rodar `aws sts get-caller-identity`.
- [x] Repositório: você cria pelo site do GitHub; eu faço `git init`, `.gitignore` (antes do 1º commit), estrutura, README honesto e o primeiro push.
- **Pronto quando:** `aws sts get-caller-identity` no CloudShell mostra `user/gabriel-admin` (não o root) e o repositório existe.

### Bloco 1 — Guardrails (< US$ 0,05)
- [x] Billing → Budgets: US$ 15/mês, alertas em US$ 5, 10 e 15, **sem contar créditos**.
- [x] Billing preferences: alertas de Free Tier/créditos por e-mail.
- [x] S3: os dois buckets (Block Public Access ligado, SSE-S3, tags), lifecycle de 7 dias em `athena-results/`.
- [x] Athena: workgroup `aws-data-pipeline` com limite de 1 GB por query e local de resultados forçado.
- [x] Glue: databases `db_raw`, `db_silver`, `db_gold`.
- [x] Resource Groups & Tag Editor: busca por `project=aws-ecommerce-streaming`, que vai ser o nosso "inventário".
- **Pronto quando:** budget ativo e os recursos aparecem no Tag Editor.

### Bloco 2 — Batch com ShadowTraffic no Fargate (< US$ 0,20)
- [ ] Ler a documentação atual da conexão `s3` e de como passar a config ao container.
- [ ] Eu escrevo os geradores de `clientes` e `produtos`, com mudanças de cadastro para o SCD 2.
- [ ] No console: segredo da licença, IAM roles (task role e execution role), log group de 7 dias, cluster ECS, task definition, "Run task".
- **Pronto quando:** arquivos em `raw/clientes/` e `raw/produtos/` e uma amostra aberta (S3 → objeto → *Query with S3 Select* ou CloudShell).

### Bloco 3 — Lambda PTAX (< US$ 0,01)
- [ ] Eu escrevo a Lambda (API OData do BCB, paginação, retry com backoff, incremental via `_state/ptax.json`) e os testes.
- [ ] No console: role própria, função Python 3.11, upload do código, variáveis de ambiente, retenção do log, "Test".
- **Pronto quando:** o teste grava JSON e a 2ª execução não duplica datas.

### Bloco 4 — Silver (US$ 0,50–1,50)
- [ ] Eu escrevo `silver_cadastros.py`, `silver_transacoes.py` e as funções puras com testes.
- [ ] No console: role do Glue, job no Glue Studio (script editor), Glue 6.0 (Spark 4.1, ANSI ligado), G.1X, 2 workers, timeout 10, retries 0, bookmarks, `--datalake-formats iceberg`; regras de Data Quality.
- [ ] Ver execução, logs e resultados de DQ no console.
- **Pronto quando:** consulta no Athena mostra a silver sem duplicados e a quarentena com os inválidos.

### Bloco 5 — Gold (US$ 0,30–1,00)
- [ ] Eu escrevo `gold_star_schema.py` (SCD 2 em `dim_cliente`, `dim_produto`, `dim_data`, `dim_cambio`, `fato_transacoes`) e as consultas de `sql/`.
- [ ] No console: job gold e as consultas salvas no Athena (*Saved queries*).
- **Pronto quando:** `dim_cliente` mostra histórico e as consultas de `sql/` rodam.

### Bloco 6 — Streaming (< US$ 0,20)
- [ ] Ler a documentação atual da conexão `webhook`.
- [ ] No console: segredo do token, Lambda `stream_receiver` com Function URL, Firehose Direct PUT com prefixo por data e hora, task do ShadowTraffic gerando transações sujas.
- **Pronto quando:** eventos chegam no `raw/`, entram na silver, e requisição sem token recebe 401/403.

### Bloco 7 — Orquestração e alertas (US$ 0,20–0,50)
- [ ] No console: Step Functions (Workflow Studio, o editor visual, mais o ASL que eu escrevo), EventBridge Scheduler, tópico SNS com assinatura de e-mail, regras de falha do EventBridge.
- **Pronto quando:** execução ponta a ponta verde e e-mail recebido quando forçamos uma falha.

### Bloco 8 — IaC: Terraform sobre o que existe (US$ 0)
- [ ] Terraform no **CloudShell** (instalado no diretório home), com state num bucket S3.
- [ ] Blocos `import` + `terraform plan -generate-config-out` para trazer os recursos para código, depois limpeza e organização em `infra/`.
- [ ] `terraform plan` sem diferenças = código fiel ao console.
- **Pronto quando:** `infra/` descreve a infraestrutura e o plan está limpo.

### Bloco 9 — Docs, CI e teardown (US$ 0)
- [ ] README, diagrama Mermaid, custos reais, comparativo completo.
- [ ] GitHub Actions: `ruff`, `pytest`, `gitleaks`.
- [ ] Teardown testado com `terraform destroy` + checklist manual (Tag Editor vazio, buckets vazios, segredos, ECR, log groups).
- **Pronto quando:** repositório público apresentável e conta sem sobras.

### Extras (só com aprovação)
- Airflow (sem MWAA; decidir onde rodar), Lake Formation, Lambda de alerta em tempo real.

---

## 5. Custo estimado

| Item | Estimativa |
|---|---|
Região `sa-east-1` (São Paulo), que é mais cara que a `us-east-1` (preços da AWS Price List, 01/12/2026):

| Serviço | us-east-1 | sa-east-1 | Diferença |
|---|---|---|---|
| Glue 5.0 (DPU-hora) | US$ 0,44 | US$ 0,69 | +57% |
| **Glue 6.0 (DPU-hora)** | US$ 0,308 | **US$ 0,483** | +57% (mas 30% abaixo do 5.0) |
| Athena (TB escaneado) | US$ 5 | US$ 9 | +80% (irrelevante: mínimo de 10 MB por query) |
| Fargate (vCPU-hora / GB-hora) | US$ 0,0405 / 0,0044 | US$ 0,0696 / 0,0076 | +72% |
| S3 Standard (GB-mês) | US$ 0,023 | US$ 0,0405 | +76% (volume ínfimo) |
| Firehose (GB ingerido) | US$ 0,029 | US$ 0,058 | +100% (volume ínfimo) |
| Secrets Manager (segredo-mês) | US$ 0,40 | US$ 0,40 | igual |

| Item | Estimativa em sa-east-1 |
|---|---|
| Glue ETL (~60 execuções de ~2 min, 2 DPU) | US$ 2–3 com Glue 6.0 · US$ 2,80–4,50 com Glue 5.0 |
| ECS Fargate (ShadowTraffic) | < US$ 0,35 |
| S3, Athena, Firehose, ECR | < US$ 0,60 |
| Secrets Manager (2 segredos, proporcional) | < US$ 0,80 |
| Lambda, Step Functions, Scheduler, SNS, CloudWatch, CloudShell | < US$ 0,30 |
| **Total previsto** | **~US$ 4–5 (Glue 6.0)** ou **~US$ 5–6,50 (Glue 5.0)** |

**Meta:** por volta de US$ 5. **Teto:** US$ 15. A conta tem ~US$ 100 em créditos (Free plan), mas acompanhamos o custo bruto.

**Riscos de custo específicos do console:** recurso esquecido (sem Terraform até o Bloco 8, o inventário é o Tag Editor), região errada, log group sem retenção, job do Glue criado com o padrão de 10 workers e 48 h de timeout. Em cada guia eu destaco os campos cujo padrão é caro.

---

## 6. Riscos e pontos em aberto
- A interface do console muda com frequência; se a sua tela não bater com a minha descrição, me mande print ou use o navegador integrado.
- Confirmar na documentação do ShadowTraffic como passar a config ao container e os limites da licença (Bloco 2). Se precisar de imagem própria, o build também será na nuvem (CodeBuild ou GitHub Actions).
- Regras de permissão de Lambda Function URL públicas mudaram recentemente; confirmar no Bloco 6.
- **Glue Data Quality em sa-east-1 não confirmado** em documentação. Conferir no Bloco 4 (menu *Data Quality* no console do Glue). Plano B: regras de qualidade em PySpark puro (funções testáveis), gravando os resultados no mesmo formato.
- **Free plan:** não entrar em AWS Organizations nem Control Tower (a conta vira Paid na hora e perde os créditos). Alguns serviços ficam bloqueados no Free plan (ex.: Marketplace, Savings Plans); se algum do projeto aparecer bloqueado, paramos e decidimos.
- E-mails de alerta (Budget e SNS) precisam ser confirmados por você na caixa de entrada.
