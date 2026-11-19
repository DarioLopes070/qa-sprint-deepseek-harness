"""Testes de integração para Dashboard."""

import pytest
from app import db
from app.models import Project, TestCase, TestRun, Bug, TestRunStatus, BugSeverity, BugStatus
from html.parser import HTMLParser


class MetricParser(HTMLParser):
    """Parser para extrair métricas do HTML via data-* attributes."""

    def __init__(self):
        super().__init__()
        self.metrics = {}
        self.distributions = {}
        self._current_metric = None
        self._current_dist = None
        self._in_bucket = False
        self._current_bucket = None
        self._expect_value_span = False

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "div":
            if "data-metric" in attrs_dict:
                self._current_metric = attrs_dict["data-metric"]
                if "data-value" in attrs_dict:
                    self.metrics[attrs_dict["data-metric"]] = attrs_dict["data-value"]
            if "data-distribution" in attrs_dict:
                self._current_dist = attrs_dict["data-distribution"]
                if self._current_dist not in self.distributions:
                    self.distributions[self._current_dist] = {}
            if "data-bucket" in attrs_dict:
                self._current_bucket = attrs_dict["data-bucket"]
                self._in_bucket = True
        if tag == "span" and self._in_bucket and self._current_dist and self._current_bucket:
            if "data-value" in attrs_dict:
                self.distributions[self._current_dist][self._current_bucket] = attrs_dict["data-value"]
                self._expect_value_span = True

    def handle_data(self, data):
        data = data.strip()
        if data and self._current_metric and self._current_metric not in self.metrics:
            self.metrics[self._current_metric] = data
            self._current_metric = None
        self._expect_value_span = False

    def handle_endtag(self, tag):
        if tag == "div" and self._in_bucket:
            self._in_bucket = False
            self._current_bucket = None
            # Não resetar _current_dist aqui - só resetar quando a distribuição termina


def parse_dashboard(html):
    """Parseia HTML do dashboard e retorna métricas e distribuições."""
    parser = MetricParser()
    parser.feed(html)
    return parser.metrics, parser.distributions


def assert_global(metrics, dists):
    """Assert que métricas e distribuições correspondem ao estado global sem filtros."""
    # Totais globais
    assert metrics["total_projects"] == "2"
    assert metrics["total_test_cases"] == "3"
    assert metrics["total_test_runs"] == "3"
    assert metrics["total_bugs"] == "3"
    # Distribuições globais
    assert dists["test_runs_by_status"]["passed"] == "1"
    assert dists["test_runs_by_status"]["failed"] == "1"
    assert dists["test_runs_by_status"]["blocked"] == "1"
    assert dists["bugs_by_severity"]["low"] == "0"
    assert dists["bugs_by_severity"]["medium"] == "1"
    assert dists["bugs_by_severity"]["high"] == "1"
    assert dists["bugs_by_severity"]["critical"] == "1"
    assert dists["bugs_by_status"]["open"] == "1"
    assert dists["bugs_by_status"]["in_progress"] == "1"
    assert dists["bugs_by_status"]["resolved"] == "1"


class NavLinkParser(HTMLParser):
    """Parser para verificar links no <nav>."""

    def __init__(self):
        super().__init__()
        self.in_nav = False
        self.nav_links = []  # list of (href, text)
        self._current_href = None
        self._current_text = []

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "nav":
            self.in_nav = True
        if tag == "a" and self.in_nav and "href" in attrs_dict:
            self._current_href = attrs_dict["href"]
            self._current_text = []

    def handle_data(self, data):
        if self._current_href is not None:
            self._current_text.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "a" and self._current_href is not None:
            self.nav_links.append((self._current_href, "".join(self._current_text)))
            self._current_href = None
            self._current_text = []
        if tag == "nav":
            self.in_nav = False


def parse_nav_links(html):
    parser = NavLinkParser()
    parser.feed(html)
    return parser.nav_links


def parse_dashboard(html):
    """Parseia HTML do dashboard e retorna métricas e distribuições."""
    parser = MetricParser()
    parser.feed(html)
    return parser.metrics, parser.distributions


@pytest.fixture
def project_a(db):
    p = Project(name="Projeto Alpha")
    db.session.add(p)
    db.session.commit()
    return db.session.get(Project, p.id)


