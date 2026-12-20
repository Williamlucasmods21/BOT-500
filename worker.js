const MENU = { keyboard: [["👤 Minha conta", "💰 Meu saldo"], ["▶️ Coleta manual", "🤖 Coleta automática"], ["📊 Histórico", "⚙️ Configurações"], ["❓ Ajuda"]], resize_keyboard: true };
const now = () => new Date().toISOString();
async function tg(env, method, payload) {
  const r = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${method}`, {method:"POST", headers:{"content-type":"application/json"}, body:JSON.stringify(payload)});
  const d = await r.json();
  if (!r.ok || !d.ok) throw new Error(`Telegram API ${method}: ${d.description || r.status}`);
  return d.result;
}
async function reply(env, chat, text, extra={}) { return tg(env,"sendMessage",{chat_id:chat,text,reply_markup:MENU,...extra}); }
async function user(env,u) {
 const t=now(); await env.DB.prepare(`INSERT INTO users(telegram_id,username,first_name,created_at,last_seen,auto_enabled,preference)
 VALUES(?,?,?,?,?,0,'manual') ON CONFLICT(telegram_id) DO UPDATE SET username=excluded.username,first_name=excluded.first_name,last_seen=excluded.last_seen`)
 .bind(u.id,u.username||null,u.first_name||null,t,t).run();
 return env.DB.prepare("SELECT * FROM users WHERE telegram_id=?").bind(u.id).first();
}
async function logOp(env,uid,action,status,details){ await env.DB.prepare("INSERT INTO operations(telegram_id,action,status,details,created_at) VALUES(?,?,?,?,?)").bind(uid,action,status,details,now()).run(); }
async function handle(env, update) {
 const m=update.message; if(!m?.chat || !m.from || m.chat.type!=="private") return;
 const u=await user(env,m.from), chat=m.chat.id, text=(m.text||"").trim();
 if(text==="/start"||text.startsWith("/start ")) return reply(env,chat,"Olá! Sou o BOT 500. Posso manter seu cadastro, preferências e histórico. A conexão com saldo/coletas do Prezão Free ainda depende de API autorizada da Claro; não vou simular operações.");
 if(text==="/id") return reply(env,chat,`Seu ID numérico do Telegram é ${m.from.id}.`);
 if(text==="👤 Minha conta"||text==="/conta") return reply(env,chat,`👤 Sua conta\nID Telegram: ${u.telegram_id}\nUsuário: @${u.username||"não definido"}\nCadastro: ${u.created_at}\nAutomação: ${u.auto_enabled?"Ativada (sem integração externa)":"Desativada"}`);
 if(text==="💰 Meu saldo"||text==="▶️ Coleta manual") {
  const a=text==="💰 Meu saldo"?"balance":"manual_collection";
  await logOp(env,u.telegram_id,a,"blocked","Integração autorizada do Prezão Free não configurada");
  return reply(env,chat,"Não executei a operação: ainda não há integração oficial/autorizada configurada. Nenhum saldo ou recompensa foi consultado nem alterado. Use o aplicativo oficial do Prezão Free.");
 }
 if(text==="🤖 Coleta automática"||text==="⚙️ Configurações") return reply(env,chat,`Automação: ${u.auto_enabled?"ATIVA":"DESATIVADA"}. Use /auto_on ou /auto_off. Ativa significa somente preferência salva; sem API autorizada nenhuma coleta real ocorre.`);
 if(text==="📊 Histórico"||text==="/historico") {
  const {results=[]}=await env.DB.prepare("SELECT action,status,details,created_at FROM operations WHERE telegram_id=? ORDER BY id DESC LIMIT 10").bind(u.telegram_id).all();
  return reply(env,chat,results.length?"📊 Últimas operações:\n"+results.map(x=>`• ${x.created_at} — ${x.action}: ${x.status} (${x.details})`).join("\n"):"Ainda não há operações no seu histórico.");
 }
 if(text==="❓ Ajuda"||text==="/ajuda") return reply(env,chat,"Comandos: /start, /id, /auto_on, /auto_off, /admin, /historico. O bot não pede senha, código SMS nem token Claro. Saldo e recompensas só serão possíveis com documentação e autorização oficial.");
 if(text==="/auto_on") { await env.DB.prepare("UPDATE users SET auto_enabled=1,preference='automatic' WHERE telegram_id=?").bind(u.telegram_id).run(); return reply(env,chat,"Preferência automática ativada. Como ainda falta integração autorizada da Claro, nenhuma coleta real será executada."); }
 if(text==="/auto_off") { await env.DB.prepare("UPDATE users SET auto_enabled=0,preference='manual' WHERE telegram_id=?").bind(u.telegram_id).run(); return reply(env,chat,"Automação desativada."); }
 if(text==="/admin") {
  if(!env.ADMIN_TELEGRAM_ID||String(u.telegram_id)!==String(env.ADMIN_TELEGRAM_ID)) return reply(env,chat,"Acesso restrito.");
  const s=await env.DB.prepare(`SELECT (SELECT COUNT(*) FROM users) users,(SELECT COUNT(*) FROM users WHERE julianday(last_seen)>=julianday('now','-30 day')) active,(SELECT COUNT(*) FROM users WHERE auto_enabled=1) auto,(SELECT COUNT(*) FROM operations) operations,(SELECT COUNT(*) FROM operations WHERE status='success') success,(SELECT COUNT(*) FROM operations WHERE status='blocked') blocked`).first();
  const recent=await env.DB.prepare("SELECT telegram_id,action,status,details,created_at FROM operations ORDER BY id DESC LIMIT 10").all();
  return reply(env,chat,`🔒 Painel administrador\nUsuários: ${s.users}\nAtivos 30 dias: ${s.active}\nAutomação ligada: ${s.auto}\nOperações: ${s.operations}\nConfirmadas reais: ${s.success}\nBloqueadas: ${s.blocked}\n\nOperações recentes:\n${(recent.results||[]).map(x=>`• ${x.telegram_id}: ${x.action} ${x.status} — ${x.created_at}`).join("\n")||"Nenhuma"}\n\nAviso: /broadcast texto`);
 }
 if(text.startsWith("/broadcast ")) {
  if(!env.ADMIN_TELEGRAM_ID||String(u.telegram_id)!==String(env.ADMIN_TELEGRAM_ID)) return reply(env,chat,"Acesso restrito.");
  const notice=text.slice(10).trim(); if(!notice) return reply(env,chat,"Uso: /broadcast texto do aviso");
  const users=await env.DB.prepare("SELECT telegram_id FROM users").all(); let ok=0,failed=0;
  for(const x of users.results||[]) { try { await tg(env,"sendMessage",{chat_id:x.telegram_id,text:"📢 Aviso do BOT 500:\n"+notice}); ok++; } catch {failed++;} }
  return reply(env,chat,`Aviso enviado. Entregues: ${ok}; falhas: ${failed}.`);
 }
 return reply(env,chat,"Escolha uma opção do menu.");
}
export default {
 async fetch(request,env) {
   const url=new URL(request.url);
   if(url.pathname==="/health") return Response.json({ok:true,service:"BOT 500",mode:"webhook"});
   if(url.pathname!==`/tg/${env.WEBHOOK_PATH}`) return new Response("Not found",{status:404});
   if(request.method!=="POST") return new Response("Method not allowed",{status:405});
   if(request.headers.get("X-Telegram-Bot-Api-Secret-Token")!==env.WEBHOOK_SECRET) return new Response("Unauthorized",{status:401});
   let body; try {body=await request.json();} catch {return new Response("Bad request",{status:400});}
   try { await handle(env,body); return new Response("ok"); }
   catch(e) { console.error("Update handling failed",e); return new Response("Internal error",{status:500}); }
 },
 async scheduled(controller,env,ctx) {
   const {results=[]}=await env.DB.prepare("SELECT telegram_id FROM users WHERE auto_enabled=1").all();
   for(const u of results) {
    await logOp(env,u.telegram_id,"auto_check","blocked","Integração autorizada do Prezão Free indisponível");
    try { await tg(env,"sendMessage",{chat_id:u.telegram_id,text:"Verificação automática não executada: falta integração autorizada do Prezão Free. Nenhum saldo foi consultado nem alterado."}); }
    catch(e) { console.error("Could not notify",u.telegram_id,e); }
   }
 }
};
