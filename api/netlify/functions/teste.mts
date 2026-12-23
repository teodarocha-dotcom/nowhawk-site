// POST /api/teste  {email, setor, hp, ms}
// Someone asked for the free Morning Brief on nowhawk.com. We never add them here: we only e-mail a signed link,
// so it starts only when the owner of the address confirms it (confirmar.mts).
// The answer is the same whatever the address, so nobody can use this to learn who is on the list.
import type { Config } from "@netlify/functions"
import { getStore } from "@netlify/blobs"
import { preflight, inList, EMAIL_RE, SECTORS, SITE, apiKey, badOrigin, hash, readJson, reply, resend, sectorName, send, sign } from "../../lib/shared.mts"

const COOLDOWN_MS = 15 * 60 * 1000 // one e-mail per address every 15 minutes
const LINK_HOURS = 72

export default async (req: Request) => {
  if (req.method === "OPTIONS") return preflight(req)
  if (req.method !== "POST") return reply(req, { ok: false }, 405)
  if (badOrigin(req)) return reply(req, { ok: false }, 403)
  const b = await readJson(req)
  const email = String(b.email || "").trim().toLowerCase()
  const setor = String(b.setor || "")
  if (email.length > 254 || !EMAIL_RE.test(email) || !SECTORS[setor]) return reply(req, { ok: false, erro: "dados" }, 400)
  // a filled hidden field or a form sent too fast is a robot: answer as if it worked
  if (b.hp || Number(b.ms || 0) < 2500) return reply(req, { ok: true })
  if (!apiKey()) return reply(req, { ok: false, erro: "config" }, 503)

  try {
    const store = getStore("semana-gratis")
    const k = await hash(email)
    const last = Number((await store.get(k)) || 0)
    if (Date.now() - last < COOLDOWN_MS) return reply(req, { ok: true })
    await store.set(k, String(Date.now()))
  } catch {
    // without the store the sign-up still works; the rate limit below still applies
  }

  const found = await resend("GET", `/contacts/${encodeURIComponent(email)}`)
  if (found.status >= 500 || found.status === 401 || found.status === 403) return reply(req, { ok: false, erro: "envio" }, 502)
  const name = sectorName(setor)
  try {
    if (await inList(email, found)) {
      await send(email, "Este e-mail já está com a gente | NowHawk", "Este e-mail já está na lista.", [
        "Você pediu o Morning Brief grátis, e este e-mail já recebe. Está tudo certo: ele continua chegando todo dia útil, antes das 7h.",
        "Para trocar de setor, use o link no fim de qualquer brief. Se ele não estiver chegando, olhe as pastas de spam e de promoções.",
        "Se não foi você que pediu, pode ignorar este e-mail.",
      ], ["Ver o radar ao vivo", `${SITE}/`])
    } else {
      const token = await sign({ e: email, s: setor, x: Math.floor(Date.now() / 1000) + LINK_HOURS * 3600 })
      await send(email, "Confirme o seu Morning Brief | NowHawk", "Falta um clique.", [
        `Você pediu o Morning Brief grátis de <b>${name}</b>. Para começar, confirme que este e-mail é seu.`,
        "O link vale por 3 dias. Se não foi você que pediu, ignore este e-mail: sem a confirmação, nada acontece.",
        "É gratuito, sem cartão e sem prazo para acabar. Para parar, basta um clique no fim de qualquer brief.",
      ], ["Confirmar e começar", `${SITE}/teste/confirmar/#t=${token}`])
    }
  } catch {
    return reply(req, { ok: false, erro: "envio" }, 502)
  }
  return reply(req, { ok: true })
}

export const config: Config = {
  path: "/api/teste",
  method: ["POST", "OPTIONS"],
  rateLimit: { action: "rate_limit", windowLimit: 5, windowSize: 60, aggregateBy: ["ip", "domain"] },
}
