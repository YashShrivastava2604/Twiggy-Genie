import React from "react";

// A deliberately small, safe subset of formatting used in Genie responses.
// No raw HTML, executable links, or dangerouslySetInnerHTML.
function inline(text) {
  return text.split(/(\*\*[^*\n]+\*\*|`[^`\n]+`)/g).map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) return <strong key={i}>{part.slice(2, -2)}</strong>;
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) return <code key={i} className="rounded bg-stone-100 px-1 text-xs">{part.slice(1, -1)}</code>;
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
}
export default function MessageText({ content }) {
  return <div className="whitespace-pre-wrap break-words leading-relaxed">{inline(content)}</div>;
}
