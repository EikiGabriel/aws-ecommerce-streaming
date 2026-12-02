# Bloco 1 — Guardrails (runbook do console)

**Objetivo:** antes de processar qualquer dado, criar o alarme de custo, o armazenamento, o freio do Athena e o catálogo.
**Custo:** ~US$ 0 (Budget, workgroup e catálogo são grátis; buckets vazios não custam).
**Região:** `sa-east-1`. Budgets e Billing são globais.
**Tags em tudo que aceita tag:** `project=aws-ecommerce-streaming`, `owner=gabriel` (valores exatos, minúsculos).

---

## 1. Budget (alarme, não freio)
**Billing and Cost Management** → **Budgets** → **Create budget**:

| Campo | Valor |
|---|---|
| Budget setup | **Customize (advanced)** |
| Budget type | Cost budget |
| Name | `aws-data-pipeline-budget` |
| Period / Renewal / Method | Monthly / Recurring / Fixed |
| Amount | `15.00` |
| Scope | All AWS services |
| Advanced options → Supported charge types | ⚠️ **desmarcar Credits e Refunds** |
| Alertas | US$ 5, 10 e 15 (*Absolute value*, Actual) + US$ 15 (*Forecasted*), por e-mail |

> Com "Credits" marcado, os créditos zeram o custo e o Budget nunca dispara.

**Billing preferences** → **Alert preferences** → **Edit** → *Receive AWS Free Tier alerts*.

Validação:
```bash
aws budgets describe-budgets \
  --account-id $(aws sts get-caller-identity --query Account --output text) \
  --query "Budgets[].{Nome:BudgetName,Limite:BudgetLimit.Amount,Creditos:CostTypes.IncludeCredit}" --output table
```
Esperado: `Limite = 15.0` e `Creditos = False`.

## 2. Buckets S3
**S3** → **Create bucket** (duas vezes):

| Campo | Valor |
|---|---|
| Bucket type | General purpose |
| Namespace | **Account regional namespace** (nome reservado à conta; ninguém recria um bucket apagado) |
| Nomes | `aws-data-pipeline-data-<account-id>-sa-east-1-an` e `aws-data-pipeline-athena-<account-id>-sa-east-1-an` |
| Object Ownership | ACLs disabled |
| Block all public access | ✅ |
| Versioning | Disable (o Iceberg tem histórico próprio) |
| Default encryption | SSE-S3 |
| Object Lock | Disable |

**Não criar pastas.** Os prefixos (`raw/`, `silver/`...) nascem com o primeiro arquivo; pastas vazias viram objetos de 0 byte.

**Lifecycle** (bucket → **Management** → **Create lifecycle rule**, escopo *Apply to all objects*):

| Bucket | Regra | Ações |
|---|---|---|
| athena | `expira-resultados-7-dias` | expirar objetos em 7 dias + apagar multipart incompleto em 1 dia |
| data | `limpa-uploads-incompletos` | só apagar multipart incompleto em 1 dia |

Validação:
```bash
for N in $(aws s3api list-buckets --query "Buckets[?starts_with(Name,'aws-data-pipeline')].Name" --output text); do
  echo "== $N"
  aws s3api get-bucket-location --bucket "$N" --query LocationConstraint --output text
  aws s3api get-public-access-block --bucket "$N" --query "PublicAccessBlockConfiguration.[BlockPublicAcls,IgnorePublicAcls,BlockPublicPolicy,RestrictPublicBuckets]" --output text
  aws s3api get-bucket-encryption --bucket "$N" --query "ServerSideEncryptionConfiguration.Rules[0].ApplyServerSideEncryptionByDefault.SSEAlgorithm" --output text
  aws s3api get-bucket-lifecycle-configuration --bucket "$N" --query "Rules[].ID" --output text
  aws s3api get-bucket-tagging --bucket "$N" --query "TagSet[].[Key,Value]" --output text
done
```

## 3. Workgroup do Athena (freio de verdade)
**Athena** → **Administration** → **Workgroups** → **Create workgroup**:

