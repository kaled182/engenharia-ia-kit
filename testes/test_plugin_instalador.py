"""Integração do opt-in do plugin: sem rede nem contas reais."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]


class TestPluginInstalador(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        self.bin = self.raiz / "bin"
        self.bin.mkdir()
        self.sinal = self.raiz / "claude-foi-chamado"
        claude = self.bin / "claude"
        claude.write_text(
            '#!/bin/sh\nprintf chamado >> "$IA_KIT_TESTE_SINAL"\nexit 42\n',
            encoding="utf-8",
        )
        claude.chmod(0o755)
        self.env = {
            **os.environ,
            "PATH": str(self.bin) + os.pathsep + os.environ["PATH"],
            "IA_KIT_TESTE_SINAL": str(self.sinal),
            "PYTHONDONTWRITEBYTECODE": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
        }
        for nome in ("IA_KIT_DIR", "IA_KIT_REPO", "IA_KIT_REF"):
            self.env.pop(nome, None)

    def tearDown(self):
        self.tmp.cleanup()

    def instalar(self, destino, *opcoes):
        return subprocess.run(
            ["bash", str(KIT / "instalar.sh"), str(destino), "--stack", "generico", *opcoes],
            env=self.env, capture_output=True, text=True, timeout=60, check=False,
        )

    def test_dry_run_nao_executa_plugin_nem_cria_destino(self):
        destino = self.raiz / "projeto com espaco"
        r = self.instalar(destino, "--init", "--com-plugin-codex", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(destino.exists())
        self.assertFalse(self.sinal.exists())
        self.assertIn("plugin Codex oficial", r.stdout)
        self.assertIn("nada foi alterado", r.stdout)

    def test_dry_run_preserva_repositorio_existente(self):
        destino = self.raiz / "existente"
        destino.mkdir()
        subprocess.run(["git", "init", "-q", str(destino)], check=True, env=self.env)
        (destino / "AGENTS.md").write_text("regras locais\n", encoding="utf-8")
        (destino / ".claude").mkdir()
        settings = destino / ".claude/settings.json"
        settings.write_text('{"env":{"LOCAL":"1"}}\n', encoding="utf-8")
        antes = {p.relative_to(destino): p.read_bytes()
                 for p in destino.rglob("*") if p.is_file()}
        r = self.instalar(destino, "--com-plugin-codex", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(antes, {p.relative_to(destino): p.read_bytes()
                               for p in destino.rglob("*") if p.is_file()})
        self.assertFalse(self.sinal.exists())

    def test_falha_plugin_nao_desfaz_kit_nem_simula_sucesso(self):
        destino = self.raiz / "projeto"
        r = self.instalar(destino, "--init", "--com-plugin-codex")
        self.assertNotEqual(r.returncode, 0)
        self.assertTrue((destino / "AGENTS.md").is_file())
        self.assertTrue((destino / "scripts/ia-kit/dupla_ia.py").is_file())
        self.assertTrue((destino / ".ia-kit-backup").is_dir())
        self.assertIn("plugin pendente", r.stdout + r.stderr)
        self.assertTrue(self.sinal.exists())
        # O set -e não corta mais o resumo quando o plugin falha.
        self.assertIn("Resumo:", r.stdout)

    def test_understand_dry_run_e_falha_sem_desfazer_kit(self):
        destino = self.raiz / "understand"
        r = self.instalar(destino, "--init", "--com-plugin-understand", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Understand-Anything", r.stdout)
        self.assertFalse(destino.exists())
        self.assertFalse(self.sinal.exists())
        r = self.instalar(destino, "--init", "--com-plugin-understand")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("make instalar-plugin-understand", r.stdout + r.stderr)
        self.assertTrue((destino / "docs/ia-kit/understand-anything.md").is_file())
        gi = (destino / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn(".ua/", gi)
        self.assertIn(".understand-anything/", gi)

    def test_sucesso_plugin_externo_sobrevive_desinstalacao_do_kit(self):
        claude = self.bin / "claude"
        claude.write_text(
            "#!/usr/bin/env python3\n"
            "import json, pathlib, sys\n"
            "p=pathlib.Path('.claude/settings.json')\n"
            "d=json.loads(p.read_text()) if p.exists() else {}\n"
            "a=sys.argv[1:]\n"
            "if a[:3] == ['plugin','marketplace','add']:\n"
            " d['extraKnownMarketplaces']={'openai-codex':{'source':"
            "{'source':'github','repo':'openai/codex-plugin-cc',"
            "'ref':'db52e28f4d9ded852ab3942cea316258ae4ef346'}}}\n"
            "elif a[:2] == ['plugin','install']:\n"
            " d['enabledPlugins']={'codex@openai-codex':True}\n"
            "elif a[:3] == ['plugin','marketplace','list']:\n"
            " print(json.dumps([{'name':'openai-codex','source':'github',"
            "'repo':'openai/codex-plugin-cc',"
            "'ref':'db52e28f4d9ded852ab3942cea316258ae4ef346'}])); sys.exit(0)\n"
            "elif a[:2] == ['plugin','list']:\n"
            " print(json.dumps([{'id':'codex@openai-codex','version':'1.0.6',"
            "'scope':'project','enabled':True,'projectPath':str(pathlib.Path.cwd())}])); sys.exit(0)\n"
            "else:\n"
            " print('[]'); sys.exit(0)\n"
            "p.parent.mkdir(parents=True,exist_ok=True)\n"
            "p.write_text(json.dumps(d))\n",
            encoding="utf-8",
        )
        destino = self.raiz / "sucesso"
        r = self.instalar(destino, "--init", "--com-plugin-codex")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        import json
        settings = destino / ".claude/settings.json"
        antes = json.loads(settings.read_text())
        self.assertTrue(antes["enabledPlugins"]["codex@openai-codex"])
        self.assertIn("SessionStart", antes["hooks"])
        r = subprocess.run(
            ["bash", str(KIT / "instalar.sh"), str(destino), "--desinstalar"],
            capture_output=True, text=True, env=self.env, timeout=60, check=False,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        depois = json.loads(settings.read_text())
        self.assertEqual(depois["enabledPlugins"], antes["enabledPlugins"])
        self.assertEqual(depois["extraKnownMarketplaces"], antes["extraKnownMarketplaces"])
        self.assertNotIn("hooks", depois)
        self.assertFalse((destino / "scripts/ia-kit/dupla_ia.py").exists())


if __name__ == "__main__":
    unittest.main()
