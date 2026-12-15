"""Contratos da dupla: autenticação sanitizada, escopo Git e falhas explícitas."""
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("dupla", KIT / "nucleo/scripts/dupla_ia.py")
dupla = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dupla)
RUN_REAL = subprocess.run


class TestLogin(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def consultar(self, nome, rc, texto):
        with patch.object(dupla.shutil, "which", return_value="/cli"), patch.object(
            dupla.subprocess, "run",
            return_value=subprocess.CompletedProcess([], rc, texto, "SEGREDO stderr"),
        ):
            return dupla.consultar_login(nome, self.raiz)

    def test_claude_exige_booleano_verdadeiro_e_saida_zero(self):
        for rc, texto, esperado in [
            (0, '{"loggedIn":true}', "autenticado"),
            (0, '{"loggedIn":"true"}', "nao_confirmado"),
            (2, '{"loggedIn":true}', "nao_confirmado"),
            (1, '{"loggedIn":false}', "nao_autenticado"),
            (0, 'SEGREDO texto invalido', "nao_confirmado"),
            (0, '[]', "nao_confirmado"),
        ]:
            with self.subTest(rc=rc, texto=texto):
                self.assertEqual(self.consultar("claude", rc, texto), esperado)

    def test_codex_usa_contrato_de_exit_status(self):
        for rc, esperado in [(0, "autenticado"), (1, "nao_autenticado"), (5, "nao_confirmado")]:
            self.assertEqual(self.consultar("codex", rc, "SEGREDO conta"), esperado)

    def test_ausencia_e_timeout_nao_sao_login(self):
        with patch.object(dupla.shutil, "which", return_value=None):
            self.assertEqual(dupla.consultar_login("claude", self.raiz), "ausente")
        with patch.object(dupla.shutil, "which", return_value="/cli"), patch.object(
            dupla.subprocess, "run",
            side_effect=subprocess.TimeoutExpired("SEGREDO", 4, output="SEGREDO"),
        ):
            self.assertEqual(dupla.consultar_login("claude", self.raiz), "nao_confirmado")

    def test_diagnostico_e_hook_nao_expoem_output_do_login(self):
        def fake(args, **kwargs):
            self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
            texto = '{"loggedIn":true,"email":"SEGREDO","token":"SEGREDO"}'
            return subprocess.CompletedProcess(args, 0, texto, "SEGREDO stderr")
        with patch.object(dupla.shutil, "which", return_value="/cli"), patch.object(
            dupla.subprocess, "run", side_effect=fake,
        ):
            for modo in ("json", "hook", "texto"):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    dupla.mostrar_status(self.raiz, modo == "json", modo == "hook")
                self.assertNotIn("SEGREDO", out.getvalue())
                if modo == "json":
                    self.assertTrue(json.loads(out.getvalue())["dupla_ativa"])
                if modo == "hook":
                    contexto = json.loads(out.getvalue())["hookSpecificOutput"]
                    self.assertEqual(contexto["hookEventName"], "SessionStart")
                    self.assertIn("make revisao-ia", contexto["additionalContext"])

    def test_um_login_faltante_desativa_a_dupla(self):
        with patch.object(dupla, "consultar_login",
                          side_effect=lambda nome, raiz: "autenticado" if nome == "claude" else "ausente"):
            self.assertFalse(dupla.estado(self.raiz)["dupla_ativa"])


class TestRevisao(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temp.name)
        self.env = {**os.environ, "GIT_AUTHOR_NAME": "Teste", "GIT_COMMITTER_NAME": "Teste",
                    "GIT_AUTHOR_EMAIL": "teste@example.invalid", "GIT_COMMITTER_EMAIL": "teste@example.invalid",
                    "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
        self.g("init", "-q", "-b", "main")
        (self.raiz / ".ia-kit.conf").write_text('BRANCH_INTEGRACAO="main"\n', encoding="utf-8")
        (self.raiz / "arquivo.txt").write_text("base\n", encoding="utf-8")
        self.commit("base")
        self.base_sha = self.g("rev-parse", "HEAD")
        self.g("checkout", "-q", "-b", "entrega")

    def tearDown(self):
        self.temp.cleanup()

    def g(self, *args):
        return RUN_REAL(["git", "-C", str(self.raiz), *args], env=self.env,
                        capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, msg):
        self.g("add", "-A")
        self.g("commit", "-q", "-m", msg)

    def executar(self, base="", falha=0, timeout=False):
        chamadas = []
        def fake(args, **kwargs):
            if args[0] == "/fake/codex":
                chamadas.append((args, kwargs))
                if timeout:
                    raise subprocess.TimeoutExpired(args, 900)
                return subprocess.CompletedProcess(args, falha)
            return RUN_REAL(args, **kwargs)
        out, err = io.StringIO(), io.StringIO()
        with patch.object(dupla, "consultar_login", return_value="autenticado"), patch.object(
            dupla.shutil, "which", return_value="/fake/codex",
        ), patch.object(dupla.subprocess, "run", side_effect=fake), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = dupla.revisar(self.raiz, base)
        return rc, chamadas, out.getvalue() + err.getvalue()

    def alterar_commit_e_arquivo_novo(self):
        (self.raiz / "arquivo.txt").write_text("commit novo\n", encoding="utf-8")
        self.commit("mudanca")
        (self.raiz / "novo.txt").write_text("arquivo ainda nao commitado\n", encoding="utf-8")

    def test_commits_e_nao_commitados_recebem_revisoes_separadas(self):
        self.alterar_commit_e_arquivo_novo()
        rc, chamadas, texto = self.executar()
        self.assertEqual(rc, 0, texto)
        self.assertEqual(len(chamadas), 2)
        self.assertEqual(chamadas[0][0][-2:], ["--base", self.base_sha])
        self.assertEqual(chamadas[1][0][-1], "--uncommitted")
        for args, kwargs in chamadas:
            self.assertIn('model_provider="openai"', args)
            self.assertIn("read-only", args)
            self.assertIn("never", args)
            self.assertNotIn("--trust", args)
            self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
        self.assertIn("não significa aprovação", texto)

    def test_so_mudancas_locais(self):
        (self.raiz / "novo.txt").write_text("novo\n", encoding="utf-8")
        rc, chamadas, _ = self.executar()
        self.assertEqual(rc, 0)
        self.assertEqual(len(chamadas), 1)
        self.assertEqual(chamadas[0][0][-1], "--uncommitted")

    def test_so_commits(self):
        (self.raiz / "arquivo.txt").write_text("novo\n", encoding="utf-8")
        self.commit("novo")
        rc, chamadas, _ = self.executar()
        self.assertEqual(rc, 0)
        self.assertEqual(len(chamadas), 1)
        self.assertEqual(chamadas[0][0][-2:], ["--base", self.base_sha])

    def test_base_explicita_invalida_nao_faz_fallback(self):
        self.alterar_commit_e_arquivo_novo()
        for base in ("nao-existe", "--help"):
            rc, chamadas, texto = self.executar(base)
            self.assertNotEqual(rc, 0)
            self.assertFalse(chamadas)
            self.assertIn("pendente", texto)

    def test_conf_nao_e_executada_pelo_shell(self):
        (self.raiz / ".ia-kit.conf").write_text(
            'BRANCH_INTEGRACAO="$(touch arquivo-injetado)"\n', encoding="utf-8")
        rc, chamadas, _ = self.executar()
        self.assertNotEqual(rc, 0)
        self.assertFalse(chamadas)
        self.assertFalse((self.raiz / "arquivo-injetado").exists())

    def test_commits_locais_sem_push_entram_pela_base_remota(self):
        # P2 da revisão do PR #1: com a main local à frente de origin/main, a base
        # local escondia os commits e a revisão saía com 0 sem rodar.
        self.g("update-ref", "refs/remotes/origin/main", self.base_sha)
        self.g("checkout", "-q", "main")
        (self.raiz / "arquivo.txt").write_text("local sem push\n", encoding="utf-8")
        self.commit("local")
        rc, chamadas, texto = self.executar()
        self.assertEqual(rc, 0, texto)
        self.assertEqual(len(chamadas), 1)
        self.assertEqual(chamadas[0][0][-2:], ["--base", self.base_sha])

    def test_conf_com_aspas_simples_e_sem_aspas(self):
        self.g("branch", "develop", self.base_sha)
        (self.raiz / "arquivo.txt").write_text("novo\n", encoding="utf-8")
        self.commit("novo")
        for linha in ("BRANCH_INTEGRACAO='develop'\n", "BRANCH_INTEGRACAO=develop  # comentário\n"):
            (self.raiz / ".ia-kit.conf").write_text(linha, encoding="utf-8")
            self.assertEqual(dupla.resolver_base(self.raiz, None), ("develop", self.base_sha))

    def test_ramo_configurado_ausente_nao_cai_em_main(self):
        (self.raiz / ".ia-kit.conf").write_text('BRANCH_INTEGRACAO="develop"\n', encoding="utf-8")
        (self.raiz / "novo.txt").write_text("novo\n", encoding="utf-8")
        rc, chamadas, texto = self.executar()
        self.assertNotEqual(rc, 0)
        self.assertFalse(chamadas)
        self.assertIn("develop", texto)

    def test_base_cmd_nao_e_executado_e_avisa(self):
        (self.raiz / ".ia-kit.conf").write_text(
            'BRANCH_INTEGRACAO="main"\nBASE_CMD="touch base-cmd-rodou"\n', encoding="utf-8")
        rc, _, texto = self.executar()
        self.assertEqual(rc, 0, texto)
        self.assertFalse((self.raiz / "base-cmd-rodou").exists())
        self.assertIn("BASE_CMD não é executado", texto)

    def test_sem_mudanca_nao_afirma_revisao_executada(self):
        rc, chamadas, texto = self.executar()
        self.assertEqual(rc, 0)
        self.assertFalse(chamadas)
        self.assertIn("nenhuma revisão foi executada", texto)

    def test_falha_ou_timeout_na_primeira_revisao_para_sem_repetir(self):
        self.alterar_commit_e_arquivo_novo()
        for timeout in (False, True):
            rc, chamadas, texto = self.executar(falha=3, timeout=timeout)
            self.assertNotEqual(rc, 0)
            self.assertEqual(len(chamadas), 1)
            self.assertIn("pendente", texto)
            self.assertNotIn("Revisão concluída", texto)

    def test_sem_login_nao_executa_revisao(self):
        out = io.StringIO()
        with patch.object(dupla, "consultar_login", return_value="nao_confirmado"), patch.object(
            dupla.subprocess, "run",
        ) as run, contextlib.redirect_stderr(out):
            self.assertEqual(dupla.revisar(self.raiz, None), 1)
            run.assert_not_called()


class TestInstalacao(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temp.name)
        self.fontes = [{"name": "openai-codex", "source": "github",
                        "repo": dupla.PLUGIN_REPO, "ref": dupla.PLUGIN_REF}]
        self.plugin = {"id": dupla.PLUGIN, "version": "1.0.6", "scope": "project",
                       "enabled": True, "projectPath": str(self.raiz)}

    def tearDown(self):
        self.temp.cleanup()

    def executar(self, fontes=None, plugins=None):
        out = io.StringIO()
        with patch.object(dupla.shutil, "which", return_value="/fake/claude"), patch.object(
            dupla, "git", return_value=str(self.raiz),
        ), patch.object(dupla, "listar_cli", side_effect=[
            self.fontes if fontes is None else fontes,
            [self.plugin] if plugins is None else plugins,
        ]), patch.object(dupla.subprocess, "run",
                        return_value=subprocess.CompletedProcess([], 0)) as run, contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = dupla.instalar_plugin(self.raiz)
        return rc, run.call_args_list, out.getvalue()

    def test_confirma_projeto_e_nunca_instala_no_global(self):
        rc, chamadas, texto = self.executar()
        self.assertEqual(rc, 0, texto)
        self.assertEqual(len(chamadas), 2)
        for chamada in chamadas:
            self.assertEqual(chamada.args[0][-2:], ["--scope", "project"])
            self.assertEqual(chamada.kwargs["stdin"], subprocess.DEVNULL)
        self.assertIn(dupla.PLUGIN_REF, chamadas[0].args[0][4])
        self.assertIn("confirmado no projeto", texto)

    def test_versao_scope_ativacao_e_erros_impedem_falso_sucesso(self):
        for mudanca in [{"version": "0.9"}, {"scope": "user"}, {"enabled": False},
                        {"errors": ["plugin quebrado"]}, {"projectPath": "/outro-projeto"}]:
            with self.subTest(mudanca=mudanca):
                rc, _, texto = self.executar(plugins=[{**self.plugin, **mudanca}])
                self.assertNotEqual(rc, 0)
                self.assertIn("pendente", texto)
                self.assertNotIn("confirmado no projeto", texto)

    def test_marketplace_efetivo_diferente_impede_instalar_plugin(self):
        rc, chamadas, texto = self.executar(fontes=[{**self.fontes[0], "ref": "outra-versao"}])
        self.assertNotEqual(rc, 0)
        self.assertEqual(len(chamadas), 1)
        self.assertIn("commit fixado", texto)

    def test_origem_configurada_diferente_e_preservada(self):
        arq = self.raiz / ".claude/settings.json"
        arq.parent.mkdir()
        original = '{"extraKnownMarketplaces":{"openai-codex":{"source":{"source":"github","repo":"outro/repo"}}}}'
        arq.write_text(original, encoding="utf-8")
        rc, chamadas, texto = self.executar()
        self.assertNotEqual(rc, 0)
        self.assertFalse(chamadas)
        self.assertEqual(arq.read_text(encoding="utf-8"), original)
        self.assertIn("concilie", texto)


class TestInstalacaoUnderstand(unittest.TestCase):
    """O mesmo instalador verificado serve ao Understand-Anything, com a própria fixação."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temp.name)
        self.spec = dupla.PLUGINS["understand"]
        self.fontes = [{"name": "understand-anything", "source": "github",
                        "repo": self.spec["repo"], "ref": self.spec["ref"]}]
        self.plugin = {"id": "understand-anything@understand-anything", "version": "2.9.8",
                       "scope": "project", "enabled": True, "projectPath": str(self.raiz)}

    def tearDown(self):
        self.temp.cleanup()

    def executar(self, plugins=None, fontes=None):
        out = io.StringIO()
        with patch.object(dupla.shutil, "which", return_value="/fake/claude"), patch.object(
            dupla, "git", return_value=str(self.raiz),
        ), patch.object(dupla, "listar_cli", side_effect=[
            self.fontes if fontes is None else fontes,
            [self.plugin] if plugins is None else plugins,
        ]), patch.object(dupla.subprocess, "run",
                        return_value=subprocess.CompletedProcess([], 0)) as run, contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = dupla.instalar_plugin(self.raiz, "understand")
        return rc, run.call_args_list, out.getvalue()

    def test_fixacao_e_commit_completo_da_release(self):
        self.assertEqual(self.spec["repo"], "KnowifyLab/Understand-Anything")
        self.assertRegex(self.spec["ref"], r"^[0-9a-f]{40}$")
        self.assertEqual(self.spec["versao"], "2.9.8")

    def test_instala_no_projeto_com_commit_fixado(self):
        rc, chamadas, texto = self.executar()
        self.assertEqual(rc, 0, texto)
        self.assertEqual(chamadas[0].args[0][1:4], ["plugin", "marketplace", "add"])
        self.assertEqual(chamadas[0].args[0][4], "KnowifyLab/Understand-Anything#" + self.spec["ref"])
        self.assertEqual(chamadas[1].args[0][1:4],
                         ["plugin", "install", "understand-anything@understand-anything"])
        for chamada in chamadas:
            self.assertEqual(chamada.args[0][-2:], ["--scope", "project"])
        self.assertIn("2.9.8 confirmado no projeto", texto)
        self.assertIn("autoUpdate", texto)

    def test_versao_diferente_nao_vira_sucesso(self):
        rc, _, texto = self.executar(plugins=[{**self.plugin, "version": "2.10.1"}])
        self.assertNotEqual(rc, 0)
        self.assertIn("2.9.8", texto)
        self.assertNotIn("confirmado no projeto", texto)

    def test_cli_aceita_escolha_do_plugin(self):
        with patch.object(dupla, "instalar_plugin", return_value=0) as inst:
            self.assertEqual(dupla.main(["--raiz", str(self.raiz), "instalar-plugin", "--plugin", "understand"]), 0)
        inst.assert_called_once_with(self.raiz.resolve(), "understand")
        with patch.object(dupla, "instalar_plugin", return_value=0) as inst:
            dupla.main(["--raiz", str(self.raiz), "instalar-plugin"])
        inst.assert_called_once_with(self.raiz.resolve(), "codex")


if __name__ == "__main__":
    unittest.main()
