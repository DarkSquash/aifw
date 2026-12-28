# Windows, WSL e Python

O AIFW usa Python 3.11 ou superior em Windows, WSL e Linux. PowerShell é o ambiente primário deste projeto. A escolha do runtime está no [ADR-0011](decisions/ADR-0011-python-runtime.md).

Windows e WSL precisam de ambientes virtuais e caches próprios. Instale a partir do mesmo `uv.lock`, mas não compartilhe `.venv` entre sistemas. `aifw doctor` verifica Python e Git só do ambiente atual (ADR-0076): no WSL, rode o `aifw doctor` instalado lá.

O mesmo isolamento vale para os SDKs dos projetos governados. Um Flutter instalado apenas no Windows não fica disponível automaticamente no WSL. Build iOS continua exigindo macOS com Xcode.

Use `uv sync --locked --extra dev` em cada ambiente e execute os testes com `uv run --no-sync python -m pytest`. A CI roda Windows e Ubuntu com Python 3.11; a referência da CLI é conferida com Python 3.14 no Ubuntu. Registre resultados de cada ambiente efetivamente executado.

Os comandos de aprovação (`intake approve` e `adopt approve`, reserva do "sim" no chat, `spec approve`, `impasse decide`) e os comandos da pessoa (`claude disable`, `impasse close`) exigem uma janela de console. No Windows, rode-os no PowerShell ou no Windows Terminal: a janela do Git Bash não serve, e o CLI recusa com `APPROVAL_REQUIRED` (código 2).
