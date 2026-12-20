# BOT 500 (@ClaroFreeCoinsBot)

Telegram bot com cadastro, histórico por usuário, preferências automáticas, painel admin e avisos. O projeto mantém também uma versão Python/SQLite para execução tradicional, mas o deploy gratuito proposto usa `worker.js` + Cloudflare Workers + D1.

## Prezão Free — integração honesta

A página pública do Prezão Free direciona ao aplicativo oficial, e não localizei documentação pública de API para saldo ou recompensas. Assim, saldo/coleta ficam registrados como bloqueados e não produzem valor fictício. O bot não automatiza anúncios, não guarda senha/SMS nem contorna segurança. Ativar a preferência automática não executa coleta real; só agenda aviso de indisponibilidade até a Claro fornecer API e autorização formais.

## Deploy Cloudflare (free plan, sem garantir disponibilidade eterna)

1. Crie/acesse sua conta em https://dash.cloudflare.com/ .
2. Tenha Node.js 20+ instalado no computador e clone este repositório.
3. No diretório do projeto rode `npm install` e `npx wrangler login`.
4. Crie D1: `npx wrangler d1 create bot-500-db`. Copie o database_id retornado para `wrangler.toml` substituindo `REPLACE_WITH_D1_DATABASE_ID`.
5. Execute `npx wrangler d1 execute bot-500-db --remote --file=schema.sql`.
6. Configure secrets: `npx wrangler secret put BOT_TOKEN`, `npx wrangler secret put ADMIN_TELEGRAM_ID`, `npx wrangler secret put WEBHOOK_PATH`, `npx wrangler secret put WEBHOOK_SECRET`. Para os dois últimos use valores aleatórios longos distintos; nunca publique esses valores. (Eles são segredo de rota e verificação Telegram.)
7. `npx wrangler deploy`; guarde a URL `https://bot-500.<sua-conta>.workers.dev` exibida.
8. Registre webhook via POST na API Telegram `setWebhook`, com `url`=`URL_DE_DEPLOY/tg/WEBHOOK_PATH`, `secret_token`=`WEBHOOK_SECRET` e `allowed_updates` incluindo `message`. O secret token pode ter 1–256 caracteres alfanuméricos, `_` ou `-`. Faça esta chamada a partir de ambiente local seguro; não cole o token de bot em chat, navegador compartilhado ou repositório.
9. Verifique `URL_DE_DEPLOY/health` e envie `/start` a @ClaroFreeCoinsBot.

Para administrar, defina `ADMIN_TELEGRAM_ID` com seu ID numérico e `/admin`. Para descobrir o ID, use `/id` depois que o worker estiver no ar.

## Limites e segurança

Workers Free tem cotas de execução e limites de conta; se excedidos, requisições podem falhar. D1 também tem cotas gratuitas; confirme os limites atuais no painel oficial. Cron do Cloudflare roda em UTC; cron configurado 13:00 UTC corresponde a 09:00 em Manaus (UTC−4). Dados pessoais: apenas Telegram ID, nome de usuário, primeiro nome, preferências e histórico; proteja acesso à conta Cloudflare e remova o banco se encerrar o bot. Não prometa SLA/24h ininterrupto em plano gratuito.
