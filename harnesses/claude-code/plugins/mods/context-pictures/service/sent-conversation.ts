import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs'

type Block = { type: string; text?: string; cache_control?: unknown }
type Message = { role: string; content: string | Block[] }
export type Conversation = {
  model: string
  thread?: { type: string }
  system?: Block[]
  tools?: Block[]
  messages: Message[]
}
type Opening = Pick<Conversation, 'system' | 'tools' | 'messages'>
type Picture = (message: Message) => Promise<Message>

const HOUR_MILLISECONDS = 3_600_000
const OPENING_LIFETIME_MILLISECONDS = 72 * HOUR_MILLISECONDS
const MESSAGE_LIFETIME_MILLISECONDS = 6 * HOUR_MILLISECONDS
const CACHE_LIFETIME_MILLISECONDS = HOUR_MILLISECONDS
const BILLING_HEADER_OPENING = 'x-anthropic-billing-header'

const digest = (value: unknown): string => createHash('sha256').update(JSON.stringify(value)).digest('hex').slice(0, 32)
const unmarked = <Marked extends Block>({ cache_control, ...block }: Marked) => block as Marked
const blocksOf = ({ content }: Message): Block[] =>
  typeof content === 'string' ? [{ type: 'text', text: content } as Block] : content
const messageKey = (message: Message): string => digest([message.role, blocksOf(message).map(unmarked)])
const withoutMarks = (message: Message): Message => ({ ...message, content: blocksOf(message).map(unmarked) })

function openingFamily({ model, system = [], tools = [], messages }: Conversation): string {
  const lasting = system.filter((block) => !JSON.stringify(block).includes(BILLING_HEADER_OPENING))
  return digest([model, lasting.map(unmarked), tools.map(unmarked), messageKey(messages[0])])
}

function withMarksOf(original: Message, sent: Message): Message {
  const mark = blocksOf(original).findLast(({ cache_control }) => cache_control)?.cache_control
  if (!mark) return sent
  const blocks = blocksOf(sent)
  const markedFromEnd = blocksOf(original)
    .toReversed()
    .findIndex(({ cache_control }) => cache_control)
  const position = Math.max(0, blocks.length - 1 - markedFromEnd)
  return { ...sent, content: blocks.map((block, index) => (index === position ? { ...block, cache_control: mark } : block)) }
}

export class SentConversations {
  constructor(private readonly directory: string) {
    mkdirSync(directory, { recursive: true, mode: 0o700 })
  }

  private write(name: string, value: unknown): void {
    const path = `${this.directory}/${name}.json`
    writeFileSync(`${path}.${process.pid}`, JSON.stringify(value))
    renameSync(`${path}.${process.pid}`, path)
  }

  private read<Value>(name: string): Value | undefined {
    const path = `${this.directory}/${name}.json`
    return existsSync(path) ? JSON.parse(readFileSync(path, 'utf8')) : undefined
  }

  forgetOld(): void {
    for (const name of readdirSync(this.directory)) {
      const path = `${this.directory}/${name}`
      const lifetime = name.startsWith('opening-') ? OPENING_LIFETIME_MILLISECONDS : MESSAGE_LIFETIME_MILLISECONDS
      const written = statSync(path, { throwIfNoEntry: false })?.mtimeMs
      if (written && Date.now() - written > lifetime) rmSync(path, { force: true })
    }
  }

  rememberOpening(original: Conversation, sent: Conversation): void {
    const keys = original.messages.map(messageKey)
    this.write(`opening-${openingFamily(original)}-${keys.length}-${digest(keys)}`, {
      system: sent.system?.map(unmarked),
      tools: sent.tools?.map(unmarked),
      messages: sent.messages.map(withoutMarks),
    } satisfies Opening)
  }

  rememberTurn(original: Message[], sent: Message[]): void {
    if (original.length !== sent.length) return
    original.forEach((message, index) => {
      if (message.role === 'user') this.write(`message-${messageKey(message)}`, withoutMarks(sent[index]))
    })
  }

  private openingOf(conversation: Conversation): { length: number; name: string; opening: Opening } | undefined {
    const prefix = `opening-${openingFamily(conversation)}-`
    const keys = conversation.messages.map(messageKey)
    const [length, name] =
      readdirSync(this.directory)
        .filter((file) => file.startsWith(prefix) && file.endsWith('.json'))
        .map((file): [number, string] => [Number(file.slice(prefix.length).split('-')[0]), file.slice(0, -'.json'.length)])
        .filter(([count, file]) => count <= keys.length && file.endsWith(`-${digest(keys.slice(0, count))}`))
        .sort(([first], [second]) => second - first)[0] ?? []
    const opening = name ? this.read<Opening>(name) : undefined
    return opening && length && name ? { length, name, opening } : undefined
  }

  private ageOf(name: string): number {
    const written = statSync(`${this.directory}/${name}.json`, { throwIfNoEntry: false })?.mtimeMs
    return written ? Date.now() - written : Number.POSITIVE_INFINITY
  }

  private async sentFormOf(message: Message, picture: Picture): Promise<Message> {
    const remembered = this.read<Message>(`message-${messageKey(message)}`)
    if (remembered) return remembered
    const blocks = blocksOf(message)
    if (message.role !== 'user' || blocks[0]?.type !== 'tool_result') return message
    const addition = blocks.at(-1)
    if (addition?.type !== 'text') return picture(message)
    const before = await this.sentFormOf({ ...message, content: blocks.slice(0, -1) }, picture)
    return { ...before, content: [...blocksOf(before), addition] }
  }

  private isCached({ name, messages }: { name: string; messages: Message[] }): boolean {
    const ages = messages.flatMap((message) => {
      const blocks = blocksOf(message)
      return [blocks, blocks.slice(0, -1)].map((content) => this.ageOf(`message-${messageKey({ ...message, content })}`))
    })
    return Math.min(this.ageOf(name), ...ages) < CACHE_LIFETIME_MILLISECONDS
  }

  async repeat(conversation: Conversation, picture: Picture): Promise<Conversation | undefined> {
    const found = this.openingOf(conversation)
    if (!found) return undefined
    const later = conversation.messages.slice(found.length)
    if (!this.isCached({ name: found.name, messages: later })) return undefined
    const sent: Message[] = []
    for (const message of later) sent.push(withMarksOf(message, await this.sentFormOf(message, picture)))
    return { ...conversation, ...found.opening, messages: [...found.opening.messages, ...sent] }
  }
}