@pytest.fixture
def project_b(db):
    p = Project(name="Projeto Beta")
    db.session.add(p)
    db.session.commit()
    return db.session.get(Project, p.id)


@pytest.fixture
def tc_a1(db, project_a):
    tc = TestCase(
        project_id=project_a.id,
        title="TC A1",
        steps="Passos A1",
        expected_result="Resultado A1",
    )
    db.session.add(tc)
    db.session.commit()
    return db.session.get(TestCase, tc.id)


@pytest.fixture
def tc_a2(db, project_a):
    tc = TestCase(
        project_id=project_a.id,
        title="TC A2",
        steps="Passos A2",
        expected_result="Resultado A2",
    )
    db.session.add(tc)
    db.session.commit()
    return db.session.get(TestCase, tc.id)


@pytest.fixture
def tc_b1(db, project_b):
    tc = TestCase(
        project_id=project_b.id,
        title="TC B1",
        steps="Passos B1",
        expected_result="Resultado B1",
    )
    db.session.add(tc)
    db.session.commit()
    return db.session.get(TestCase, tc.id)


@pytest.fixture
def run_a1(db, tc_a1):
    tr = TestRun(test_case_id=tc_a1.id, status=TestRunStatus.PASSED)
    db.session.add(tr)
    db.session.commit()
    return db.session.get(TestRun, tr.id)


@pytest.fixture
def run_a2(db, tc_a2):
    tr = TestRun(test_case_id=tc_a2.id, status=TestRunStatus.FAILED)
    db.session.add(tr)
    db.session.commit()
    return db.session.get(TestRun, tr.id)


@pytest.fixture
def run_b1(db, tc_b1):
    tr = TestRun(test_case_id=tc_b1.id, status=TestRunStatus.BLOCKED)
    db.session.add(tr)
    db.session.commit()
    return db.session.get(TestRun, tr.id)


@pytest.fixture
def bug_a1(db, project_a):
    b = Bug(
        project_id=project_a.id,
        title="Bug A1",
        severity=BugSeverity.HIGH,
        status=BugStatus.OPEN,
    )
    db.session.add(b)
    db.session.commit()
    return db.session.get(Bug, b.id)


@pytest.fixture
def bug_a2(db, project_a):
    b = Bug(
        project_id=project_a.id,
        title="Bug A2",
        severity=BugSeverity.MEDIUM,
        status=BugStatus.IN_PROGRESS,
    )
    db.session.add(b)
    db.session.commit()
    return db.session.get(Bug, b.id)


@pytest.fixture
def bug_b1(db, project_b):
    b = Bug(
        project_id=project_b.id,
        title="Bug B1",
        severity=BugSeverity.CRITICAL,
        status=BugStatus.RESOLVED,
    )
    db.session.add(b)
    db.session.commit()
    return db.session.get(Bug, b.id)


@pytest.fixture
def populated_db(project_a, project_b, tc_a1, tc_a2, tc_b1, run_a1, run_a2, run_b1, bug_a1, bug_a2, bug_b1):
    """Fixture que garante que todos os dados foram criados."""
    pass


