type Block = {
  type: string
  text?: string
  tool?: { type: string; name?: string; definition?: { name: string } }
  cache_control?: unknown
}
type Message = { role: string; content: string | Block[] }

const PICTURED_TURNS_OPENING = '[Earlier turns of THIS conversation'

const blocksOf = ({ content }: Message): Block[] => (Array.isArray(content) ? content : [])

const isToolChange = ({ type }: Block): boolean =>
  type === 'tool_addition' || type === 'tool_removal'

const toolName = ({ tool }: Block): string => tool?.definition?.name ?? tool?.name ?? ''

function lastingToolChanges(messages: Message[]): Block[] {
  const changes = new Map<string, Block>()
  const definedHere = new Set<string>()
  for (const { cache_control, ...change } of messages.flatMap(blocksOf).filter(isToolChange)) {
    const name = toolName(change)
    if (change.tool?.type === 'tool_definition') definedHere.add(name)
    if (change.type === 'tool_removal' && definedHere.has(name)) changes.delete(name)
    else changes.set(name, change)
  }
  return [...changes.values()]
}

export function keepToolChanges(
  original: Message[],
  pictured: Message[],
  picturedTurns: number,
): Message[] {
  const position = pictured.findIndex((message) =>
    blocksOf(message)[0]?.text?.startsWith(PICTURED_TURNS_OPENING),
  )
  if (position < 0) return pictured
  const changes = lastingToolChanges(original.slice(position, position + picturedTurns))
  if (changes.length === 0) return pictured

  const next = pictured[position + 1]
  const joinsNext = next?.role === 'system' && Array.isArray(next.content)
  return [
    ...pictured.slice(0, position + 1),
    { role: 'system', content: [...changes, ...(joinsNext ? blocksOf(next) : [])] },
    ...pictured.slice(position + (joinsNext ? 2 : 1)),
  ]
}
