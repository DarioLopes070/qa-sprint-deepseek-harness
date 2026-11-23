# QA Sprint Harness

AplicaÃ§Ã£o local de gestÃ£o de QA: projetos, casos de teste, execuÃ§Ãµes e bugs.

## Tecnologias

| Componente | VersÃ£o |
|---|---|
| Python | `==3.15.0` |
| Flask | `>=3.0` |
| Flask-SQLAlchemy | `>=3.1` |
| WTForms | `>=3.1` |
| python-dotenv | `>=1.0` |
| pytest (dev) | `>=8.0` |
| pytest-flask | `>=1.3` |

## InstalaÃ§Ã£o

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"
```

## ConfiguraÃ§Ã£o

`SECRET_KEY` e `DATABASE_URL` sÃ£o lidas em `app/config.py`.
`FLASK_ENV` Ã© lido em `create_app` no `app/__init__.py`.

| VariÃ¡vel | ObrigatÃ³ria? | PadrÃ£o |
|---|---|---|
| `SECRET_KEY` | Sim (exceto `TESTING=True`) | â€” |
| `DATABASE_URL` | NÃ£o | `sqlite:///app.db` |
| `FLASK_ENV` | NÃ£o | `default` (lido em `create_app` no `app/__init__.py`) |

> `SECRET_KEY` Ã© **obrigatÃ³ria** fora de `TESTING=True` (`app/__init__.py`).

## ExecuÃ§Ã£o

```bash
flask --app "app:create_app" run
```

> Comando **nÃ£o testado**.

## Comandos CLI

| Comando | DescriÃ§Ã£o |
|---|---|
| `flask init-db` | Cria/verifica tabelas (nÃ£o apaga dados) |

---

## Rotas (por Blueprint)

### `projects` (`/projects`)

| MÃ©todo | Rota | Endpoint | Form Fields |
|--------|------|----------|-------------|
| GET | `/projects/` | `projects.list_projects_view` | â€” |
| GET/POST | `/projects/novo` | `projects.new_project` | `name` (req, â‰¤120), `description` (opt) |
| GET | `/projects/<id>` | `projects.detail_project` | â€” |
| GET/POST | `/projects/<id>/editar` | `projects.edit_project` | `name` (req, â‰¤120), `description` (opt) |
| POST | `/projects/<id>/excluir` | `projects.delete_project_view` | â€” |

**Form** (`app/web/forms/project_form.py`): `name` (req, â‰¤120), `description` (opt, â‰¤65535).

---

### `test_cases` (`/projects/<pid>/test-cases`)

| MÃ©todo | Rota | Endpoint | Form Fields |
|--------|------|----------|-------------|
| GET | `/` | `test_cases.list_test_cases_view` | â€” |
| GET/POST | `/novo` | `test_cases.new_test_case` | `title` (req, â‰¤200), `steps` (req), `expected_result` (req) |
| GET | `/<id>` | `test_cases.detail_test_case` | â€” |
| GET/POST | `/<id>/editar` | `test_cases.edit_test_case` | `title`, `steps`, `expected_result` |
| POST | `/<id>/excluir` | `test_cases.delete_test_case_view` | â€” |

**Form** (`app/web/forms/test_case_form.py`): `title` (req, â‰¤200), `steps` (req), `expected_result` (req), all required.

---

### `test_runs` (`/projects/<pid>/test-cases/<tcid>/execucoes`)

| MÃ©todo | Rota | Endpoint | Form Fields |
|--------|------|----------|-------------|
| GET | `/` | `test_runs.list_test_runs_view` | â€” |
| GET/POST | `/nova` | `test_runs.new_test_run` | `status` (passed/failed/blocked, req), `observation` (opt), `run_at` (opt, `%Y-%m-%dT%H:%M`, rotulado UTC) |
| GET | `/<id>` | `test_runs.detail_test_run` | â€” |
| GET/POST | `/<id>/editar` | `test_runs.edit_test_run` | `status`, `observation` |

**Form** (`app/web/forms/test_run_form.py`): `status` (SelectField: passed/failed/blocked, req), `observation` (opt, â‰¤65535), `run_at` (opt, `datetime-local`, formato `%Y-%m-%dT%H:%M`, rotulado **UTC**).

> **NÃ£o hÃ¡** filtro, ordenaÃ§Ã£o, paginaÃ§Ã£o na listagem (`list_test_runs_view` nÃ£o aceita query params).

---

### `bugs` (`/projects/<pid>/bugs`)

| MÃ©todo | Rota | Endpoint | Form Fields |
|--------|------|----------|-------------|
| GET | `/` | `bugs.list_bugs_view` | â€” |
| GET/POST | `/novo` | `bugs.new_bug` | `title` (req, â‰¤200), `severity` (low/medium/high/critical, req), `status` (open/in_progress/resolved, req), `description` (opt) |
| GET | `/<id>` | `bugs.detail_bug` | â€” |
| GET/POST | `/<id>/editar` | `bugs.edit_bug` | `title`, `description`, `severity`, `status` |

**Form** (`app/web/forms/bug_form.py`): `title` (req, â‰¤200), `severity` (SelectField: low/medium/high/critical), `status` (SelectField: open/in_progress/resolved), `description` (opt).

> **NÃ£o existe** rota de exclusÃ£o de bugs.

---

### `dashboard` (`/dashboard`)

| Rota | ParÃ¢metros (query) | Comportamento |
|------|-------------------|---------------|
| `GET /dashboard` | `project_id` (opcional), `severity`, `status`, `run_status` | **Totais globais** (sempre sem filtro): `total_projects`, `total_test_cases`, `total_test_runs`, `total_bugs`. **DistribuiÃ§Ãµes** filtradas por `project_id` (se vÃ¡lido) + filtros `severity`/`status`/`run_status`. |

> Totais globais sÃ£o **sempre globais** (sem filtro). DistribuiÃ§Ãµes respeitam `project_id` vÃ¡lido + filtros `severity`/`status`/`run_status`.

---

## Estrutura de Pastas

```
app/
â”œâ”€â”€ __init__.py
â”œâ”€â”€ config.py
â”œâ”€â”€ extensions.py
â”œâ”€â”€ cli/commands.py
â”œâ”€â”€ models/ (project.py, test_case.py, test_run.py, bug.py)
â”œâ”€â”€ services/ (project_service.py, test_case_service.py, test_run_service.py, bug_service.py)
â”œâ”€â”€ validators/
â”œâ”€â”€ static/style.css
<input templates/ (base.html, projects/, test_cases/, test_runs/, bugs/, dashboard/)
â””â”€â”€ web/
    â”œâ”€â”€ __init__.py
    â”œâ”€â”€ filters.py
    â”œâ”€â”€ forms/
    â”œâ”€â”€ routes/
    â””â”€â”€ utils/csrf.py
```

---

## Testes

```bash
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider
```

296 passed, 11 warnings in 8.34s
