# aws-ecommerce-streaming

> **Projeto de estudo** com **dados sintéticos**. Não processa nenhum dado real.
> Construído para aprender AWS na prática, vindo de Azure + Databricks.

Pipeline de dados na AWS com ingestão batch e streaming de um e-commerce/pagamentos fictício, arquitetura medalhão (`raw` → `silver` → `gold`) em **Apache Iceberg** e star schema com **SCD tipo 2**.

## Status

🚧 Em construção, bloco a bloco. Veja o [PLAN.md](PLAN.md).

| Bloco | Tema | Status |
|---|---|---|
| 0 | Conta, acesso e repositório | em andamento |
| 1 | Guardrails (Budget, S3, Athena, Glue Catalog) | — |
| 2 | Batch com ShadowTraffic no Fargate | — |
| 3 | Lambda PTAX (API do Banco Central) | — |
| 4 | Silver (Glue + Iceberg + Data Quality) | — |
| 5 | Gold (star schema + SCD 2) | — |
| 6 | Streaming (Lambda URL → Firehose) | — |
| 7 | Orquestração (Step Functions) e alertas | — |
| 8 | Terraform importando o que foi criado no console | — |
| 9 | Docs, CI e teardown | — |

## Visão geral (planejada)

| Fonte | Tipo | Caminho |
|---|---|---|
| Clientes e produtos | Batch | ShadowTraffic (ECS Fargate) → S3 `raw/` |
| Transações | Streaming | ShadowTraffic → Lambda Function URL → Kinesis Data Firehose → S3 `raw/` |
| Cotação do dólar (PTAX) | Batch diário | EventBridge Scheduler → Lambda → API do BCB → S3 `raw/` |

Processamento em Glue 5.0 (PySpark + Iceberg), catálogo no Glue Data Catalog, consultas no Athena e orquestração com Step Functions.

## Como foi construído

Os recursos foram criados **manualmente pelo console da AWS** (o passo a passo de cada bloco está em [`docs/console/`](docs/console/)) e depois trazidos para **Terraform** via `import`.

## Custos

Meta de ~US$ 5 no projeto inteiro (teto de US$ 15), na região `sa-east-1`. Detalhes em `docs/custos.md` (no fim do projeto).

## Aprendizado

- [`docs/aws_vs_azure.md`](docs/aws_vs_azure.md): comparativo serviço a serviço com Azure/Databricks.
- [`docs/interview_notes.md`](docs/interview_notes.md): perguntas e respostas de entrevista por bloco.
