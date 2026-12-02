# Bloco 0 — Conta, acesso e repositório (runbook do console)

**Objetivo:** parar de usar o root e trabalhar com um usuário administrador próprio, com MFA.
**Custo:** US$ 0 (IAM e CloudShell são gratuitos).
**Região:** `sa-east-1` (São Paulo). IAM e Billing são globais e ignoram a região.

---

## Decisões
- **Sem IAM Identity Center:** ele exige uma AWS Organization, e entrar numa Organization tira a conta do *Free plan* automaticamente, fazendo perder os créditos. Numa empresa, o Identity Center seria o padrão.
- **Usuário IAM com MFA** para o dia a dia; o root fica guardado.

## Passo a passo

### 1. Região
Seletor no canto superior direito → **South America (São Paulo) sa-east-1**.

### 2. Identificar quem está logado
Nome da conta (canto superior direito). Se só aparecem o Account ID e o nome da conta, você está como root.

### 3. Plano e créditos
**Billing and Cost Management** → **Credits**. Conta no *Free plan*, com créditos.

### 4. MFA no root
Nome da conta → **Security credentials** → **Multi-factor authentication (MFA)** → **Assign MFA device** → *Authenticator app* → ler o QR code → digitar dois códigos seguidos → **Add MFA**.

### 5. Liberar o billing para usuários IAM
Nome da conta → **Account** → **IAM user and role access to Billing information** → **Edit** → **Activate IAM Access** → **Update**.
> Sem isso, nem um administrador IAM enxerga a cobrança nem cria Budgets.

### 6. Grupo `admins`
**IAM** → **User groups** → **Create group** → nome `admins` → anexar a policy `AdministratorAccess` → **Create user group**.

### 7. Usuário `gabriel-admin`
**IAM** → **Users** → **Create user**:
| Campo | Valor |
|---|---|
| User name | `gabriel-admin` |
| Provide user access to the AWS Management Console | marcado |
| Tipo de acesso | *I want to create an IAM user* |
| Console password | *Custom password* |
| Permissions options | *Add user to group* → `admins` |
| Tags | `project=aws-ecommerce-streaming`, `owner=gabriel` |

Guardar o **Console sign-in URL** (`https://<account-id>.signin.aws.amazon.com/console`). Ele **não** vai para o repositório.

### 8. MFA no `gabriel-admin`
**Users** → `gabriel-admin` → **Security credentials** → **Assign MFA device** → *Authenticator app*.

### 9. Trocar de usuário
Sair do root → abrir o sign-in URL → **Account ID** (12 dígitos) ou alias → `gabriel-admin` → senha → código MFA.
> Opcional: **IAM** → **Dashboard** → **Account Alias** → **Create**, para entrar com um nome em vez do número.

### 10. Validar no CloudShell
Ícone **>_** na barra do topo (região `sa-east-1`):
```bash
aws sts get-caller-identity
```
Esperado: `"Arn": "arn:aws:iam::<account-id>:user/gabriel-admin"`.

---

## Onde ver depois
- **IAM → Users → `gabriel-admin`**: grupos, MFA, último acesso (*Last console sign-in*).
- **IAM → Dashboard**: alertas de segurança. O root sem MFA aparece como aviso.
- **CloudTrail → Event history**: quem fez o quê (login do console = evento `ConsoleLogin`).

## Armadilhas
- Criar recurso com a região errada selecionada: o recurso "some" da tela quando você troca de região.
- Esquecer o passo 5: o Budget do Bloco 1 falha com *access denied* mesmo sendo administrador.
- Nunca criar access keys para o root.
