// Shared pieces of the free Morning Brief sign-up: CORS, Resend calls, the signed link and the e-mails.
import CFG from "./config.json"

export const SITE = "https://nowhawk.com"
const ORIGINS = ["https://nowhawk.com", "https://www.nowhawk.com"]
export const EMAIL_RE = /^[^\s@<>"',;]+@[^\s@<>"',;]+\.[^\s@<>"',;]{2,}$/

export type Sector = { name: string; topic: string }
export const SECTORS: Record<string, Sector> = CFG.sectors
export const CONFIG = CFG

export function cors(req: Request): Record<string, string> {
  const o = req.headers.get("origin") || ""
  return ORIGINS.includes(o)
    ? { "Access-Control-Allow-Origin": o, "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "86400", Vary: "Origin" }
    : { Vary: "Origin" }
}

export function preflight(req: Request): Response {
  return new Response(null, { status: 204, headers: cors(req) })
}

export function reply(req: Request, body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store",
               "X-Content-Type-Options": "nosniff", ...cors(req) },
  })
}

// Requests from other sites are refused; a missing Origin (curl, a server) is refused too.
export function badOrigin(req: Request): boolean {
  return !ORIGINS.includes(req.headers.get("origin") || "")
}

export async function readJson(req: Request): Promise<Record<string, unknown>> {
  const raw = await req.text()
  if (raw.length > 4000) return {}
  try {
    const v = JSON.parse(raw)
    return v && typeof v === "object" ? v : {}
  } catch {
    return {}
  }
}

export function apiKey(): string {
  return (Netlify.env.get("RESEND_API_KEY") || "").trim()
}

export async function resend(method: string, path: string, payload?: unknown): Promise<{ status: number; data: any }> {
  const r = await fetch("https://api.resend.com" + path, {
    method,
    headers: { Authorization: `Bearer ${apiKey()}`, "Content-Type": "application/json", "User-Agent": "nowhawk-api/1" },
    body: payload === undefined ? undefined : JSON.stringify(payload),
  })
  let data: any = null
  try { data = await r.json() } catch { data = null }
  return { status: r.status, data }
}

// ---------------------------------------------------------------- the signed confirmation link
const enc = new TextEncoder()
const b64u = (b: Uint8Array) => Buffer.from(b).toString("base64url")

async function hmacKey(): Promise<CryptoKey> {
  // derived from the Resend key, so there is no second secret to keep
  const raw = await crypto.subtle.digest("SHA-256", enc.encode("nowhawk-semana-gratis|" + apiKey()))
  return crypto.subtle.importKey("raw", raw, { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"])
}

// Is this address getting the Morning Brief now? In the list and not unsubscribed. When Resend does not say which lists
// it is in, an existing subscribed contact counts as in: nobody gets a second welcome by mistake.
export async function inList(email: string, found: { status: number; data: any }): Promise<boolean> {
  if (found.status !== 200 || !found.data?.email || found.data.unsubscribed) return false
  const r = await resend("GET", `/contacts/${encodeURIComponent(email)}/segments`)
  if (r.status !== 200 || !Array.isArray(r.data?.data)) return true
  return r.data.data.some((x: any) => x?.id === CFG.segment_id)
}

export async function sign(data: { e: string; s: string; x: number }): Promise<string> {
  const body = b64u(enc.encode(JSON.stringify(data)))
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", await hmacKey(), enc.encode(body)))
  return body + "." + b64u(mac)
}

export async function verify(token: string): Promise<{ e: string; s: string; x: number } | null> {
  const m = /^([A-Za-z0-9_-]{10,1500})\.([A-Za-z0-9_-]{43})$/.exec(token || "")
  if (!m) return null
  const ok = await crypto.subtle.verify("HMAC", await hmacKey(), Buffer.from(m[2], "base64url"), enc.encode(m[1]))
  if (!ok) return null
  try {
    const d = JSON.parse(Buffer.from(m[1], "base64url").toString("utf8"))
    if (typeof d.e !== "string" || typeof d.s !== "string" || typeof d.x !== "number") return null
    return d
  } catch {
    return null
  }
}

export async function hash(text: string): Promise<string> {
  return b64u(new Uint8Array(await crypto.subtle.digest("SHA-256", enc.encode("nh|" + text)))).slice(0, 32)
}

// ---------------------------------------------------------------- e-mails (same look as the robot's)
const esc = (t: string) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;")

export function day(d: Date): string {
  return new Intl.DateTimeFormat("pt-BR", { day: "numeric", month: "long", timeZone: "America/Sao_Paulo" }).format(d)
}

function html(title: string, paras: string[], cta?: [string, string]): string {
  const font = "'Instrument Sans',Helvetica,Arial,sans-serif"
  const serif = "'Instrument Serif',Georgia,'Times New Roman',serif"
  let body = paras.map(p => `<p style="margin:0 0 16px;font:400 17px/1.6 ${font};color:#0A0F24">${p}</p>`).join("")
  if (cta) {
    body += `<p style="margin:28px 0 0"><a href="${esc(cta[1])}" style="display:inline-block;background:#1534C9;color:#ffffff;` +
      `text-decoration:none;font:600 16px ${font};padding:14px 24px;border-radius:999px">${cta[0]}</a></p>`
  }
  return `<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title}</title></head><body style="margin:0;background:#EFEDE7">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#EFEDE7"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px">
<tr><td style="background:#1534C9;border-radius:20px 20px 0 0;padding:28px 32px">
<img src="${SITE}/assets/email/nowhawk-white.png" width="144" height="28" alt="NowHawk" style="display:block;border:0">
<h1 style="margin:28px 0 0;font:400 40px/1.05 ${serif};color:#ffffff">${title}</h1></td></tr>
<tr><td style="background:#ffffff;padding:32px">${body}</td></tr>
<tr><td style="background:#0A0F24;border-radius:0 0 20px 20px;padding:24px 32px;font:400 13px/1.6 ${font};color:#AEB4CC">
Saiba antes da reunião. NowHawk, um produto NeuroplianceLAB.<br>Informação e análise, não recomendação de investimento.<br>
<a href="${SITE}/termos/" style="color:#AEB4CC">Termos</a> &nbsp; <a href="${SITE}/privacidade/" style="color:#AEB4CC">Privacidade</a></td></tr>
</table></td></tr></table></body></html>`
}

function text(title: string, paras: string[], cta?: [string, string]): string {
  const plain = paras.map(p => p.replace(/<[^>]+>/g, "").replace(/&amp;/g, "&").replace(/&nbsp;/g, " "))
  return [title, ...plain, cta ? `${cta[0]}: ${cta[1]}` : ""].filter(Boolean).join("\n\n")
}

export async function send(to: string, subject: string, title: string, paras: string[], cta?: [string, string]) {
  const r = await resend("POST", "/emails", {
    from: CFG.from, to: [to], reply_to: CFG.reply_to, subject,
    html: html(title, paras, cta), text: text(title, paras, cta),
  })
  if (r.status >= 300) throw new Error("resend " + r.status)
}

export function sectorName(slug: string): string {
  return esc(SECTORS[slug]?.name || "")
}
