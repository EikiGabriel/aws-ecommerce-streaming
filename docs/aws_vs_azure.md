# AWS vs Azure / Databricks

Comparativo construído bloco a bloco, conforme cada serviço é usado no projeto.
Para cada par: **o que é igual**, **o que muda** e **quando escolher cada um**.

| Azure / Databricks | AWS | Bloco |
|---|---|---|
| ADLS Gen2 | S3 | 1 |
| Azure Functions | Lambda | 3, 6 |
| Event Hubs / Capture | Kinesis Data Streams / Firehose | 6 |
| Data Factory | Glue + Step Functions | 4, 7 |
| Databricks Workflows | Step Functions / MWAA (Airflow) | 7 |
| Notebooks e Jobs Databricks | Glue ETL / EMR Serverless | 4 |
| Delta Lake | Apache Iceberg | 4 |
| Unity Catalog | Glue Data Catalog + Lake Formation | 1, 4 |
| Databricks SQL / Synapse serverless | Athena | 1, 4 |
| Synapse dedicated | Redshift | — |
| Key Vault | Secrets Manager | 2 |
| Entra ID / RBAC | IAM / IAM Identity Center | 0 |
| Azure Monitor | CloudWatch + EventBridge | 7 |
| Azure DevOps | GitHub Actions / CodePipeline | 9 |
| Cost Management | Budgets / Cost Explorer | 1 |

---

<!-- As seções detalhadas são adicionadas ao fim de cada bloco. -->

## Bloco 0 — Conta e identidade

### Hierarquia: AWS Account ≈ Subscription (com um pedaço de Tenant)
- **Igual:** é a fronteira de cobrança e de isolamento de recursos. Projetos separados costumam ganhar contas (ou subscriptions) separadas.
- **Muda:** no Azure, as identidades vivem no tenant (Entra ID), acima das subscriptions. Na AWS, os **usuários IAM vivem dentro de uma conta**. Para várias contas existem a **AWS Organizations** (≈ management groups + Azure Policy, via SCPs) e o **IAM Identity Center** (≈ Entra ID com SSO para as contas).
- **Quando escolher:** com mais de uma conta, use Organizations + Identity Center; usuários IAM ficam para casos pontuais, como contas isoladas de estudo (este projeto) ou acesso de emergência.

### Root user ≈ conta que criou o tenant/assinatura (break-glass)
- **Igual:** é a identidade mais poderosa, que deve ficar guardada com MFA.
- **Muda:** **nenhuma policy limita o root**. Ele é o único que pode fechar a conta, mudar o plano de suporte e algumas configurações de billing. No Azure, até o Global Admin precisa se "elevar" para gerenciar subscriptions.
- **Quando usar:** só nas tarefas que exigem root.

### IAM user / group / policy ≈ usuário do Entra / grupo / role definition do RBAC
- **Igual:** permissão dada ao grupo, não ao usuário; `AdministratorAccess` ≈ **Owner**.
- **Muda:** na AWS, a permissão é um **documento JSON** (`Effect`, `Action`, `Resource`, `Condition`) anexado à identidade. No Azure, uma role definition é atribuída a uma identidade **num escopo** (management group/subscription/RG/recurso). Na AWS, o "escopo" fica dentro da própria policy, no campo `Resource` (ARNs).
- **Quando escolher:** policies gerenciadas pela AWS para começar; policies próprias com `Resource` restrito para menor privilégio (Lambdas e jobs do Glue nos próximos blocos).

### IAM role ≈ Managed Identity
- **Igual:** identidade **sem segredo fixo**, para um serviço acessar outro.
- **Muda:** a role é "assumida" e entrega **credenciais temporárias (STS)**; qualquer serviço ou pessoa autorizado na *trust policy* pode assumi-la. A Managed Identity fica presa ao recurso.
- **Quando escolher:** sempre que o código roda dentro da AWS (Lambda, Glue, ECS). Access keys só para o que roda fora.

### CloudShell ≈ Azure Cloud Shell
- **Igual:** terminal Linux grátis no navegador, já autenticado com quem está logado, com `$HOME` persistente (1 GB).
- **Muda:** é regional (os arquivos do `$HOME` ficam na região onde você abriu); `aws sts get-caller-identity` ≈ `az account show`.

