# Gestão de Oficina

Aplicação web em Django para a gestão diária de uma pequena oficina automóvel: clientes, veículos, tabela de serviços e ordens de reparação.

Projeto Final do módulo AID06.

## Funcionalidades

- Criar, consultar, editar e apagar clientes, veículos, serviços e ordens de reparação.
- Pesquisa em todas as listagens; as ordens filtram também por estado e por atraso.
- Painel com ordens abertas, ordens atrasadas e próximas entregas.
- Login e logout. Todas as páginas da aplicação exigem autenticação.
- Painel de administração do Django com todos os modelos registados.

## Tecnologias

Python 3.10 ou superior, Django 5.2 LTS, SQLite e Bootstrap 5 (por CDN, requer ligação à Internet).

## Instalação e execução

### 1. Clonar o repositório

```
git clone <https://github.com/5929tiso25/oficina.git>
cd <oficina>
```

### 2. Criar e ativar o ambiente virtual

```
python -m venv venv
```

| Sistema | Comando de ativação |
| --- | --- |
| Windows (PowerShell) | `venv\Scripts\Activate.ps1` |
| Windows (cmd) | `venv\Scripts\activate.bat` |
| Linux / macOS | `source venv/bin/activate` |

Se o PowerShell bloquear a ativação, use o `cmd`.

### 3. Instalar as dependências

```
pip install -r requirements.txt
```

### 4. Aplicar as migrações

```
python manage.py migrate
```

### 5. Criar um utilizador

É necessário para entrar na aplicação e em `/admin/`.

```
python manage.py createsuperuser
```

### 6. Carregar dados de demonstração (opcional)

```
python manage.py carregar_demo
```

Insere dados fictícios apenas se a base de dados ainda não tiver clientes nem serviços.

### 7. Iniciar o servidor

```
python manage.py runserver
```

Abrir <http://127.0.0.1:8000/>.

## Testes

```
python manage.py test
```

## Modelo de dados

| Modelo | Descrição | Relações |
| --- | --- | --- |
| `Cliente` | Nome, NIF e contactos | |
| `Veiculo` | Matrícula, marca, modelo, ano e quilómetros | `ForeignKey` para `Cliente` |
| `Servico` | Tabela de serviços e preços | |
| `OrdemReparacao` | Problema, estado, datas e custo das peças | `ForeignKey` para `Veiculo`, `ManyToManyField` para `Servico` |
| `ServicoOrdem` | Tabela intermédia com o preço cobrado | `ForeignKey` para `OrdemReparacao` e `Servico` |

O preço cobrado fica guardado em `ServicoOrdem`. Assim, alterar a tabela de preços não muda o total das ordens já registadas.

## Validações e segurança

- NIF com dígito de controlo, matrícula em formato português, ano e telefone validados.
- Preços, custos e quilómetros negativos são recusados.
- As datas têm de ser coerentes com o estado: só uma ordem concluída tem data de conclusão.
- As regras de preços e datas existem também como restrições na base de dados.
- Clientes, veículos e serviços com registos associados não podem ser apagados.
- Os formulários usam proteção CSRF, e apagar ou sair só é possível por `POST`.

## Configuração

A aplicação funciona localmente sem configuração. Fora do ambiente de desenvolvimento, definir:

| Variável | Função |
| --- | --- |
| `DJANGO_DEBUG` | `0` desativa o modo de depuração |
| `DJANGO_SECRET_KEY` | Obrigatória quando `DJANGO_DEBUG=0` |
| `DJANGO_ALLOWED_HOSTS` | Domínios permitidos, separados por vírgulas |

## Estrutura

```
config/       Configuração do projeto e rotas principais
gestao/       Modelos, formulários, vistas, administração e testes
templates/    base.html e páginas da aplicação
manage.py
requirements.txt
```
