// POST /api/confirmar  {t}
// The owner of the address opened the signed link (nowhawk.com/teste/confirmar/#t=...) and pressed the button.
// The contact is created in the "Morning Brief" list with the chosen sector. It is free and has no end date.
// Someone who left the list and confirms again comes back, with the sector chosen now.
import type { Config } from "@netlify/functions"
import { CONFIG, preflight, inList, SECTORS, apiKey, badOrigin, readJson, reply, resend, sectorName, send, verify } from "../../lib/shared.mts"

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
  if (await inList(d.e, found)) return reply(req, { ok: true, estado: "ja", setor: d.s, nome: name })
  if (found.status !== 404 && found.status !== 200) return reply(req, { ok: false, erro: "envio" }, 502)

  const topics = [{ id: SECTORS[d.s].topic, subscription: "opt_in" }]
  let made: { status: number }
  if (found.status === 200) {
    // known address, outside the list or unsubscribed: back in, because its owner just confirmed it
    const at = `/contacts/${encodeURIComponent(d.e)}`
    await resend("POST", `${at}/segments/${CONFIG.segment_id}`, {})
    await resend("PATCH", `${at}/topics`, topics)
    made = await resend("PATCH", at, { unsubscribed: false })
  } else {
    made = await resend("POST", "/contacts", { email: d.e, unsubscribed: false, segments: [{ id: CONFIG.segment_id }], topics })
  }
  if (made.status >= 300) {
    // a double click can create it between the two calls: then it is already done
    const again = await resend("GET", `/contacts/${encodeURIComponent(d.e)}`)
    if (again.status === 200 && again.data?.email) return reply(req, { ok: true, estado: "ja", setor: d.s, nome: name })
    return reply(req, { ok: false, erro: "envio" }, 502)
  }

  try {
    await send(d.e, "Bem-vindo ao Morning Brief | NowHawk", "Bem-vindo ao Morning Brief.", [
      `O seu primeiro Morning Brief de <b>${sectorName(d.s)}</b> chega no próximo dia útil, antes das 7h (horário de Brasília).`,
      "Ele vem deste endereço: <b>brief@nowhawk.com</b>. Para não cair no spam, salve esse endereço nos seus contatos.",
      "É gratuito, sem cartão e sem prazo para acabar. Para trocar de setor ou parar, use o link no fim de qualquer brief.",
      "Alguma dúvida? É só responder este e-mail.",
    ], ["Ver o radar ao vivo", "https://nowhawk.com/"])
  } catch {
    // it started anyway; the brief itself is the proof
  }
  return reply(req, { ok: true, estado: "novo", setor: d.s, nome: name })
}

export const config: Config = {
  path: "/api/confirmar",
  method: ["POST", "OPTIONS"],
  rateLimit: { action: "rate_limit", windowLimit: 10, windowSize: 60, aggregateBy: ["ip", "domain"] },
}
