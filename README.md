# DataHub

![Status](https://img.shields.io/badge/status-beta-6f5bd3)
![Version](https://img.shields.io/badge/version-v0.2.0--beta-6f5bd3)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2.18-092E20?logo=django&logoColor=white)

**Versão de desenvolvimento: v0.2.0-beta**

O **DataHub** é uma aplicação web para cadastrar, organizar, pesquisar e consultar conjuntos de dados (*datasets*). Cada registro reúne informações como nome, descrição, formato, origem, categoria e data de atualização, podendo também ter um arquivo associado.

## Capturas da aplicação

As imagens abaixo apresentam a interface do DataHub em execução, com dados de demonstração.

### Página inicial

![Página inicial do DataHub](docs/images/landing.png)

### Painel e categorias

| Dashboard | Categorias |
|---|---|
| ![Dashboard do DataHub](docs/images/dashboard.png) | ![Gerenciamento de categorias](docs/images/categorias.png) |

### Datasets e pré-visualização

| Catálogo de datasets | Pré-visualização de um arquivo CSV |
|---|---|
| ![Listagem de datasets](docs/images/datasets.png) | ![Pré-visualização de dataset](docs/images/preview_dataset.png) |

## Funcionalidades implementadas

- Cadastro, listagem, edição e exclusão de categorias e datasets.
- Associação de datasets a categorias.
- Upload opcional de arquivos, com validação da extensão em relação ao formato selecionado.
- Pesquisa de datasets pelo nome.
- Filtros por categoria e formato.
- Paginação da listagem, preservando os filtros aplicados.
- Dashboard com totais de categorias, datasets e datasets com arquivo, além dos cinco registros mais recentes.
- Cadastro de contas, login e logout.
- Proteção das páginas do catálogo por autenticação.
- Pré-visualização de arquivos CSV e TSV compatíveis, com exibição do cabeçalho e de até cinco linhas, além de informações sobre linhas, colunas, delimitador e codificação detectados.
- Download do arquivo original associado ao dataset.

## Formatos de arquivo

O DataHub permite selecionar os seguintes formatos e, quando um arquivo é enviado, verifica se sua extensão corresponde ao formato escolhido.

| Formato | Extensão aceita |
|---|---|
| CSV | `.csv` |
| JSON | `.json` |
| Excel | `.xlsx` |
| Excel legado | `.xls` |
| SQL | `.sql` |
| Texto | `.txt` |
| XML | `.xml` |
| Parquet | `.parquet` |
| Avro | `.avro` |
| TSV | `.tsv` |
| YAML | `.yaml` ou `.yml` |
| Outro | Extensão livre |

O envio de arquivos é opcional. A pré-visualização interna está disponível apenas para arquivos CSV e TSV compatíveis com o formato selecionado. Os demais formatos podem ser anexados e baixados, mas não possuem pré-visualização interna nesta versão.

## Autenticação e organização dos dados

O DataHub utiliza o sistema de autenticação integrado do Django. Os usuários podem criar uma conta e acessar o catálogo utilizando nome de usuário e senha.

Atualmente, as contas são ativadas após o cadastro, sem confirmação por e-mail. Também não há integração com serviços externos de envio de e-mails.

As categorias e os datasets são compartilhados entre os usuários da mesma instalação. Não existe, nesta versão, uma associação entre os registros e a conta responsável por cadastrá-los.

Uma categoria pode conter vários datasets. A exclusão de uma categoria também remove os datasets associados a ela, conforme o relacionamento configurado no banco de dados.

## Tecnologias

- **Python 3.13**
- **Django 5.2.18**
- **SQLite** — banco de dados configurado por padrão.
- **Django Templates**
- **HTML, CSS e JavaScript**
- **Bootstrap 5.3.8**
- **Lucide 0.469.0**
- **Inter e JetBrains Mono** — fontes utilizadas na interface.

As dependências Python estão disponíveis em [`requirements.txt`](requirements.txt).

## Estrutura do projeto

```text
DataHub/
├── catalogo/
│   ├── migrations/
│   ├── static/catalogo/
│   ├── templates/catalogo/
│   ├── forms.py
│   ├── models.py
│   ├── preview.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── datahub/
│   ├── local_settings.example.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── docs/
│   └── images/
├── users/
│   ├── static/users/
│   ├── templates/users/
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── .gitignore
├── manage.py
├── README.md
└── requirements.txt
```

O projeto está dividido em três partes principais:

- `catalogo`: gerenciamento de categorias e datasets, além da pré-visualização dos arquivos.
- `users`: páginas de autenticação e landing page.
- `datahub`: configurações gerais e rotas principais do projeto.

## Instalação e execução local

As instruções abaixo utilizam PowerShell no Windows.

### 1. Clonar o repositório

```powershell
git clone https://github.com/mariaclaraferreira08/DataHub.git
cd DataHub
```

### 2. Criar e ativar o ambiente virtual

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Instalar as dependências

```powershell
python -m pip install -r requirements.txt
```

### 4. Configurar a chave secreta

Crie o arquivo local a partir do exemplo:

```powershell
Copy-Item datahub/local_settings.example.py datahub/local_settings.py
```

Gere uma chave secreta própria:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Substitua o valor de exemplo no arquivo `datahub/local_settings.py` pela chave gerada.

Esse arquivo contém configurações locais e não deve ser enviado ao Git.

### 5. Preparar o banco de dados

```powershell
python manage.py migrate
```

### 6. Iniciar o servidor

```powershell
python manage.py runserver
```

A aplicação estará disponível em:

http://127.0.0.1:8000/

O SQLite é utilizado por padrão, com o banco de dados armazenado em `db.sqlite3`.

## Rotas principais

| Página | Rota |
|---|---|
| Landing page | `/` |
| Cadastro | `/signup/` |
| Login | `/signin/` |
| Dashboard | `/catalogo/` |
| Categorias | `/catalogo/categorias/` |
| Datasets | `/catalogo/datasets/` |
| Pré-visualização | `/catalogo/datasets/<id>/visualizar/` |
| Download do arquivo | `/catalogo/datasets/<id>/baixar/` |

As páginas do catálogo exigem autenticação.

## Modelagem e arquitetura

O DataHub utiliza o padrão MTV (*Model-Template-View*) do Django.

Os modelos `Categoria` e `Dataset` representam as principais entidades da aplicação. Um dataset está associado a uma categoria por meio de uma `ForeignKey`, permitindo que uma categoria reúna vários datasets.

As views processam as requisições e regras de negócio, enquanto os templates são responsáveis pela apresentação das páginas.

## Próximas melhorias

As funcionalidades abaixo representam possibilidades de evolução do projeto e não fazem parte necessariamente da versão atual.

- [ ] Implementar gerenciamento de datasets por usuário, permitindo que cada conta tenha seus próprios registros.
- [ ] Ampliar a pré-visualização para outros formatos, como JSON, Excel e Parquet.
- [ ] Melhorar a experiência de upload, incluindo informações sobre o arquivo e feedback durante o envio.
- [ ] Adicionar ordenação personalizada e mais opções de filtros ao catálogo.
- [ ] Implementar edição do perfil e gerenciamento da conta.
- [ ] Desenvolver testes automatizados para os principais fluxos da aplicação.
- [ ] Aprimorar a responsividade e a acessibilidade das páginas.
- [ ] Avaliar a implementação de uma API para integração com outras ferramentas.

## Autora

**Maria Clara Ferreira Alves**

Tecnóloga em Análise e Desenvolvimento de Sistemas em formação.

[GitHub](https://github.com/mariaclaraferreira08)