| Campo | Valor |
|---|---|
| Name | `aws-data-pipeline` |
| Engine | Athena SQL, upgrade **Automatic** (engine v3) |
| Authentication | IAM |
| Query result configuration | **Customer managed** → `s3://aws-data-pipeline-athena-<account-id>-sa-east-1-an/results/` |
| Expected bucket owner | account ID |
| Encrypt query results | SSE-S3 |
| Override client-side settings | ✅ |
| Publish metrics to CloudWatch | ✅ |
| **Per query data usage control** | **`1` + unidade `GB`** ⚠️ |

> ⚠️ O campo de limite tem um **seletor de unidade**. Nesta execução ele ficou em TB (limite efetivo de 1.000 TB) e precisou ser corrigido em *Workgroups → aws-data-pipeline → Data usage controls → Per query data usage control*.
> Os *Workgroup data usage alerts* (avisos por hora/dia) são outra coisa e exigem um tópico SNS. Ficam para o Bloco 7.

No **Query editor**, trocar sempre o workgroup de `primary` (sem limite) para `aws-data-pipeline`.

Validação:
```bash
aws athena get-work-group --work-group aws-data-pipeline \
  --query "WorkGroup.{Estado:State,LimiteBytes:Configuration.BytesScannedCutoffPerQuery,Forcar:Configuration.EnforceWorkGroupConfiguration,Saida:Configuration.ResultConfiguration.OutputLocation,Engine:Configuration.EngineVersion.EffectiveEngineVersion}" \
  --output table
```
Esperado: `LimiteBytes = 1073741824`, `Forcar = True`, engine v3.

## 4. Databases do Glue Data Catalog
> ⚠️ O console do Glue (dez/2026) trocou as páginas *Databases/Tables* pelo **Catalog explorer** (árvore `My account → AWS Glue`); a documentação oficial ainda descreve o caminho antigo.

Caminho que sempre funciona: **Athena** (workgroup `aws-data-pipeline`), um comando por vez (DDL não escaneia dados, custo zero):
```sql
CREATE DATABASE IF NOT EXISTS db_raw    COMMENT 'Camada raw: JSON como chegou'               LOCATION 's3://aws-data-pipeline-data-<account-id>-sa-east-1-an/raw/';
CREATE DATABASE IF NOT EXISTS db_silver COMMENT 'Camada silver: Iceberg limpo e deduplicado' LOCATION 's3://aws-data-pipeline-data-<account-id>-sa-east-1-an/silver/';
CREATE DATABASE IF NOT EXISTS db_gold   COMMENT 'Camada gold: star schema'                   LOCATION 's3://aws-data-pipeline-data-<account-id>-sa-east-1-an/gold/';
```
Alternativa: no Catalog explorer, selecionar o nó **AWS Glue** e usar a opção de criar database no painel de detalhes.

Databases do Glue **não aceitam tags** pelo console nem pelo DDL.

Validação:
```bash
aws glue get-databases --query "DatabaseList[?starts_with(Name,'db_')].[Name,LocationUri]" --output table
```

## 5. Inventário no Tag Editor
**Resource Groups & Tag Editor** → **Tag Editor** → Regions `sa-east-1` (+ `us-east-1` para recursos globais, como Budgets e IAM) → Resource types *All supported resource types* → Tag `project` = `aws-ecommerce-streaming` → **Search resources**.
Opcional: **Create resource group** com a mesma busca (`aws-data-pipeline-inventario`), um inventário salvo e grátis.

---

## Armadilhas encontradas
- Script de validação procurando o nome no formato do namespace global → `NoSuchBucket`. Solução: listar por prefixo.
- Regra de lifecycle não salva num bucket → `NoSuchLifecycleConfiguration`.
- Tag `owner` digitada errada (`gabiel`) → o recurso some do filtro do Tag Editor. Tags diferenciam maiúsculas e minúsculas.
- Limite do Athena com a unidade errada (TB em vez de GB).
