"""BOT 500 — Telegram assistant scaffold; no unauthorized Claro integration."""
from __future__ import annotations
import asyncio
import logging
import os
from datetime import datetime, time
from zoneinfo import ZoneInfo

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters
from storage import Store

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("bot500")
TZ = ZoneInfo(os.getenv("TIMEZONE", "America/Manaus"))
DB_PATH = os.getenv("DATABASE_PATH", "bot500.sqlite3")
ADMIN_ID = int(os.getenv("ADMIN_TELEGRAM_ID", "0"))
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

MENU = [["👤 Minha conta", "💰 Meu saldo"], ["▶️ Coleta manual", "🤖 Coleta automática"], ["📊 Histórico", "⚙️ Configurações"], ["❓ Ajuda"]]
KEYBOARD = ReplyKeyboardMarkup(MENU, resize_keyboard=True)
store = Store(DB_PATH)

async def ensure_user(update: Update):
    u = update.effective_user
    if not u:
        return None
    await asyncio.to_thread(store.upsert_user, u.id, u.username, u.first_name)
    return u

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await ensure_user(update)
    await update.effective_message.reply_text(
        "Olá! Sou o BOT 500. Posso manter seu cadastro, preferências e histórico. "
        "A conexão com saldo/coletas do Prezão Free ainda depende de uma API autorizada da Claro; não vou simular operações.",
        reply_markup=KEYBOARD)

async def account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = await ensure_user(update)
    row = await asyncio.to_thread(store.get_user, u.id)
    joined = row["created_at"] if row else "indisponível"
    auto = "Ativada (aguardando integração autorizada)" if row and row["auto_enabled"] else "Desativada"
    await update.effective_message.reply_text(f"👤 Sua conta\nID Telegram: {u.id}\nUsuário: @{u.username or 'não definido'}\nCadastro: {joined}\nAutomação: {auto}", reply_markup=KEYBOARD)

async def unavailable(update: Update, u, action: str):
    # Every real attempt is recorded as blocked; never assert a balance/reward.
    await asyncio.to_thread(store.add_operation, u.id, action, "blocked", "Integração autorizada do Prezão Free não configurada")
    await update.effective_message.reply_text(
        "Não executei a operação: ainda não há integração oficial/autorizada configurada. "
        "Nenhum saldo ou recompensa foi consultado nem alterado. Você pode usar o app oficial do Prezão Free.", reply_markup=KEYBOARD)

async def auto_job(context: ContextTypes.DEFAULT_TYPE):
    users = await asyncio.to_thread(store.get_auto_users)
    for user in users:
        # No real service action until an official authorized adapter is installed.
        await asyncio.to_thread(store.add_operation, user["telegram_id"], "auto_check", "blocked", "Integração autorizada indisponível")
        try:
            await context.bot.send_message(user["telegram_id"], "Verificação automática não executada: falta configurar integração autorizada do Prezão Free. Nenhum saldo foi consultado nem alterado.")
        except Exception:
            log.exception("Could not notify user %s", user["telegram_id"])

async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = await ensure_user(update)
    rows = await asyncio.to_thread(store.history, u.id, 10)
    if not rows:
        text = "Ainda não há operações no seu histórico."
    else:
        lines = [f"• {r['created_at']} — {r['action']}: {r['status']} ({r['details']})" for r in rows]
        text = "📊 Últimas operações:\n" + "\n".join(lines)
    await update.effective_message.reply_text(text, reply_markup=KEYBOARD)

async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = await ensure_user(update)
    row = await asyncio.to_thread(store.get_user, u.id)
    enabled = bool(row and row["auto_enabled"])
    await update.effective_message.reply_text(
        "⚙️ Configurações\n" + ("Automação: ligada. Para desligar, envie /auto_off." if enabled else "Automação: desligada. Para ligar, envie /auto_on.") +
        "\nO sistema só realizará consultas se uma integração oficial autorizada for configurada.", reply_markup=KEYBOARD)