### Free plan ≈ conta gratuita do Azure com crédito
- **Igual:** créditos iniciais e prazo de validade.
- **Muda:** no Free plan da AWS, alguns serviços ficam bloqueados e **entrar numa Organization converte a conta para Paid** e encerra os créditos.

## Bloco 1 — Guardrails

### AWS Budgets ≈ Budgets do Cost Management
- **Igual:** limite mensal, alertas por valor ou percentual, sobre o real e o previsto.
- **Muda:** é preciso **excluir créditos** explicitamente (senão o custo aparece zerado). Os dados atualizam algumas vezes por dia: é **alarme, não freio**. Para agir automaticamente existem as *budget actions* (aplicar uma policy IAM/SCP, parar EC2/RDS), parecidas com action groups chamando automação.
- **Quando escolher:** sempre, como primeira coisa numa conta nova. O freio de verdade está nos limites de cada serviço (Athena por query, workers/timeout do Glue).

### S3 ≈ ADLS Gen2 / Blob Storage
- **Igual:** armazenamento de objetos barato e durável, lifecycle, criptografia por padrão, bloqueio de acesso público.
- **Muda:** **não existe o nível "storage account"**: cada bucket tem a própria região, criptografia, lifecycle e política. O S3 é **plano** (sem hierarchical namespace): "pastas" são prefixos, rename é cópia + exclusão e não é atômico. Por isso, num lake no S3, o formato de tabela (Iceberg) é obrigatório na prática, já que o commit acontece no catálogo. Permissão por prefixo via IAM/bucket policy em vez de ACL por diretório; *presigned URL* ≈ SAS; não há *account key*.
- **Novidade:** *account regional namespace* (2026), em que o nome do bucket fica reservado à conta (`...-<account-id>-<região>-an`). Não há equivalente no Azure.
- **Quando escolher:** um bucket com prefixos por camada para projetos pequenos; buckets separados quando cada camada tem dono, retenção ou chave KMS diferentes.

### Athena ≈ Synapse serverless SQL pool / Databricks SQL serverless
- **Igual:** SQL sobre arquivos no lake, sem cluster, cobrado por volume escaneado (Synapse serverless: US$ 5/TB; Athena sa-east-1: US$ 9/TB, mínimo de 10 MB por consulta).
- **Muda:** o **workgroup** concentra a governança: local dos resultados, criptografia, **limite por consulta (cancela a query)** e obrigatoriedade dessas regras. O Synapse serverless limita por dia/semana/mês; o Athena limita por consulta e alerta por período (via SNS).
- **Quando escolher:** consultas ad hoc e analíticas sobre Iceberg/Parquet; para dashboards de alta concorrência e baixa latência, um warehouse (Redshift ou Databricks SQL).

### Glue Data Catalog ≈ Unity Catalog (sem a governança) / Hive Metastore
- **Igual:** guarda os metadados (schema, localização, partições); vários motores (Athena, Glue, EMR, Redshift Spectrum) enxergam as mesmas tabelas. Database ≈ schema; `LOCATION` ≈ `MANAGED LOCATION`.
- **Muda:** só dois níveis visíveis no dia a dia (`database.table`, dentro do catálogo `AwsDataCatalog`). Permissões vêm do IAM ou do **Lake Formation**, não de `GRANT`. Para Iceberg, o catálogo guarda o ponteiro para o `metadata.json` atual. Databases não aceitam tags.
- **Quando escolher:** é o catálogo padrão de qualquer lake na AWS. Lake Formation entra quando há permissão por coluna/linha ou compartilhamento entre contas.

### Tag Editor / Resource Groups ≈ Azure Resource Graph + tags
- **Igual:** busca de recursos por tag em várias regiões; base para inventário e rateio de custo.
- **Muda:** na AWS não há resource group como contêiner obrigatório: o "grupo" é uma **consulta salva por tag**. Apagar o grupo não apaga os recursos (no Azure, apagar o RG apaga tudo). Por isso o teardown aqui é recurso a recurso (ou via Terraform).
