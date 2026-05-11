import type { ReactNode } from "react";
import { FileText } from "lucide-react";

type AIReportProps = {
  content?: string;
};

type MarkdownSection = {
  title: string;
  blocks: MarkdownBlock[];
};

type MarkdownBlock =
  | { type: "paragraph"; text: string }
  | { type: "blockquote"; text: string }
  | { type: "list"; items: string[] }
  | { type: "rule" };

export function AIReport({ content }: AIReportProps) {
  const sections = parseMarkdownSections(content ?? "");

  return (
    <section className="rounded-md border bg-card">
      <div className="flex items-center gap-2 border-b px-4 py-3">
        <FileText aria-hidden="true" className="h-4 w-4 text-primary" />
        <h2 className="text-sm font-semibold text-foreground">AI 核心报告</h2>
      </div>
      {sections.length > 0 ? (
        <div className="divide-y">
          {sections.map((section, index) => (
            <article className="p-4" key={`${section.title}-${index}`}>
              <h3 className="text-base font-semibold text-foreground">{section.title}</h3>
              <div className="mt-3 space-y-3 text-sm leading-7 text-foreground">
                {section.blocks.map((block, index) => renderBlock(block, index))}
              </div>
            </article>
          ))}
        </div>
      ) : (
        <p className="p-4 text-sm leading-6 text-muted-foreground">暂无 AI 报告内容。</p>
      )}
    </section>
  );
}

function parseMarkdownSections(markdown: string): MarkdownSection[] {
  const sections: MarkdownSection[] = [];
  let currentSection: MarkdownSection | null = null;
  let pendingList: string[] = [];

  function flushList() {
    if (pendingList.length > 0 && currentSection) {
      currentSection.blocks.push({ type: "list", items: pendingList });
      pendingList = [];
    }
  }

  for (const rawLine of markdown.split("\n")) {
    const line = rawLine.trim();
    if (!line) {
      flushList();
      continue;
    }

    if (line.startsWith("## ")) {
      flushList();
      currentSection = { title: line.replace(/^##\s+/, ""), blocks: [] };
      sections.push(currentSection);
      continue;
    }

    if (!currentSection) {
      currentSection = { title: "报告摘要", blocks: [] };
      sections.push(currentSection);
    }

    if (line.startsWith("- ")) {
      pendingList.push(line.replace(/^-\s+/, ""));
      continue;
    }

    flushList();

    if (line === "---") {
      currentSection.blocks.push({ type: "rule" });
    } else if (line.startsWith("> ")) {
      currentSection.blocks.push({
        type: "blockquote",
        text: line.replace(/^>\s+/, "")
      });
    } else if (line.startsWith("# ")) {
      currentSection.blocks.push({
        type: "paragraph",
        text: line.replace(/^#\s+/, "")
      });
    } else {
      currentSection.blocks.push({ type: "paragraph", text: line });
    }
  }

  flushList();
  return sections.filter((section) => section.title || section.blocks.length > 0);
}

function renderBlock(block: MarkdownBlock, index: number): ReactNode {
  if (block.type === "rule") {
    return <hr key={index} />;
  }

  if (block.type === "blockquote") {
    return (
      <blockquote
        className="rounded-md border-l-4 border-primary bg-muted px-3 py-2 text-muted-foreground"
        key={index}
      >
        {block.text}
      </blockquote>
    );
  }

  if (block.type === "list") {
    return (
      <ul className="list-disc space-y-1 pl-5" key={index}>
        {block.items.map((item, itemIndex) => (
          <li key={`${item}-${itemIndex}`}>{item}</li>
        ))}
      </ul>
    );
  }

  return <p key={index}>{block.text}</p>;
}
