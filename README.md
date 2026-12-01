# QA Sprint Harness

Aplicação local de gestão de QA: projetos, casos de teste, execuções e bugs.

## Tecnologias

| Componente | Versão |
|---|---|
| Python | `==3.15.0` |
| Flask | `>=3.0` |
| Flask-SQLAlchemy | `>=3.1` |
| WTForms | `>=3.1` |
| python-dotenv | `>=1.0` |
| pytest (dev) | `>=8.0` |
| pytest-flask | `>=1.3` |

## Instalação

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"
```

## Configuração

`SECRET_KEY` e `DATABASE_URL` são lidas em `app/config.py`.
`FLASK_ENV` é lido em `create_app` no `app/__init__.py`.

| Variável | Obrigatória? | Padrão |
|---|---|---|
| `SECRET_KEY` | Sim (exceto `TESTING=True`) | — |
| `DATABASE_URL` | Não | `sqlite:///app.db` |
| `FLASK_ENV` | Não | `default` (lido em `create_app` no `app/__init__.py`) |

> `SECRET_KEY` é **obrigatória** fora de `TESTING=True` (`app/__init__.py`).

## Execução

Para uma primeira execução local, siga esta ordem:

1. Configure a variável de ambiente `SECRET_KEY` (obrigatória fora de `TESTING=True`).
2. Inicialize o banco de dados:
   ```bash
   flask init-db
   ```
3. Inicie o servidor:
   ```bash
   flask --app "app:create_app" run
   ```

A raiz `/` retorna 404. Acesse `/projects/` para ver a lista de projetos.

## Comandos CLI

| Comando | Descrição |
|---|---|
| `flask init-db` | Cria/verifica tabelas (não apaga dados) |

---

## Rotas (por Blueprint)

### `projects` (`/projects`)

| Método | Rota | Endpoint | Form Fields |
|--------|------|----------|-------------|
| GET | `/projects/` | `projects.list_projects_view` | — |
| GET/POST | `/projects/novo` | `projects.new_project` | `name` (req, ≤120), `description` (opt) |
| GET | `/projects/<id>` | `projects.detail_project` | — |
| GET/POST | `/projects/<id>/editar` | `projects.edit_project` | `name` (req, ≤120), `description` (opt) |
| POST | `/projects/<id>/excluir` | `projects.delete_project_view` | — |

**Form** (`app/web/forms/project_form.py`): `name` (req, ≤120), `description` (opt, ≤65535).

---

### `test_cases` (`/projects/<pid>/test-cases`)

| Método | Rota | Endpoint | Form Fields |
|--------|------|----------|-------------|
| GET | `/` | `test_cases.list_test_cases_view` | — |
| GET/POST | `/novo` | `test_cases.new_test_case` | `title` (req, ≤200), `steps` (req), `expected_result` (req) |
| GET | `/<id>` | `test_cases.detail_test_case` | — |
| GET/POST | `/<id>/editar` | `test_cases.edit_test_case` | `title`, `steps`, `expected_result` |
| POST | `/<id>/excluir` | `test_cases.delete_test_case_view` | — |

**Form** (`app/web/forms/test_case_form.py`): `title` (req, ≤200), `steps` (req), `expected_result` (req), all required.

---

### `test_runs` (`/projects/<pid>/test-cases/<tcid>/execucoes`)

| Método | Rota | Endpoint | Form Fields |
|--------|------|----------|-------------|
| GET | `/` | `test_runs.list_test_runs_view` | — |
| GET/POST | `/nova` | `test_runs.new_test_run` | `status` (passed/failed/blocked, req), `observation` (opt), `run_at` (opt, `%Y-%m-%dT%H:%M`, rotulado UTC) |
| GET | `/<id>` | `test_runs.detail_test_run` | — |
| GET/POST | `/<id>/editar` | `test_runs.edit_test_run` | `status`, `observation` |

**Form** (`app/web/forms/test_run_form.py`): `status` (SelectField: passed/failed/blocked, req), `observation` (opt, ≤65535), `run_at` (opt, `datetime-local`, formato `%Y-%m-%dT%H:%M`, rotulado **UTC**).

> **Não há** filtro, ordenação, paginação na listagem (`list_test_runs_view` não aceita query params).

---

### `bugs` (`/projects/<pid>/bugs`)

| Método | Rota | Endpoint | Form Fields |
|--------|------|----------|-------------|
| GET | `/` | `bugs.list_bugs_view` | — |
| GET/POST | `/novo` | `bugs.new_bug` | `title` (req, ≤200), `severity` (low/medium/high/critical, req), `status` (open/in_progress/resolved, req), `description` (opt) |
| GET | `/<id>` | `bugs.detail_bug` | — |
| GET/POST | `/<id>/editar` | `bugs.edit_bug` | `title`, `description`, `severity`, `status` |

**Form** (`app/web/forms/bug_form.py`): `title` (req, ≤200), `severity` (SelectField: low/medium/high/critical), `status` (SelectField: open/in_progress/resolved), `description` (opt).

> **Não existe** rota de exclusão de bugs.

---

### `dashboard` (`/dashboard`)

| Rota | Parâmetros (query) | Comportamento |
|------|-------------------|---------------|
| `GET /dashboard` | `project_id` (opcional), `severity`, `status`, `run_status` | **Totais globais** (sempre sem filtro): `total_projects`, `total_test_cases`, `total_test_runs`, `total_bugs`. **Distribuições** filtradas por `project_id` (se válido) + filtros `severity`/`status`/`run_status`. |

> Totais globais são **sempre globais** (sem filtro). Distribuições respeitam `project_id` válido + filtros `severity`/`status`/`run_status`.

---

## Estrutura de Pastas

```
app/
├── __init__.py
├── config.py
├── extensions.py
├── cli/commands.py
├── models/ (project.py, test_case.py, test_run.py, bug.py)
├── services/ (project_service.py, test_case_service.py, test_run_service.py, bug_service.py)
├── validators/
├── static/style.css
├── templates/ (base.html, projects/, test_cases/, test_runs/, bugs/, dashboard/)
└── web/
    ├── __init__.py
    ├── filters.py
    ├── forms/
    ├── routes/
    └── utils/csrf.py
```

---

## Testes

```bash
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider
```

A opção `-p no:cacheprovider` desabilita o plugin de cache do pytest; é opcional.
