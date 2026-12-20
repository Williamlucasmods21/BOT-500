# BOT 500 (@ClaroFreeCoinsBot)

Projeto Python com `python-telegram-bot`, cadastro por Telegram ID, histórico individual, preferências de automação, SQLite, tarefa diária e painel administrativo restrito por `ADMIN_TELEGRAM_ID`.

## Limite da integração Prezão Free

A página pública do Prezão Free encaminha ao aplicativo oficial. Não localizei documentação pública de API para consultar saldo ou realizar coleta/recompensas. Portanto, o código não acessa o app, não automatiza anúncios, não armazena credenciais Claro e não inventa saldo. Consultas/coletas ficam registradas como `blocked` e informam claramente a ausência da integração autorizada. Para ativar ações reais, é necessário receber da Claro/operadora documentação e autorização formal e implementar um adaptador oficial revisado.

## Executar localmente

1. Instale Python 3.11+ e crie um bot no Telegram com o BotFather. Defina/solicite o nome `BOT 500` e username `@ClaroFreeCoinsBot` (disponibilidade e aprovação são do Telegram; este código não reserva usernames).
2. Crie `.env` a partir de `.env.example`; preencha `BOT_TOKEN` e o ID numérico Telegram do administrador. Nunca envie o token no chat nem publique no Git.
3. Linux/macOS: `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && python main.py`. Windows PowerShell: `py -m venv .venv; .venv\\Scripts\\Activate.ps1; pip install -r requirements.txt; python main.py`.
4. Abra o bot e envie `/start`. Banco SQLite é criado automaticamente. Menu e cadastro estão disponíveis.
5. O painel: `/admin`. Administração de automação: `/auto_on` e `/auto_off`. Aviso aos cadastrados: `/broadcast texto`.

## Publicar 24/7

Use uma hospedagem que mantenha processo Docker/worker ligado, tenha armazenamento persistente e aceite variáveis secretas. Faça deploy deste diretório/arquivo e defina `BOT_TOKEN`, `ADMIN_TELEGRAM_ID`, `TIMEZONE=America/Manaus` como secrets/variables no painel do provedor. Monte volume persistente em `/app` (ou configure `DATABASE_PATH` para o volume), inicie com `python main.py` ou imagem Docker. Não coloque segredo em arquivo público ou repositório.

## Segurança e operação

- Usuários não podem consultar nem alterar dados uns dos outros; comandos admin checam ID numérico configurado.
- Senhas e códigos SMS não são solicitados nem persistidos. Proteja o disco/volume do banco; faça backup restrito.
- `ADMIN_TELEGRAM_ID=0` não autoriza nenhum administrador: configure o ID real antes de usar painel.
- A tarefa diária (09:00 Manaus) só percorre usuários com preferência automática ativa, grava a execução como bloqueada até haver integração autorizada e informa isso ao usuário.
- Hospedagem sem armazenamento persistente pode apagar o SQLite ao reiniciar. Para escalar várias instâncias, migre para PostgreSQL e use um único scheduler/lock.
