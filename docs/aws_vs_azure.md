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