class TestDashboardView:
    def test_dashboard_canonical_url_get_200(self, client):
        resp = client.get("/dashboard")
        assert resp.status_code == 200

    def test_dashboard_renders_all_7_cards(self, client, populated_db):
        resp = client.get("/dashboard")
        assert resp.status_code == 200
        html = resp.get_data(as_text=True)

        # 4 totais globais
        assert 'data-metric="total_projects"' in html
        assert 'data-metric="total_test_cases"' in html
        assert 'data-metric="total_test_runs"' in html
        assert 'data-metric="total_bugs"' in html

        # 3 distribuições
        assert 'data-distribution="test_runs_by_status"' in html
        assert 'data-distribution="bugs_by_severity"' in html
        assert 'data-distribution="bugs_by_status"' in html

    def test_dashboard_filter_project_id_valid(self, client, project_a, populated_db):
        resp = client.get(f"/dashboard?project_id={project_a.id}")
        assert resp.status_code == 200
        html = resp.get_data(as_text=True)
        metrics, dists = parse_dashboard(html)

        # Totais globais inalterados
        assert metrics["total_projects"] == "2"
        assert metrics["total_test_cases"] == "3"
        assert metrics["total_test_runs"] == "3"
        assert metrics["total_bugs"] == "3"

        # Distribuições filtradas para project_a
        assert dists["test_runs_by_status"]["passed"] == "1"
        assert dists["test_runs_by_status"]["failed"] == "1"
        assert dists["test_runs_by_status"]["blocked"] == "0"
        assert dists["bugs_by_severity"]["high"] == "1"
        assert dists["bugs_by_severity"]["medium"] == "1"
        assert dists["bugs_by_severity"]["critical"] == "0"
        assert dists["bugs_by_severity"]["low"] == "0"
        assert dists["bugs_by_status"]["open"] == "1"
        assert dists["bugs_by_status"]["in_progress"] == "1"
        assert dists["bugs_by_status"]["resolved"] == "0"

    @pytest.mark.parametrize("pid", ["", "0", "-1", "abc", "99999"])
    def test_dashboard_filter_project_id_invalid_ignored(self, client, populated_db, pid):
        resp = client.get(f"/dashboard?project_id={pid}")
        assert resp.status_code == 200
        html = resp.get_data(as_text=True)
        metrics, dists = parse_dashboard(html)
        assert_global(metrics, dists)


class TestDashboardMetricsAccuracy:
    def test_metric_total_projects(self, client, populated_db):
        resp = client.get("/dashboard")
        html = resp.get_data(as_text=True)
        metrics, _ = parse_dashboard(html)
        assert metrics["total_projects"] == "2"

    def test_metric_total_test_cases(self, client, populated_db):
        resp = client.get("/dashboard")
        html = resp.get_data(as_text=True)
        metrics, _ = parse_dashboard(html)
        assert metrics["total_test_cases"] == "3"

    def test_metric_total_test_runs(self, client, populated_db):
        resp = client.get("/dashboard")
        html = resp.get_data(as_text=True)
        metrics, _ = parse_dashboard(html)
        assert metrics["total_test_runs"] == "3"

    def test_metric_total_bugs(self, client, populated_db):
        resp = client.get("/dashboard")
        html = resp.get_data(as_text=True)
        metrics, _ = parse_dashboard(html)
        assert metrics["total_bugs"] == "3"

    def test_metric_test_runs_by_status_all_buckets(self, client, populated_db):
        resp = client.get("/dashboard")
        html = resp.get_data(as_text=True)
        _, dists = parse_dashboard(html)
        assert dists["test_runs_by_status"]["passed"] == "1"
        assert dists["test_runs_by_status"]["failed"] == "1"
        assert dists["test_runs_by_status"]["blocked"] == "1"
        # Soma dos buckets
        total = sum(int(v) for v in dists["test_runs_by_status"].values())
        assert total == 3

    def test_metric_bugs_by_severity_all_buckets(self, client, populated_db):
        resp = client.get("/dashboard")
        html = resp.get_data(as_text=True)
        _, dists = parse_dashboard(html)
        assert dists["bugs_by_severity"]["high"] == "1"
        assert dists["bugs_by_severity"]["medium"] == "1"
        assert dists["bugs_by_severity"]["critical"] == "1"
        assert dists["bugs_by_severity"]["low"] == "0"
        total = sum(int(v) for v in dists["bugs_by_severity"].values())
        assert total == 3

    def test_metric_bugs_by_status_all_buckets(self, client, populated_db):
        resp = client.get("/dashboard")
        html = resp.get_data(as_text=True)
        _, dists = parse_dashboard(html)
        assert dists["bugs_by_status"]["open"] == "1"
        assert dists["bugs_by_status"]["in_progress"] == "1"
        assert dists["bugs_by_status"]["resolved"] == "1"
        total = sum(int(v) for v in dists["bugs_by_status"].values())
        assert total == 3


