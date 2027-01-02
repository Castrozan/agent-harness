import type { HttpInit } from 'claude-code'

type Block = { type: string; text?: string }
type Message = { role: string; content: string | Block[]; output_config?: { effort: string } }
type StoredRequest = HttpInit & { body: string }

const BILLING_HEADER_OPENING = 'x-anthropic-billing-header'
const COMPACTION_MARK = 'cc_sidecar=reactive-compact'
const FALLBACK_FEATURE = 'server-side-fallback-2026-07-01'
const LONG_CACHE_FEATURE = 'extended-cache-ttl-2025-04-11'
const COMPLETE_SUMMARY = [
  'Write the summary at once, without planning it first, and make it complete: whoever reads it knows nothing else.',
  'Go through the whole conversation from its first message to its last, and give each decision with its reason, each rejected option, each correction by the user in their words, and every exact value, path, command, hash, version and count that later work could need, as well as what was never verified.',
].join(' ')
const WRITE_AT_ONCE: Message = {
  role: 'system',
  content: [{ type: 'text', text: COMPLETE_SUMMARY }],
  output_config: { effort: 'low' },
}

const withStoredConversationFeatures = (headers: Record<string, string> = {}): Record<string, string> =>
  Object.fromEntries(
    Object.entries(headers).map(([name, value]) => [
      name,
      name.toLowerCase() === 'anthropic-beta' ? value.replace(FALLBACK_FEATURE, LONG_CACHE_FEATURE) : value,
    ]),
  )

export function continueStoredConversation(init: HttpInit, body: string): StoredRequest | undefined {
  if (!body.includes(COMPACTION_MARK)) return undefined
  const { tools, fallbacks, system, messages, ...request } = JSON.parse(body)
  if (!Array.isArray(system)) return undefined
  const billing = system.filter(({ text }: Block) => text?.startsWith(BILLING_HEADER_OPENING))
  if (!billing.some(({ text }: Block) => text?.includes(COMPACTION_MARK))) return undefined
  const answered = request.diagnostics?.previous_message_id
  const lastAnswer = messages.findLastIndex(({ role }: Message) => role === 'assistant')
  if (request.thread || !answered || lastAnswer < 0) return undefined
  const unanswered: Message[] = messages.slice(lastAnswer + 1)
  return {
    ...init,
    headers: withStoredConversationFeatures(init.headers),
    body: JSON.stringify({
      ...request,
      system: billing,
      thread: { type: 'continue', previous_message_id: answered },
      messages: request.output_config?.effort ? [...unanswered, WRITE_AT_ONCE] : unanswered,
    }),
  }
}
