import type { EngineInterface, Register, SessionCompactInput, SessionMessage } from 'claude-code'

export const COMPACTION_BRIEF = [
  'Above every other rule: never repeat anything the user asked to forget, not even inside a verbatim quote of their message. Write [forgotten] in its place.',
  '',
  'Keep the durable state of this session, concretely, ahead of any narrative:',
  '',
  '- Goal: the objective as it now stands and every requirement or constraint the user stated, in their words.',
  '- Decisions: what was decided and why, and each option the user rejected or corrected. Include what you proposed or concluded and the user accepted or let stand, with its reasons and exact values, marked as accepted or as unanswered.',
  '- Files: every path created or changed, and the git revision the work started from.',
  '- Verification: rebuild, test and CI results, with the command that reran each and every run URL.',
  '- Open work: the next concrete action, questions awaiting the user, and any subagent, workflow or background task still running with its id.',
  '- Trackers: the path of any active .deep-work plan or HEARTBEAT.md file.',
  '',
  "Quote paths, identifiers, commands, URLs and the user's corrections verbatim.",
  'Drop verbose tool output, raw research dumps and dead ends nobody acted on.',
].join('\n')

const LOOKUP_TIMEOUT_MILLISECONDS = 5_000
const LONGEST_FAILURE_CHARACTERS = 500

const lastMessageSummarizedAhead = new Map<string, string>()

function withBrief(compaction: SessionCompactInput): SessionCompactInput {
  return {
    ...compaction,
    instructions: compaction.instructions
      ? `${compaction.instructions}\n\n${COMPACTION_BRIEF}`
      : COMPACTION_BRIEF,
  }
}

function takeSummaryMadeAhead({ trigger, agentId = '', messages }: SessionCompactInput): boolean {
  const last = lastMessageSummarizedAhead.get(agentId)
  lastMessageSummarizedAhead.delete(agentId)
  return trigger === 'auto' && last !== undefined && messages.some(({ handle }) => handle === last)
}

async function agreedProposals($: EngineInterface): Promise<string> {
  const { transcriptPath } = await $.session.info()
  const script = `${$.plugin.root}/../../../../../../tools/wellkept/bin/wellkept.mjs`
  const { exitCode, stdout, stderr } = await $.process.run(
    ['node', script, 'restore', '--harness', 'claude', '--parts', 'proposals'],
    {
      stdin: JSON.stringify({ session_id: await $.session.id(), transcript_path: transcriptPath }),
      timeoutMs: LOOKUP_TIMEOUT_MILLISECONDS,
    },
  )
  return exitCode === 0 ? stdout : `${script} failed: ${stderr.slice(-LONGEST_FAILURE_CHARACTERS)}`
}

function afterSummary(messages: readonly SessionMessage[], text: string): SessionMessage[] {
  const [summary, ...kept] = messages
  const added: SessionMessage = { role: 'user', text, toolUses: [] }
  return summary ? [summary, added, ...kept] : [added]
}

export const register: Register = (on) => {
  on('session.compact', async ($, compaction, next) => {
    const compacted = await next(takeSummaryMadeAhead(compaction) ? compaction : withBrief(compaction))
    if (compacted.skip !== undefined) return compacted
    if (compaction.trigger === 'precompute') {
      const last = compaction.messages.at(-1)?.handle
      if (last) lastMessageSummarizedAhead.set(compaction.agentId ?? '', last)
      return compacted
    }
    if (compaction.agentId) return compacted
    const proposals = await agreedProposals($).catch((failure) => `Agreed proposals were not restored: ${failure}`)
    return proposals ? { ...compacted, messages: afterSummary(compacted.messages, proposals) } : compacted
  })
}
