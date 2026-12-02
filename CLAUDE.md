# CLAUDE.md — aws-ecommerce-streaming

Projeto de estudo/portfólio: pipeline de dados na AWS (batch + streaming) com dados sintéticos.
Repositório **público**: https://github.com/EikiGabriel/aws-ecommerce-streaming (branch `main`). Os nomes dos recursos da AWS usam o prefixo `aws-data-pipeline-`; a tag `project` usa o nome do repositório, `aws-ecommerce-streaming`.
O dono é engenheiro de dados (~3 anos, seguradora), forte em Azure + Databricks e **sem experiência em AWS em produção**.
Também é preparação para entrevista numa consultoria que usa Glue, Athena e S3.
**Responda, comente e documente em português.** O plano detalhado está em `PLAN.md`.

## Perfil e objetivos de aprendizado
- Domina: ADLS, Data Factory, Functions, DevOps, Key Vault, Databricks (PySpark, Workflows, Delta, Structured Streaming + CDF, Unity Catalog), SQL avançado, medalhão, testes de qualidade.
- Gaps a cobrir: AWS na prática, Iceberg, Airflow, modelagem dimensional (star schema, SCD 2), Terraform, Docker.
- Sempre explique cada serviço da AWS comparando com o equivalente Azure/Databricks.

## Forma de trabalho: console primeiro
- **O usuário cria todos os recursos pelo console da AWS**, para aprender a interface. O Claude guia clique a clique: menu → tela → campo → valor, incluindo tags, e depois mostra onde ver o recurso, as métricas e os logs.
- Destaque sempre os campos cujo valor padrão é caro ou inseguro (workers e timeout do Glue, retenção de logs, acesso público, região).
- Validações rodam no **CloudShell** ou no próprio console.
- Opcional: o console aberto no navegador integrado para o Claude ler a tela. O login e o MFA são sempre feitos pelo usuário.
- O Claude escreve o código (Lambdas, Glue, SQL, ASL, configs do ShadowTraffic), os testes e os docs no repositório; o usuário cola ou faz upload no console.
- Cada guia vira runbook em `docs/console/bloco-N.md`.
- Terraform entra só no Bloco 8, importando o que foi criado no console.
- **Nada é processado no computador local** (sem Docker, WSL ou Spark local). Localmente só existem `git` e `gitleaks`. Testes e lint rodam no GitHub Actions.

## Regras de custo (obrigatórias)
- Meta: **por volta de US$ 5**. Teto: **US$ 15**. A conta está no Free plan com ~US$ 100 em créditos, mas trate tudo como cobrado e acompanhe o custo bruto (Budget sem créditos).
- Região: `sa-east-1` (São Paulo). Lembre o usuário de conferir o seletor de região.
- **Antes de cada recurso cobrável:** diga o custo estimado e espere o "ok" (no Bloco 8, o mesmo vale para `terraform apply`).
- Proibido sem aprovação explícita: MWAA, Redshift, EMR, MSK, Kinesis Data Streams provisionado, NAT Gateway, Managed Flink, QuickSight, EC2, RDS, VPC endpoints pagos, KMS CMK.
- Glue jobs: **Glue 6.0**, G.1X, **2 workers**, timeout **10 min**, max retries **0**. Tabelas Iceberg sempre com `format-version = 2` (o Athena não lê Iceberg v3).
- Athena: workgroup com limite de **1 GB escaneado por query**.
- Todo recurso com as tags `project=aws-ecommerce-streaming` e `owner=gabriel` (valores exatos, minúsculos). O inventário é o Tag Editor.
- CloudWatch Logs com retenção de 7 dias.
- Ao final de cada sessão: perguntar se desligamos e apagamos o que custa.

## Regras de segurança (obrigatórias)
- Nunca usar o root no dia a dia: acesso pelo usuário IAM `gabriel-admin` com MFA. Sem IAM Identity Center/Organizations (tiraria a conta do Free plan e perderia os créditos).
- Nunca commitar credenciais, `license.env`, `.env`, `*.tfstate*`, `.terraform/`, chaves. Use `*.example`.
- `.gitignore` existe antes do primeiro commit. Rodar `gitleaks` antes de cada push.
- IAM de menor privilégio: **uma role por Lambda, por Glue job e por task do ECS**.
- ShadowTraffic (Fargate): task role só com `s3:PutObject` em `raw/*` (aprovado: substitui o usuário IAM com chave); licença no Secrets Manager.
- Lambda URL de streaming valida o token secreto do header (Secrets Manager).
- Buckets com Block Public Access ligado e SSE-S3.
- O Claude nunca digita senha, MFA ou chave em nenhuma tela.

## Fim de cada bloco
1. Validar (consulta ou teste com o resultado mostrado).
2. Commit com Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore(infra):`).
3. Runbook em `docs/console/bloco-N.md`.
4. Atualizar `docs/aws_vs_azure.md` (o que é igual, o que muda, quando escolher).
5. 2–3 perguntas de entrevista em `docs/interview_notes.md`, com respostas ligando o projeto à experiência em Azure/Databricks. **Arquivo só local, no `.gitignore`: nunca commitar nem publicar.**
6. Resumir o que foi aprendido e o custo acumulado.
- Quando algo falhar: explicar a causa antes de corrigir.
- Antes de configurar o ShadowTraffic: consultar docs.shadowtraffic.io (conexões `s3` e `webhook`).
- README honesto: projeto de estudo com dados sintéticos.

## Convenções de código
- Python 3.11, `ruff` (lint + format), `pytest`.
- Lógica de transformação em **funções puras** (`glue_jobs/lib/`); os scripts do Glue só fazem I/O.
- Nomes de recursos com prefixo `aws-data-pipeline-`. Buckets no **account regional namespace**: `aws-data-pipeline-<data|athena>-<account-id>-sa-east-1-an`. O account ID nunca vai para o repositório (use `<account-id>`).

## Estrutura
```
README.md  CLAUDE.md  PLAN.md  .gitignore
generator/        # configs do ShadowTraffic + license.env.example
infra/            # Terraform (Bloco 8, importado do console)
lambdas/ingest_ptax/  lambdas/stream_receiver/
glue_jobs/        # silver_transacoes.py, silver_cadastros.py, gold_star_schema.py, lib/
orchestration/    # step_function.asl.json, airflow/dags/ (extra)
sql/  tests/  .github/workflows/ci.yml
docs/             # arquitetura.md, aws_vs_azure.md, custos.md, console/  (interview_notes.md: só local, fora do git)
```