async def auto_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = await ensure_user(update)
    await asyncio.to_thread(store.set_auto, u.id, True)
    await update.effective_message.reply_text("Automação marcada como ativa. Por enquanto, cada verificação ficará registrada como bloqueada porque falta integração autorizada da Claro; nenhuma coleta real ocorrerá.", reply_markup=KEYBOARD)

async def auto_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = await ensure_user(update)
    await asyncio.to_thread(store.set_auto, u.id, False)
    await update.effective_message.reply_text("Automação desativada.", reply_markup=KEYBOARD)

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = await ensure_user(update)
    if not ADMIN_ID or u.id != ADMIN_ID:
        await update.effective_message.reply_text("Acesso restrito.", reply_markup=KEYBOARD)
        return
    stats = await asyncio.to_thread(store.stats)
    await update.effective_message.reply_text(
        f"🔒 Painel administrador\nUsuários cadastrados: {stats['users']}\nAtivos (últimos 30 dias): {stats['active']}\nAutomação ligada: {stats['auto']}\nOperações registradas: {stats['operations']}\nResultado real/confirmado: {stats['success']}\nBloqueadas: {stats['blocked']}\n\nAviso: /broadcast texto (envia para todos os usuários cadastrados).", reply_markup=KEYBOARD)

async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = await ensure_user(update)
    if not ADMIN_ID or u.id != ADMIN_ID:
        await update.effective_message.reply_text("Acesso restrito.", reply_markup=KEYBOARD); return
    text = " ".join(context.args).strip()
    if not text:
        await update.effective_message.reply_text("Uso: /broadcast texto do aviso", reply_markup=KEYBOARD); return
    ids = await asyncio.to_thread(store.user_ids)
    sent = failed = 0
    for uid in ids:
        try:
            await context.bot.send_message(uid, "📢 Aviso do BOT 500:\n" + text)
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            failed += 1
            log.exception("Broadcast failed for %s", uid)
    await update.effective_message.reply_text(f"Aviso enviado. Entregues: {sent}; falhas: {failed}.", reply_markup=KEYBOARD)

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = await ensure_user(update)
    text = update.effective_message.text or ""
    if text == "👤 Minha conta": await account(update, context)
    elif text == "💰 Meu saldo": await unavailable(update, u, "balance")
    elif text == "▶️ Coleta manual": await unavailable(update, u, "manual_collection")
    elif text == "🤖 Coleta automática":
        row = await asyncio.to_thread(store.get_user, u.id)
        status = "ATIVA" if row and row["auto_enabled"] else "DESATIVADA"
        await update.effective_message.reply_text(f"Automação {status}. Use /auto_on ou /auto_off. Status ativo significa apenas preferência salva; sem integração autorizada, nenhuma coleta real é executada.", reply_markup=KEYBOARD)
    elif text == "📊 Histórico": await history(update, context)
    elif text == "⚙️ Configurações": await settings(update, context)
    elif text == "❓ Ajuda": await update.effective_message.reply_text("Comandos: /start, /auto_on, /auto_off, /admin (administrador). O bot não pede senha, SMS nem token Claro. Saldo e recompensas só serão possíveis com documentação e autorização oficial.", reply_markup=KEYBOARD)
    else: await update.effective_message.reply_text("Escolha uma opção do menu.", reply_markup=KEYBOARD)

async def post_init(app: Application):
    await asyncio.to_thread(store.initialize)
    app.job_queue.run_daily(auto_job, time=time(hour=9, minute=0, tzinfo=TZ), name="daily-authorized-check")

def main():
    if not BOT_TOKEN:
        raise SystemExit("Defina BOT_TOKEN em variável de ambiente (não publique o token).")
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("auto_on", auto_on))
    app.add_handler(CommandHandler("auto_off", auto_off))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu))
    log.info("BOT 500 started; timezone=%s", TZ)
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__": main()
