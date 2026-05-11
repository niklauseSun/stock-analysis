"use client";

import { useEffect, useState, type ReactNode } from "react";
import { BarChart3, Info } from "lucide-react";

import {
  getFriendlyApiErrorMessage,
  getIndustryComparison
} from "@/services/stockApi";
import type {
  IndustryComparisonItem,
  IndustryComparisonMetrics,
  IndustryComparisonResponse
} from "@/types/stock";

type IndustryComparisonProps = {
  symbol: string;
};

type MetricKey = keyof IndustryComparisonMetrics;

const METRICS: Array<{
  key: MetricKey;
  label: string;
  type: "money" | "number" | "percent";
}> = [
  { key: "market_cap", label: "市值", type: "money" },
  { key: "revenue", label: "营收", type: "money" },
  { key: "net_profit", label: "净利润", type: "money" },
  { key: "gross_margin", label: "毛利率", type: "percent" },
  { key: "net_margin", label: "净利率", type: "percent" },
  { key: "roe", label: "ROE", type: "percent" },
  { key: "pe", label: "PE", type: "number" },
  { key: "pb", label: "PB", type: "number" },
  { key: "revenue_yoy", label: "营收增速", type: "percent" },
  { key: "net_profit_yoy", label: "利润增速", type: "percent" },
  { key: "return_1m", label: "近 1 月涨跌幅", type: "percent" },
  { key: "return_1y", label: "近 1 年涨跌幅", type: "percent" }
];

export function IndustryComparison({ symbol }: IndustryComparisonProps) {
  const [comparison, setComparison] = useState<IndustryComparisonResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setErrorMessage(null);

    getIndustryComparison(symbol)
      .then((nextComparison) => {
        if (isMounted) {
          setComparison(nextComparison);
        }
      })
      .catch((error: unknown) => {
        if (isMounted) {
          setComparison(null);
          setErrorMessage(getFriendlyApiErrorMessage(error));
        }
      })
      .finally(() => {
        if (isMounted) {
          setIsLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [symbol]);

  return (
    <section className="rounded-md border bg-card">
      <div className="flex flex-col gap-2 border-b px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2">
          <BarChart3 aria-hidden="true" className="h-4 w-4 text-primary" />
          <h2 className="text-sm font-semibold text-foreground">行业对比</h2>
        </div>
        {comparison ? (
          <span className="text-xs text-muted-foreground">
            {comparison.industry} · {comparison.comparison[0]?.source ?? "数据源未提供"} ·{" "}
            {formatDateTime(comparison.generated_at)}
          </span>
        ) : null}
      </div>

      {isLoading ? (
        <p className="p-4 text-sm text-muted-foreground">正在整理同行业对比...</p>
      ) : errorMessage ? (
        <p className="p-4 text-sm leading-6 text-muted-foreground">{errorMessage}</p>
      ) : comparison && comparison.comparison.length > 0 ? (
        <div className="space-y-4 p-4">
          <IndustryComparisonTable items={comparison.comparison} />
          <IndustrySummary content={comparison.ai_summary.content} />
          <div className="flex items-start gap-2 rounded-md border bg-background p-3 text-xs leading-5 text-muted-foreground">
            <Info aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
            <p>
              行业对比仅展示规模、盈利能力、成长性和估值的相对位置，不构成投资建议。
              表格中的 N/A 表示当前 mock 数据缺失。
            </p>
          </div>
        </div>
      ) : (
        <p className="p-4 text-sm leading-6 text-muted-foreground">
          暂无可展示的同行业对比数据。
        </p>
      )}
    </section>
  );
}

function IndustryComparisonTable({ items }: { items: IndustryComparisonItem[] }) {
  return (
    <div className="overflow-x-auto rounded-md border bg-background">
      <table className="min-w-[1080px] border-collapse text-left text-xs">
        <thead className="bg-muted text-muted-foreground">
          <tr>
            <th className="sticky left-0 z-10 bg-muted px-3 py-2 font-medium">股票</th>
            {METRICS.map((metric) => (
              <th className="px-3 py-2 font-medium" key={metric.key}>
                {metric.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y">
          {items.map((item) => (
            <tr className={item.is_target ? "bg-primary/5" : undefined} key={item.stock.symbol}>
              <th className="sticky left-0 z-10 bg-inherit px-3 py-3 align-top font-medium">
                <span className="block text-foreground">{item.stock.name}</span>
                <span className="mt-1 block text-muted-foreground">{item.stock.symbol}</span>
                {item.is_target ? (
                  <span className="mt-2 inline-flex rounded-md border bg-card px-2 py-1 text-[11px] text-primary">
                    当前股票
                  </span>
                ) : null}
              </th>
              {METRICS.map((metric) => (
                <td className="whitespace-nowrap px-3 py-3 align-top" key={metric.key}>
                  {formatMetric(item.metrics[metric.key], metric.type, item.stock.currency)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function IndustrySummary({ content }: { content: string }) {
  const blocks = parseMarkdown(content);

  return (
    <div className="rounded-md border bg-background p-4">
      <h3 className="text-sm font-semibold text-foreground">AI 总结</h3>
      <div className="mt-3 space-y-3 text-sm leading-7 text-foreground">
        {blocks.length > 0 ? (
          blocks.map((block, index) => renderBlock(block, index))
        ) : (
          <p className="text-muted-foreground">暂无行业对比总结。</p>
        )}
      </div>
    </div>
  );
}

type MarkdownBlock =
  | { type: "heading"; text: string }
  | { type: "paragraph"; text: string }
  | { type: "list"; items: string[] };

function parseMarkdown(markdown: string): MarkdownBlock[] {
  const blocks: MarkdownBlock[] = [];
  let pendingList: string[] = [];

  function flushList() {
    if (pendingList.length > 0) {
      blocks.push({ type: "list", items: pendingList });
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
      blocks.push({ type: "heading", text: line.replace(/^##\s+/, "") });
      continue;
    }
    if (line.startsWith("- ")) {
      pendingList.push(line.replace(/^-\s+/, ""));
      continue;
    }
    flushList();
    blocks.push({ type: "paragraph", text: line.replace(/^>\s+/, "") });
  }

  flushList();
  return blocks;
}

function renderBlock(block: MarkdownBlock, index: number): ReactNode {
  if (block.type === "heading") {
    return (
      <h4 className="pt-2 text-sm font-semibold text-foreground" key={index}>
        {block.text}
      </h4>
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

function formatMetric(
  value: number | null,
  type: "money" | "number" | "percent",
  currency: string
) {
  if (value === null || value === undefined) {
    return "N/A";
  }

  if (type === "money") {
    return `${formatCompactNumber(value)} ${currency}`;
  }

  if (type === "percent") {
    return `${formatNumber(value)}%`;
  }

  return formatNumber(value);
}

function formatCompactNumber(value: number) {
  return new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 2,
    notation: "compact"
  }).format(value);
}

function formatNumber(value: number) {
  return new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 2,
    minimumFractionDigits: 0
  }).format(value);
}

function formatDateTime(value: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    month: "2-digit",
    year: "numeric"
  }).format(new Date(value));
}
