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

const definesTool = ({ tool }: Block): boolean => tool?.type === 'tool_definition'

const opensPicturedTurns = (message: Message): boolean =>
  blocksOf(message)[0]?.text?.startsWith(PICTURED_TURNS_OPENING) ?? false

const isSystemBlockList = (message?: Message): boolean =>
  message?.role === 'system' && Array.isArray(message.content)

function applyToolChange(
  lasting: Map<string, Block>,
  definedHere: Set<string>,
  change: Block,
): void {
  const name = toolName(change)
  if (definesTool(change)) definedHere.add(name)
  if (change.type === 'tool_removal' && definedHere.has(name)) lasting.delete(name)
  else lasting.set(name, change)
}

function lastingToolChanges(messages: Message[]): Block[] {
  const lasting = new Map<string, Block>()
  const definedHere = new Set<string>()
  for (const { cache_control, ...change } of messages.flatMap(blocksOf).filter(isToolChange)) {
    applyToolChange(lasting, definedHere, change)
  }
  return [...lasting.values()]
}

function insertToolChanges(pictured: Message[], position: number, changes: Block[]): Message[] {
  const following = pictured.slice(position + 1)
  const joined = isSystemBlockList(following[0]) ? following.splice(0, 1) : []
  return [
    ...pictured.slice(0, position + 1),
    { role: 'system', content: [...changes, ...joined.flatMap(blocksOf)] },
    ...following,
  ]
}

export function keepToolChanges(
  original: Message[],
  pictured: Message[],
  picturedTurns: number,
): Message[] {
  const position = pictured.findIndex(opensPicturedTurns)
  if (position < 0) return pictured
  const changes = lastingToolChanges(original.slice(position, position + picturedTurns))
  return changes.length === 0 ? pictured : insertToolChanges(pictured, position, changes)
}