class TestDashboardFiltersIntegration:
    def test_filter_project_valid_cascades_to_all_distributions(self, client, project_a, populated_db):
        resp = client.get(f"/dashboard?project_id={project_a.id}")
        html = resp.get_data(as_text=True)
        _, dists = parse_dashboard(html)

        assert dists["test_runs_by_status"]["passed"] == "1"
        assert dists["test_runs_by_status"]["failed"] == "1"
        assert dists["test_runs_by_status"]["blocked"] == "0"
        assert dists["bugs_by_severity"]["high"] == "1"
        assert dists["bugs_by_severity"]["medium"] == "1"
        assert dists["bugs_by_severity"]["critical"] == "0"
        assert dists["bugs_by_severity"]["low"] == "0"
        assert dists["bugs_by_status"]["open"] == "1"
        assert dists["bugs_by_status"]["in_progress"] == "1"
        assert dists["bugs_by_status"]["resolved"] == "0"

    def test_filter_project_valid_plus_severity_valid(self, client, project_a, populated_db):
        resp = client.get(f"/dashboard?project_id={project_a.id}&severity=high")
        html = resp.get_data(as_text=True)
        _, dists = parse_dashboard(html)

        # Bugs por severidade filtrado
        assert dists["bugs_by_severity"]["high"] == "1"
        assert dists["bugs_by_severity"]["medium"] == "0"
        assert dists["bugs_by_severity"]["critical"] == "0"
        assert dists["bugs_by_severity"]["low"] == "0"
        # Outras distribuições iguais ao filtro apenas por project_id
        assert dists["test_runs_by_status"]["passed"] == "1"
        assert dists["bugs_by_status"]["open"] == "1"

    def test_filter_project_nonexistent_plus_severity_valid(self, client, populated_db):
        resp = client.get("/dashboard?project_id=99999&severity=high")
        html = resp.get_data(as_text=True)
        _, dists = parse_dashboard(html)

        # Projeto ignorado, severidade aplicada globalmente
        assert dists["bugs_by_severity"]["high"] == "1"
        assert dists["bugs_by_severity"]["medium"] == "0"
        assert dists["bugs_by_severity"]["critical"] == "0"
        assert dists["bugs_by_severity"]["low"] == "0"
        # Distribuições não afetadas por severity mantêm valores globais
        assert dists["test_runs_by_status"]["passed"] == "1"
        assert dists["test_runs_by_status"]["failed"] == "1"
        assert dists["test_runs_by_status"]["blocked"] == "1"
        assert dists["bugs_by_status"]["open"] == "1"
        assert dists["bugs_by_status"]["in_progress"] == "1"
        assert dists["bugs_by_status"]["resolved"] == "1"

    def test_filter_project_valid_plus_severity_valid_plus_run_status_invalid(self, client, project_a, populated_db):
        resp = client.get(f"/dashboard?project_id={project_a.id}&severity=high&run_status=foo")
        html = resp.get_data(as_text=True)
        _, dists = parse_dashboard(html)

        # Severity válido aplicado
        assert dists["bugs_by_severity"]["high"] == "1"
        assert dists["bugs_by_severity"]["medium"] == "0"
        # run_status inválido ignorado
        assert dists["test_runs_by_status"]["passed"] == "1"
        assert dists["test_runs_by_status"]["failed"] == "1"
        assert dists["test_runs_by_status"]["blocked"] == "0"

    def test_filter_severity_only_affects_bugs_by_severity(self, client, populated_db):
        resp = client.get("/dashboard?severity=high")
        html = resp.get_data(as_text=True)
        _, dists = parse_dashboard(html)

        assert dists["bugs_by_severity"]["high"] == "1"
        assert dists["bugs_by_severity"]["medium"] == "0"
        assert dists["bugs_by_severity"]["critical"] == "0"
        assert dists["bugs_by_severity"]["low"] == "0"
        # Outras distribuições globais
        assert dists["test_runs_by_status"]["passed"] == "1"
        assert dists["bugs_by_status"]["open"] == "1"

    def test_filter_status_only_affects_bugs_by_status(self, client, populated_db):
        resp = client.get("/dashboard?status=open")
        html = resp.get_data(as_text=True)
        _, dists = parse_dashboard(html)

        assert dists["bugs_by_status"]["open"] == "1"
        assert dists["bugs_by_status"]["in_progress"] == "0"
        assert dists["bugs_by_status"]["resolved"] == "0"
        assert dists["test_runs_by_status"]["passed"] == "1"

    def test_filter_run_status_only_affects_runs_by_status(self, client, populated_db):
        resp = client.get("/dashboard?run_status=passed")
        html = resp.get_data(as_text=True)
        _, dists = parse_dashboard(html)

        assert dists["test_runs_by_status"]["passed"] == "1"
        assert dists["test_runs_by_status"]["failed"] == "0"
        assert dists["test_runs_by_status"]["blocked"] == "0"
        assert dists["bugs_by_severity"]["high"] == "1"

    def test_filter_combined_project_status_run_status(self, client, project_a, populated_db):
        resp = client.get(f"/dashboard?project_id={project_a.id}&status=in_progress&run_status=failed")
        html = resp.get_data(as_text=True)
        _, dists = parse_dashboard(html)

        # Bugs por status filtrado
        assert dists["bugs_by_status"]["in_progress"] == "1"
        assert dists["bugs_by_status"]["open"] == "0"
        assert dists["bugs_by_status"]["resolved"] == "0"
        # Runs por status filtrado
        assert dists["test_runs_by_status"]["failed"] == "1"
        assert dists["test_runs_by_status"]["passed"] == "0"
        # Bugs por severidade apenas project_id
        assert dists["bugs_by_severity"]["high"] == "1"
        assert dists["bugs_by_severity"]["medium"] == "1"

    def test_filter_multiple_invalid_enums_ignored(self, client, populated_db):
        resp = client.get("/dashboard?severity=xyz&status=foo&run_status=bar")
        html = resp.get_data(as_text=True)
        metrics, dists = parse_dashboard(html)
        assert_global(metrics, dists)


