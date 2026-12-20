// POST /api/confirmar  {t}
// The owner of the address opened the signed link (nowhawk.com/teste/confirmar/#t=...) and pressed the button.
// The contact is created in the "Morning Brief" list with the chosen sector, and in "Semana grátis", which
// the robot reads to end the week after 7 days (engine/asaas.py). One free week per address: an address
// that already exists in Resend is never added again here.
import type { Config } from "@netlify/functions"
import { CONFIG, preflight, SECTORS, apiKey, badOrigin, day, readJson, reply, resend, sectorName, send, verify } from "../../lib/shared.mts"

export default async (req: Request) => {
  if (req.method === "OPTIONS") return preflight(req)
  if (req.method !== "POST") return reply(req, { ok: false }, 405)
  if (badOrigin(req)) return reply(req, { ok: false }, 403)
  if (!apiKey()) return reply(req, { ok: false, erro: "config" }, 503)
  const b = await readJson(req)
  const d = await verify(String(b.t || ""))
  if (!d || !SECTORS[d.s]) return reply(req, { ok: false, erro: "link" }, 400)
  if (d.x < Date.now() / 1000) return reply(req, { ok: false, erro: "vencido", setor: d.s }, 410)

  const name = SECTORS[d.s].name
  const found = await resend("GET", `/contacts/${encodeURIComponent(d.e)}`)
  if (found.status === 200 && found.data?.email) return reply(req, { ok: true, estado: "ja", setor: d.s, nome: name })
  if (found.status !== 404) return reply(req, { ok: false, erro: "envio" }, 502)

  const made = await resend("POST", "/contacts", {
    email: d.e,
    unsubscribed: false,
    segments: [{ id: CONFIG.segment_id }, { id: CONFIG.trial_segment_id }],
    topics: [{ id: SECTORS[d.s].topic, subscription: "opt_in" }],
  })
  if (made.status >= 300) {
    // a double click can create it between the two calls: then it is already done
    const again = await resend("GET", `/contacts/${encodeURIComponent(d.e)}`)
    if (again.status === 200 && again.data?.email) return reply(req, { ok: true, estado: "ja", setor: d.s, nome: name })
    return reply(req, { ok: false, erro: "envio" }, 502)
  }

  const until = day(new Date(Date.now() + CONFIG.trial_days * 86400000))
  try {
    await send(d.e, "Sua semana grátis começou | NowHawk", "Sua semana grátis começou.", [
      `O seu primeiro Morning Brief de <b>${sectorName(d.s)}</b> chega no próximo dia útil, antes das 7h (horário de Brasília). A semana grátis vai até <b>${until}</b>.`,
      "Ele vem deste endereço: <b>brief@nowhawk.com</b>. Para não cair no spam, salve esse endereço nos seus contatos.",
      "Não pedimos cartão, e nada é cobrado. No fim da semana, mandamos um único e-mail com os links para assinar, se você quiser continuar. Se não quiser, não precisa fazer nada.",
      "Alguma dúvida? É só responder este e-mail.",
    ], ["Ver o radar ao vivo", "https://nowhawk.com/"])
  } catch {
    // the week started anyway; the brief itself is the proof
  }
  return reply(req, { ok: true, estado: "novo", setor: d.s, nome: name, ate: until })
}

export const config: Config = {
  path: "/api/confirmar",
  method: ["POST", "OPTIONS"],
  rateLimit: { action: "rate_limit", windowLimit: 10, windowSize: 60, aggregateBy: ["ip", "domain"] },
}
