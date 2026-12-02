"""Gera generator/cadastros.json (config do ShadowTraffic para clientes e produtos).

Roda uma vez para materializar as listas de chaves do `fork`; o JSON gerado é o que vai
para o ECS Fargate via `--config-base64`. Nome do bucket e região vêm de variáveis de
ambiente da task (nada de account ID no repositório).

Uso: python generator/build_cadastros.py
"""

import json
from pathlib import Path

N_CLIENTES = 200
N_PRODUTOS = 50

LOCAIS = [
    {"cidade": "São Paulo", "uf": "SP"},
    {"cidade": "Campinas", "uf": "SP"},
    {"cidade": "Rio de Janeiro", "uf": "RJ"},
    {"cidade": "Belo Horizonte", "uf": "MG"},
    {"cidade": "Curitiba", "uf": "PR"},
    {"cidade": "Porto Alegre", "uf": "RS"},
    {"cidade": "Salvador", "uf": "BA"},
    {"cidade": "Recife", "uf": "PE"},
    {"cidade": "Fortaleza", "uf": "CE"},
    {"cidade": "Brasília", "uf": "DF"},
    # inválido de propósito: UF inexistente -> deve ir para quarantine/ na silver
    {"cidade": "Cidade Desconhecida", "uf": "XX"},
]


def agora_iso() -> dict:
    return {"_gen": "formatDateTime", "ms": {"_gen": "now"}}


def s3_bucket() -> dict:
    return {"_gen": "env", "var": "BUCKET_NAME"}


clientes = {
    "name": "clientes",
    "connection": "s3",
    "bucket": s3_bucket(),
    "bucketConfigs": {"keyPrefix": "raw/clientes/clientes", "format": "jsonl"},
    # um fork por cliente: cada cliente emite de 1 a 4 versões do cadastro ao longo do tempo (SCD 2)
    "fork": {"key": [f"CLI-{i:05d}" for i in range(1, N_CLIENTES + 1)]},
    "varsOnce": {
        "nome": {"_gen": "string", "expr": "#{Name.fullName}"},
        "cpf": {"_gen": "string", "expr": "#{Number.digits '11'}"},
        "data_nascimento": {"_gen": "string", "expr": "#{Date.birthday '18','80','yyyy-MM-dd'}"},
    },
    "vars": {
        "local": {
            "_gen": "weightedOneOf",
            "choices": [{"weight": 97, "value": {"_gen": "oneOf", "choices": LOCAIS[:-1]}}, {"weight": 3, "value": LOCAIS[-1]}],
        }
    },
    "data": {
        "cliente_id": {"_gen": "var", "var": "forkKey"},
        "nome": {"_gen": "var", "var": "nome"},
        "cpf": {"_gen": "var", "var": "cpf"},
        "data_nascimento": {"_gen": "var", "var": "data_nascimento"},
        # 3% sem e-mail: inválido de propósito
        "email": {"_gen": "string", "expr": "#{Internet.emailAddress}", "null": {"rate": 0.03}},
        "cidade": {"_gen": "var", "var": "local", "path": ["cidade"]},
        "uf": {"_gen": "var", "var": "local", "path": ["uf"]},
        "segmento": {
            "_gen": "weightedOneOf",
            "choices": [{"weight": 60, "value": "bronze"}, {"weight": 30, "value": "prata"}, {"weight": 10, "value": "ouro"}],
        },
        # distribuição normal: ~1% sai negativa, também inválido "natural"
        "renda_mensal": {"_gen": "normalDistribution", "mean": 6000, "sd": 2500, "decimals": 2},
        "updated_at": agora_iso(),
    },
    "localConfigs": {
        # oneOf explícito: com uniformDistribution + decimals 0 o limite superior nunca saía
        # (no teste, [1, 4] gerou no máximo 3 versões)
        "maxEvents": {"_gen": "oneOf", "choices": [1, 2, 3, 4]},
        "throttleMs": {"_gen": "uniformDistribution", "bounds": [3000, 15000], "decimals": 0},
        # 5% dos eventos saem duplicados
        "repeat": {"rate": 0.05, "times": 1},
    },
}

produtos = {
    "name": "produtos",
    "connection": "s3",
    "bucket": s3_bucket(),
    "bucketConfigs": {"keyPrefix": "raw/produtos/produtos", "format": "jsonl"},
    "fork": {"key": [f"PRD-{i:04d}" for i in range(1, N_PRODUTOS + 1)]},
    "varsOnce": {
        "nome": {"_gen": "string", "expr": "#{Commerce.productName}"},
        "categoria": {"_gen": "string", "expr": "#{Commerce.department}"},
    },
    "data": {
        "produto_id": {"_gen": "var", "var": "forkKey"},
        "nome": {"_gen": "var", "var": "nome"},
        "categoria": {"_gen": "var", "var": "categoria"},
        "preco": {
            "_gen": "weightedOneOf",
            "choices": [
                {"weight": 97, "value": {"_gen": "uniformDistribution", "bounds": [10, 2000], "decimals": 2}},
                {"weight": 3, "value": -1.0},  # inválido de propósito
            ],
        },
        "ativo": {"_gen": "weightedOneOf", "choices": [{"weight": 95, "value": True}, {"weight": 5, "value": False}]},
        "updated_at": agora_iso(),
    },
    "localConfigs": {
        "maxEvents": {"_gen": "oneOf", "choices": [1, 2, 3]},
        "throttleMs": {"_gen": "uniformDistribution", "bounds": [3000, 15000], "decimals": 0},
        "repeat": {"rate": 0.05, "times": 1},
    },
}

config = {
    "generators": [clientes, produtos],
    "connections": {
        "s3": {
            "kind": "s3",
            # agrupa em arquivos maiores: um arquivo a cada 15 s ou 500 eventos
            "batchConfigs": {"lingerMs": 15000, "batchElements": 500},
        }
    },
}

if __name__ == "__main__":
    destino = Path(__file__).with_name("cadastros.json")
    destino.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"gerado: {destino}")
