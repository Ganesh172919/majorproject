/** React escapes all text. Only bold markers and line breaks have formatting. */
export function MessageText({ text }: { text: string }) {
  return <span className="message-text">{text.split(/\*\*(.*?)\*\*/gs).map((part, index) =>
    index % 2 ? <strong key={index}>{part}</strong> : part)}</span>
}
