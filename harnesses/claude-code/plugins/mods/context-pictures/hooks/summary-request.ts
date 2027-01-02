const SUMMARY_MARK = 'cc_sidecar=reactive-compact'
const BILLING_HEADER_OPENING = 'x-anthropic-billing-header'
const COMPLETE_SUMMARY = [
  'Write the summary at once, without planning it first, and make it complete: whoever reads it knows nothing else.',
  'Go through the whole conversation from its first message to its last, and give each decision with its reason, each rejected option, each correction by the user in their words, and every exact value, path, command, hash, version and count that later work could need, as well as what was never verified.',
].join(' ')
const WRITE_AT_ONCE = {
  role: 'system',
  content: [{ type: 'text', text: COMPLETE_SUMMARY }],
  output_config: { effort: 'low' },
}

export function writtenAtOnce(body: string): string | undefined {
  if (!body.includes(SUMMARY_MARK)) return undefined
  const request = JSON.parse(body)
  const isSummary =
    Array.isArray(request.system) &&
    request.system.some(
      ({ text }: { text?: string }) => text?.startsWith(BILLING_HEADER_OPENING) && text.includes(SUMMARY_MARK),
    )
  if (!isSummary || !request.output_config?.effort) return undefined
  return JSON.stringify({ ...request, messages: [...request.messages, WRITE_AT_ONCE] })
}
