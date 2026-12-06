"""Testes do conteúdo do kit, do hook dos gatilhos e dos scripts novos. Só biblioteca padrão.

Rode: python3 -m unittest discover -s testes -p 'test_*.py'
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
SKILLS = KIT / "nucleo" / "claude" / "skills"
HOOK = KIT / "nucleo" / "claude" / "hooks" / "gatilho_skills.py"
SETTINGS = KIT / "instalador" / "settings_hooks.py"
SCRIPTS = KIT / "nucleo" / "scripts"
STACKS = sorted(p.name for p in (KIT / "stacks").iterdir() if p.is_dir())
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@exemplo.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@exemplo.invalid",
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}


def skills_do_kit() -> set[str]:
    return {p.parent.name for p in SKILLS.glob("*/SKILL.md")}


def frontmatter(texto: str) -> dict[str, str]:
    linhas = texto.splitlines()
    if not linhas or linhas[0] != "---":
        return {}
    campos = {}
    for linha in linhas[1:]:
        if linha == "---":
            return campos
        if ":" in linha:
            k, v = linha.split(":", 1)
            campos[k.strip()] = v.strip()
    return {}


def git(pasta: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=pasta, check=True, capture_output=True,
                   env={**ENV, **GIT_ENV})


class TestSkills(unittest.TestCase):
    def test_frontmatter_e_tamanho(self) -> None:
        self.assertGreaterEqual(len(skills_do_kit()), 7)
        for arq in SKILLS.glob("*/SKILL.md"):
            with self.subTest(skill=arq.parent.name):
                texto = arq.read_text(encoding="utf-8")
                fm = frontmatter(texto)
                self.assertEqual(fm.get("name"), arq.parent.name)
                self.assertTrue(fm.get("description"))
                self.assertLessEqual(len(fm["description"]), 1024)
                self.assertLessEqual(len(texto.splitlines()), 80)

    def test_referencias_citadas_existem(self) -> None:
        for arq in SKILLS.glob("*/SKILL.md"):
            for ref in re.findall(r"`(references/[\w./-]+\.md)`", arq.read_text(encoding="utf-8")):
                with self.subTest(skill=arq.parent.name, ref=ref):
                    self.assertTrue((arq.parent / ref).is_file())


class TestMapasERules(unittest.TestCase):
    def test_gatilhos_validos_e_skills_existem(self) -> None:
        existentes = skills_do_kit()
        for s in STACKS:
            with self.subTest(stack=s):
                mapa = json.loads((KIT / "stacks" / s / "gatilhos.json").read_text(encoding="utf-8"))
                self.assertTrue(mapa["entradas"])
                ids = [e["id"] for e in mapa["entradas"]]
                self.assertEqual(len(ids), len(set(ids)))
                citadas = {sk for e in mapa["entradas"] for sk in e["skills"]}
                citadas |= set(mapa.get("branch", {}).get("skills", []))
                self.assertLessEqual(citadas, existentes, citadas - existentes)
                for e in mapa["entradas"]:
                    self.assertTrue(e["globs"] and e["skills"] and e["motivo"], e["id"])

    def test_rules_e_templates_citam_skills_existentes(self) -> None:
        existentes = skills_do_kit()
        arquivos = list((KIT / "stacks").glob("*/claude/rules/*.md"))
        arquivos += [KIT / "nucleo" / "AGENTS.md.tmpl", KIT / "nucleo" / "CLAUDE.md.tmpl"]
        arquivos += list(SKILLS.glob("*/SKILL.md"))
        for arq in arquivos:
            texto = arq.read_text(encoding="utf-8")
            for nome in re.findall(r"[Ss]kills?\s+`([a-z0-9-]+)`", texto):
                with self.subTest(arquivo=str(arq.relative_to(KIT)), skill=nome):
                    self.assertIn(nome, existentes)
        tabela = (KIT / "nucleo" / "AGENTS.md.tmpl").read_text(encoding="utf-8")
        for nome in existentes:
            self.assertIn(f"`{nome}`", tabela, f"AGENTS.md.tmpl não cita {nome}")


class TestHook(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.proj = self.tmp / "proj"
        pasta = self.proj / ".claude" / "hooks" / "ia-kit"
        pasta.mkdir(parents=True)
        shutil.copy(HOOK, pasta)
        shutil.copy(KIT / "stacks" / "fastapi-vue" / "gatilhos.json", pasta)
        self.hook = pasta / "gatilho_skills.py"
        git(self.proj, "init", "-q", "-b", "main")
        (self.proj / "LEIA.txt").write_text("x\n")
        git(self.proj, "add", "-A")
        git(self.proj, "commit", "-q", "-m", "base")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def rodar(self, dados: object, cru: str | None = None) -> subprocess.CompletedProcess:
        entrada = cru if cru is not None else json.dumps(dados)
        env = {**ENV, **GIT_ENV, "CLAUDE_PROJECT_DIR": str(self.proj),
               "IA_KIT_GATILHOS_DIR": str(self.tmp)}
        return subprocess.run([sys.executable, str(self.hook)], input=entrada, text=True,
                              capture_output=True, env=env, cwd=self.proj, check=False)

    def edicao(self, caminho: str, sessao: str = "") -> dict:
        return {"hook_event_name": "PostToolUse", "tool_name": "Edit", "session_id": sessao,
                "tool_input": {"file_path": caminho}}

    def test_ui_imprime_gatilho_e_registra(self) -> None:
        r = self.rodar(self.edicao(str(self.proj / "frontend/src/views/Tela.vue")))
        self.assertEqual(r.returncode, 0)
        texto = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("GATILHO: design-ui-impecavel —", texto)
        log = (self.proj / ".claude" / "ia-kit-gatilhos.log").read_text()
        self.assertRegex(log, r"\d{4}-\d\d-\d\dT[\d:]+\tdesign-ui-impecavel\tfrontend/src/views/Tela.vue")

    def test_caminho_sem_relacao_nao_imprime(self) -> None:
        for caminho in ("LEIA.txt", "/etc/hosts", ""):
            with self.subTest(caminho=caminho):
                r = self.rodar(self.edicao(caminho))
                self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertFalse((self.proj / ".claude" / "ia-kit-gatilhos.log").exists())

    def test_entrada_ruim_nunca_falha(self) -> None:
        for cru in ("", "nao json", "[1, 2]", "null", '{"tool_input": 5}',
                    '{"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": "x"}'):
            with self.subTest(cru=cru):
                r = self.rodar(None, cru=cru)
                self.assertEqual((r.returncode, r.stdout), (0, ""))
        (self.hook.parent / "gatilhos.json").write_text("{quebrado")
        r = self.rodar(self.edicao("frontend/src/A.vue"))
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_uma_vez_por_sessao(self) -> None:
        primeira = self.rodar(self.edicao("frontend/src/A.vue", "s1")).stdout
        segunda = self.rodar(self.edicao("frontend/src/B.vue", "s1")).stdout
        outra = self.rodar(self.edicao("frontend/src/B.vue", "s2")).stdout
        self.assertIn("design-ui-impecavel", primeira)
        self.assertEqual(segunda, "")
        self.assertIn("design-ui-impecavel", outra)

    def test_apenas_arquivo_novo(self) -> None:
        mod = self.proj / "backend/app/vendas/service.py"
        mod.parent.mkdir(parents=True)
        mod.write_text("x = 1\n")
        self.assertIn("tdd-e-engenharia", self.rodar(self.edicao(str(mod))).stdout)
        git(self.proj, "add", "-A")
        git(self.proj, "commit", "-q", "-m", "mod")
        self.assertEqual(self.rodar(self.edicao(str(mod))).stdout, "")

    def test_commit_lista_skills_dos_arquivos_em_stage(self) -> None:
        mig = self.proj / "backend/alembic/versions/0001_x.py"
        mig.parent.mkdir(parents=True)
        mig.write_text("x\n")
        git(self.proj, "add", "-A")
        dados = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                 "tool_input": {"command": "git commit -m 'feat: x'"}}
        texto = json.loads(self.rodar(dados).stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("GATILHO: revisao-seguranca-db — antes do commit", texto)
        dados["tool_input"]["command"] = "git status"
        self.assertEqual(self.rodar(dados).stdout, "")

    def test_branch_de_evolucao_sem_commits(self) -> None:
        git(self.proj, "switch", "-q", "-c", "feat/ev-0001-tema")
        texto = self.rodar(self.edicao("LEIA.txt")).stdout
        self.assertIn("GATILHO: planejar-evolucao", texto)
        git(self.proj, "commit", "-q", "--allow-empty", "-m", "passo 1")
        self.assertEqual(self.rodar(self.edicao("LEIA.txt")).stdout, "")


class TestSettingsHooks(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.arq = self.tmp / "settings.json"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def rodar(self, acao: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SETTINGS), acao, str(self.arq)],
                              capture_output=True, text=True, env=ENV, check=False)

    def test_novo_idempotente_e_remover(self) -> None:
        r = self.rodar("adicionar")
        self.assertEqual(r.returncode, 0)
        dados = json.loads(r.stdout)
        self.assertEqual(set(dados["hooks"]), {"PostToolUse", "PreToolUse", "SessionStart"})
        inicio = dados["hooks"]["SessionStart"][0]
        self.assertIn("dupla_ia.py", inicio["hooks"][0]["command"])
        self.assertIn("status --hook", inicio["hooks"][0]["command"])
        self.arq.write_text(r.stdout)
        self.assertEqual(self.rodar("adicionar").stdout, r.stdout)
        self.assertEqual(self.rodar("remover").returncode, 5)

    def test_preserva_outros_hooks_e_chaves(self) -> None:
        original = {"permissions": {"allow": ["Bash(ls)"]},
                    "hooks": {"PostToolUse": [{"matcher": "Write", "hooks": [
                        {"type": "command", "command": "meu-hook.sh"}]}]}}
        texto_original = json.dumps(original, indent=4) + "\n"
        self.arq.write_text(texto_original)
        r = self.rodar("adicionar")
        dados = json.loads(r.stdout)
        self.assertEqual(dados["permissions"], original["permissions"])
        self.assertEqual(len(dados["hooks"]["PostToolUse"]), 2)
        self.assertEqual(dados["hooks"]["PostToolUse"][0]["hooks"][0]["command"], "meu-hook.sh")
        self.arq.write_text(r.stdout)
        self.assertEqual(self.rodar("adicionar").stdout, r.stdout)
        removido = self.rodar("remover")
        self.assertEqual(removido.returncode, 0)
        self.assertEqual(json.loads(removido.stdout), original)

    def test_json_invalido(self) -> None:
        self.arq.write_text("{ quebrado")
        r = self.rodar("adicionar")
        self.assertEqual((r.returncode, r.stdout), (3, ""))


class TestBuscarSegredos(unittest.TestCase):
    def test_acha_padrao_sem_imprimir_o_valor(self) -> None:
        valor = "AKIA" + "ABCDEFGHIJKLMNOP"
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "config.py").write_text(f"ok = 1\nchave = '{valor}'\n")
            (Path(d) / "falso.py").write_text(f"x = '{valor}'  # ia-kit: ignorar-segredo\n")
            r = subprocess.run([sys.executable, str(SCRIPTS / "buscar_segredos.py"), d],
                               capture_output=True, text=True, env=ENV, check=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("config.py:2: chave de acesso AWS", r.stdout)
        self.assertNotIn("falso.py", r.stdout)
        self.assertNotIn(valor, r.stdout + r.stderr)
        self.assertNotIn("ABCDEFGHIJKLMNOP", r.stdout + r.stderr)

    def test_pasta_limpa(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.py").write_text("x = 1\n")
            r = subprocess.run([sys.executable, str(SCRIPTS / "buscar_segredos.py"), d],
                               capture_output=True, text=True, env=ENV, check=False)
        self.assertEqual(r.returncode, 0)

    def test_o_proprio_kit_nao_acusa_os_scripts(self) -> None:
        r = subprocess.run([sys.executable, str(SCRIPTS / "buscar_segredos.py"), str(KIT)],
                           capture_output=True, text=True, env=ENV, check=False)
        self.assertNotIn("buscar_segredos.py:", r.stdout)


class TestUsoSkills(unittest.TestCase):
    def test_conta_log_e_lista_nunca_lembradas(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            for nome in ("design-ui-impecavel", "tdd-e-engenharia", "portao-deploy"):
                (raiz / ".claude/skills" / nome).mkdir(parents=True)
                (raiz / ".claude/skills" / nome / "SKILL.md").write_text("---\n")
            (raiz / ".claude/ia-kit-gatilhos.log").write_text(
                "2026-12-01T10:00:00\tdesign-ui-impecavel\ta.vue\n"
                "2026-12-02T10:00:00\tdesign-ui-impecavel\tb.vue\n"
                "2026-12-03T10:00:00\ttdd-e-engenharia\tx.py\n"
                "linha quebrada\n")
            r = subprocess.run([sys.executable, str(SCRIPTS / "uso_skills.py"), "--raiz", d],
                               capture_output=True, text=True, env=ENV, check=False)
        self.assertEqual(r.returncode, 0)
        self.assertRegex(r.stdout, r"2\s+design-ui-impecavel")
        self.assertRegex(r.stdout, r"1\s+tdd-e-engenharia")
        self.assertIn("Nunca lembradas: portao-deploy", r.stdout)


class TestAuditoria(unittest.TestCase):
    def rodar(self, raiz: Path, *extra: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPTS / "auditoria_seguranca.py"),
                               "--raiz", str(raiz), "--mes", "2026-01", *extra],
                              capture_output=True, text=True, env=ENV, check=False)

    def test_dry_nao_escreve_e_real_preserva_o_preenchido(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            (raiz / ".ia-kit.conf").write_text(
                'AUDIT_CMDS=".:ferramenta-inexistente-xyz audit;sumida:outra-xyz"\n')
            r = self.rodar(raiz, "--dry")
            self.assertEqual(r.returncode, 0)
            self.assertIn("pulado: ferramenta-inexistente-xyz — ferramenta-inexistente-xyz não instalado", r.stdout)
            self.assertIn("a pasta sumida não existe", r.stdout)
            self.assertIn("docs/auditorias/2026-01-seguranca.md (criar)", r.stdout)
            self.assertFalse((raiz / "docs").exists())
            r = self.rodar(raiz)
            arq = raiz / "docs/auditorias/2026-01-seguranca.md"
            texto = arq.read_text(encoding="utf-8")
            self.assertIn("pulado: ferramenta-inexistente-xyz não instalado", texto)
            arq.write_text(texto + "\nNOTA DA SKILL\n", encoding="utf-8")
            self.rodar(raiz)
            texto2 = arq.read_text(encoding="utf-8")
            self.assertIn("NOTA DA SKILL", texto2)
            self.assertEqual(texto2.count("ia-kit:scanners:inicio"), 1)

    def test_mes_invalido(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, str(SCRIPTS / "auditoria_seguranca.py"),
                                "--raiz", d, "--mes", "2026-13"],
                               capture_output=True, text=True, env=ENV, check=False)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
