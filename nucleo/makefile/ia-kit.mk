# ia-kit.mk — alvos do Kit de Engenharia IA. Gerido pelo instalador; não edite à mão.
# O Makefile do projeto inclui este arquivo com a linha: include ia-kit.mk
# A configuração vive em .ia-kit.conf.
IA_KIT_RAIZ := $(patsubst %/,%,$(dir $(abspath $(lastword $(MAKEFILE_LIST)))))
IA_KIT_SCRIPTS ?= $(IA_KIT_RAIZ)/scripts/ia-kit
IA_KIT_CONF ?= $(IA_KIT_RAIZ)/.ia-kit.conf

.PHONY: check-commit test-changed

check-commit: ## Camada 1: lint dos tocados + testes correspondentes (limite LIMITE_S). Use: make check-commit
	@RAIZ="$(IA_KIT_RAIZ)" IA_KIT_CONF="$(IA_KIT_CONF)" bash "$(IA_KIT_SCRIPTS)/checar_commit.sh"

test-changed: ## Camada 2: testes dos domínios tocados desde a base. Use: make test-changed [BASE=<sha>] [DRY=1]
	@RAIZ="$(IA_KIT_RAIZ)" IA_KIT_CONF="$(IA_KIT_CONF)" BASE="$(BASE)" DRY="$(DRY)" bash "$(IA_KIT_SCRIPTS)/testar_alterados.sh"
