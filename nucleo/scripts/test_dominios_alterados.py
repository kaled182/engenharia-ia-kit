"""Testes do mapa arquivo → pasta de testes (Camada 2). Só biblioteca padrão.

Rode: python3 -m unittest nucleo/scripts/test_dominios_alterados.py
"""

from __future__ import annotations

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dominios_alterados as da  # noqa: E402

CONF_FASTAPI = {
    **da.PADROES,
    "APP_ROOT": "backend/app",
    "TEST_ROOT": "backend/tests",
    "SRC_EXT": "py",
    "DOMINIOS_IGNORADOS": "core",
    "SUBDOMINIOS": "atendimento",
    "LIMITE_DOMINIO": "3",
    "BACK_CWD": "backend",
    "FRONT_ROOT": "frontend/src",
    "FRONT_SUBDOMINIOS": "components",
    "FRONT_CWD": "frontend",
}
CONF_RAILS = {
    **da.PADROES,
    "APP_ROOT": "app",
    "TEST_ROOT": "spec",
    "SRC_EXT": "rb",
    "TEST_GLOB": "*_spec.rb",
    "TEST_PADRAO": "{mod}_spec.rb",
    "DOMINIOS_IGNORADOS": "assets",
}
CONF_DJANGO = {
    **da.PADROES,
    "APP_ROOT": "apps",
    "TEST_ROOT": "apps",
    "TEST_SUBDIR": "tests",
    "SRC_EXT": "py",
}


def _git(raiz: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(raiz), "-c", "user.name=t", "-c", "user.email=t@t", *args],
        check=True,
        capture_output=True,
    )


def _escrever(raiz: Path, *caminhos: str) -> None:
    for c in caminhos:
        p = raiz / c
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x\n", encoding="utf-8")


class TestDominio(unittest.TestCase):
    def test_fastapi_primeiro_nivel(self) -> None:
        r = da.Regras.de_conf(CONF_FASTAPI)
        self.assertEqual(da.dominio_back("backend/app/cobranca/service.py", r), "cobranca")
        self.assertEqual(da.dominio_back("backend/tests/cobranca/test_x.py", r), "cobranca")

    def test_ignorados_e_soltos(self) -> None:
        r = da.Regras.de_conf(CONF_FASTAPI)
        self.assertIsNone(da.dominio_back("backend/app/core/db.py", r))
        self.assertIsNone(da.dominio_back("backend/app/main.py", r))
        self.assertIsNone(da.dominio_back("backend/app/_priv/x.py", r))
        self.assertIsNone(da.dominio_back("README.md", r))

    def test_subdominio(self) -> None:
        r = da.Regras.de_conf(CONF_FASTAPI)
        self.assertEqual(da.dominio_back("backend/app/atendimento/agente/x.py", r), "atendimento/agente")
        self.assertEqual(da.dominio_back("backend/app/atendimento/x.py", r), "atendimento/.")

    def test_rails_e_django(self) -> None:
        rr = da.Regras.de_conf(CONF_RAILS)
        self.assertEqual(da.dominio_back("app/models/user.rb", rr), "models")
        self.assertEqual(da.dominio_back("spec/models/user_spec.rb", rr), "models")
        self.assertIsNone(da.dominio_back("app/assets/x.css", rr))
        rd = da.Regras.de_conf(CONF_DJANGO)
        self.assertEqual(da.dominio_back("apps/billing/models.py", rd), "billing")
        self.assertEqual(da.dominio_back("apps/billing/tests/test_models.py", rd), "billing")

    def test_front(self) -> None:
        r = da.Regras.de_conf(CONF_FASTAPI)
        self.assertEqual(da.dominio_front("frontend/src/components/pedidos/A.vue", r), "components/pedidos")
        self.assertEqual(da.dominio_front("frontend/src/views/X.vue", r), "views")
        self.assertIsNone(da.dominio_front("frontend/src/main.ts", r))
        self.assertIsNone(da.dominio_front("frontend/src/components/A.vue", r))

    def test_ler_conf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / ".ia-kit.conf"
            p.write_text("# comentário\nAPP_ROOT=\"src\"\nLINT_REGEX='\\.py$'\n\nX=1\n", encoding="utf-8")
            conf = da.ler_conf(p)
        self.assertEqual(conf["APP_ROOT"], "src")
        self.assertEqual(conf["LINT_REGEX"], "\\.py$")
        self.assertEqual(conf["X"], "1")
        self.assertEqual(conf["BRANCH_INTEGRACAO"], "main")


