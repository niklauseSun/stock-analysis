import { ExternalLink, Newspaper } from "lucide-react";

import { getSafeExternalUrl } from "@/lib/safeUrl";
import type { NewsItem } from "@/types/stock";

type NewsListProps = {
  items: NewsItem[];
};

export function NewsList({ items }: NewsListProps) {
  return (
    <section className="rounded-md border bg-card">
      <div className="flex items-center gap-2 border-b px-4 py-3">
        <Newspaper aria-hidden="true" className="h-4 w-4 text-primary" />
        <h2 className="text-sm font-semibold text-foreground">新闻列表</h2>
      </div>
      {items.length > 0 ? (
        <ul className="divide-y">
          {items.map((item) => {
            const safeUrl = getSafeExternalUrl(item.url);
            return (
              <li className="p-4" key={`${item.title}-${item.url}`}>
                <div className="flex items-start justify-between gap-3">
                  <h3 className="text-sm font-semibold leading-6 text-foreground">
                    {item.title}
                  </h3>
                  {safeUrl ? (
                    <a
                      aria-label={`打开新闻：${item.title}`}
                      className="rounded-md p-1 text-muted-foreground hover:bg-muted hover:text-primary"
                      href={safeUrl}
                      rel="noopener noreferrer"
                      target="_blank"
                    >
                      <ExternalLink aria-hidden="true" className="h-4 w-4" />
                    </a>
                  ) : null}
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  {item.source} · {formatDateTime(item.published_at)}
                </p>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">{item.summary}</p>
              </li>
            );
          })}
        </ul>
      ) : (
        <p className="p-4 text-sm leading-6 text-muted-foreground">
          暂无相关新闻。报告中的新闻面分析应以数据不足处理。
        </p>
      )}
    </section>
  );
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
