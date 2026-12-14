#!/usr/bin/env bash
# A simulação da busca de itens (os ~300 itens comuns do itens.json):
#   tests/simulacao/run.sh                     os cenários sem internet, com o resumo por categoria (o tests/run.sh também os roda)
#   tests/simulacao/run.sh --atualizar         refaz falhas_conhecidas.json com o código de agora (depois de um conserto)
#   tests/simulacao/run.sh --ao-vivo --cep 01001-000 [--itens N] [--setor S] [--saida PASTA]
#                                              a rodada nas lojas de verdade, à mão (nunca no CI); o relatório fica na --saida
set -u
cd "$(dirname "$0")/../.."
export TZ="${TZ:-America/Sao_Paulo}" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
case "${1:-}" in
  --ao-vivo) shift; exec python3 tests/simulacao/ao_vivo.py "$@" ;;
  --atualizar) exec python3 tests/simulacao/test_cenarios.py --atualizar ;;
  *) exec python3 tests/simulacao/test_cenarios.py --resumo ;;
esac