class TestSelecaoNoRepo(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        _git(self.raiz, "init", "-q", "-b", "main")
        _escrever(
            self.raiz,
            "backend/app/cobranca/service.py",
            "backend/tests/cobranca/test_service.py",
            "backend/app/agente/prompt.py",
            *[f"backend/tests/agente/test_{n}.py" for n in ("prompt", "a", "b", "c")],
            "backend/app/atendimento/fila.py",
            "backend/tests/atendimento/test_fila.py",
            "backend/tests/atendimento/voz/test_voz.py",
            "frontend/src/components/pedidos/A.vue",
            "frontend/src/components/pedidos/__tests__/A.spec.ts",
            "frontend/src/views/X.vue",
        )
        _git(self.raiz, "add", "-A")
        _git(self.raiz, "commit", "-q", "-m", "base")
        self.r = da.Regras.de_conf(CONF_FASTAPI)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _mudar(self, *caminhos: str) -> list[str]:
        for c in caminhos:
            (self.raiz / c).parent.mkdir(parents=True, exist_ok=True)
            (self.raiz / c).write_text("mudou\n", encoding="utf-8")
        return da.alterados(self.raiz, "HEAD")

    def test_pasta_do_dominio(self) -> None:
        arq = self._mudar("backend/app/cobranca/service.py")
        self.assertEqual(da.selecao_back(self.raiz, arq, self.r), ["tests/cobranca"])

    def test_dominio_grande_vai_pelo_espelho(self) -> None:
        arq = self._mudar("backend/app/agente/prompt.py")
        self.assertEqual(
            da.selecao_back(self.raiz, arq, self.r),
            ["#grande agente 4", "tests/agente/test_prompt.py"],
        )

    def test_subdominio_solto_so_testes_soltos(self) -> None:
        arq = self._mudar("backend/app/atendimento/fila.py")
        self.assertEqual(da.selecao_back(self.raiz, arq, self.r), ["tests/atendimento/test_fila.py"])

    def test_arquivo_novo_conta(self) -> None:
        arq = self._mudar("backend/app/cobranca/novo.py")
        self.assertIn("backend/app/cobranca/novo.py", arq)
        self.assertEqual(da.selecao_back(self.raiz, arq, self.r), ["tests/cobranca"])

    def test_sem_testes_nao_escolhe(self) -> None:
        arq = self._mudar("backend/app/estoque/x.py")
        self.assertEqual(da.selecao_back(self.raiz, arq, self.r), [])

    def test_front_so_com_specs(self) -> None:
        arq = self._mudar("frontend/src/components/pedidos/A.vue", "frontend/src/views/X.vue")
        self.assertEqual(da.selecao_front(self.raiz, arq, self.r), ["src/components/pedidos"])

    def test_main_com_conf_e_base(self) -> None:
        (self.raiz / ".ia-kit.conf").write_text(
            "APP_ROOT=\"backend/app\"\nTEST_ROOT=\"backend/tests\"\nBACK_CWD=\"backend\"\n",
            encoding="utf-8",
        )
        self._mudar("backend/app/cobranca/service.py")
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            rc = da.main(["back", "--raiz", str(self.raiz), "--base", "HEAD"])
        self.assertEqual(rc, 0)
        self.assertEqual(saida.getvalue().strip(), "tests/cobranca")

    def test_base_inexistente_devolve_2(self) -> None:
        rc = da.main(["back", "--raiz", str(self.raiz), "--base", "naoexiste"])
        self.assertEqual(rc, 2)

    def test_base_cai_na_branch_sem_remota(self) -> None:
        self.assertEqual(da.resolver_base(self.raiz, None, "main"), "main")


if __name__ == "__main__":
    unittest.main()
