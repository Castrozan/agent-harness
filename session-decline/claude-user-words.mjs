const SYSTEM_REMINDER = /<system-reminder>.*?<\/system-reminder>/gs;
const COMMAND = /<command-name>(.*?)<\/command-name>.*?<command-args>(.*?)<\/command-args>/s;

function joinedText(content) {
  if (typeof content === "string") return content;
  return (content ?? [])
    .filter((block) => block.type === "text")
    .map((block) => block.text)
    .join("\n");
}

function isFromUser(origin) {
  return origin?.kind === "human" || origin?.asUser === true;
}

function commandWithArguments(text) {
  const [, name, args] = text.match(COMMAND) ?? [];
  return args?.trim() ? `${name} ${args.trim()}` : "";
}

export function claudeReply(record) {
  return record.type === "assistant" ? joinedText(record.message?.content).trim() : "";
}

export function claudeUserWords(record) {
  if (record.isMeta || record.isCompactSummary) return "";
  if (record.type === "attachment") {
    const { type, origin, prompt } = record.attachment ?? {};
    return type === "queued_command" && isFromUser(origin) ? joinedText(prompt).trim() : "";
  }
  if (record.type !== "user") return "";
  const text = joinedText(record.message?.content).replace(SYSTEM_REMINDER, "").trim();
  if (text.startsWith("<command-")) return commandWithArguments(text);
  return isFromUser(record.origin) && !text.startsWith("[Request interrupted") ? text : "";
}
