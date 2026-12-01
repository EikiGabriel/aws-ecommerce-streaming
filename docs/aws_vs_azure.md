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