class TestDashboardTemplate:
    def test_dashboard_link_in_base_menu(self, client):
        resp = client.get("/dashboard")
        html = resp.get_data(as_text=True)
        nav_links = parse_nav_links(html)
        assert len(nav_links) >= 3
        # Ordem: Projetos, Dashboard, Novo Projeto
        assert nav_links[0][0] == "/projects/" and "Projetos" in nav_links[0][1]
        assert nav_links[1][0] == "/dashboard" and "Dashboard" in nav_links[1][1]
        assert nav_links[2][0] == "/projects/novo" and "Novo Projeto" in nav_links[2][1]

    def test_dashboard_empty_state_all_buckets_zero(self, client):
        # BD vazio (sem populated_db)
        resp = client.get("/dashboard")
        html = resp.get_data(as_text=True)
        metrics, dists = parse_dashboard(html)

        assert metrics["total_projects"] == "0"
        assert metrics["total_test_cases"] == "0"
        assert metrics["total_test_runs"] == "0"
        assert metrics["total_bugs"] == "0"
        # Todos os buckets renderizados com 0
        assert dists["test_runs_by_status"]["passed"] == "0"
        assert dists["test_runs_by_status"]["failed"] == "0"
        assert dists["test_runs_by_status"]["blocked"] == "0"
        assert dists["bugs_by_severity"]["low"] == "0"
        assert dists["bugs_by_severity"]["medium"] == "0"
        assert dists["bugs_by_severity"]["high"] == "0"
        assert dists["bugs_by_severity"]["critical"] == "0"
        assert dists["bugs_by_status"]["open"] == "0"
        assert dists["bugs_by_status"]["in_progress"] == "0"
        assert dists["bugs_by_status"]["resolved"] == "0"


class TestDashboardProjectSelector:
    def test_dashboard_project_selector_lists_all_projects(self, client, project_a, project_b, populated_db):
        # Com project_id válido = project_a
        resp = client.get(f"/dashboard?project_id={project_a.id}")
        assert resp.status_code == 200
        html = resp.get_data(as_text=True)

        # Deve ter as opções: "", project_a.id, project_b.id
        assert 'value=""' in html
        assert f'value="{project_a.id}" selected' in html
        assert f'value="{project_b.id}"' in html and 'selected' not in html.split(f'value="{project_b.id}"')[1].split('>')[0]

        # Com project_id inválido (abc), nenhuma opção selected e nenhuma com value "abc"
        resp2 = client.get("/dashboard?project_id=abc")
        assert resp2.status_code == 200
        html2 = resp2.get_data(as_text=True)
        assert 'value=""' in html2
        assert f'value="{project_a.id}"' in html2
        assert f'value="{project_b.id}"' in html2
        # Nenhuma selected (vazio é o default do "Todos")
        assert ' selected' not in html2 or 'value="" selected' in html2
        # Nenhuma opção com value "abc"
        assert 'value="abc"' not in html2