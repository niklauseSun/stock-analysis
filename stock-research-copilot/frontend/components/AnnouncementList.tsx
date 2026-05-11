import { ExternalLink, FileSearch } from "lucide-react";

import { getSafeExternalUrl } from "@/lib/safeUrl";
import type { Announcement } from "@/types/stock";

type AnnouncementListProps = {
  items: Announcement[];
};

export function AnnouncementList({ items }: AnnouncementListProps) {
  return (
    <section className="rounded-md border bg-card">
      <div className="flex items-center gap-2 border-b px-4 py-3">
        <FileSearch aria-hidden="true" className="h-4 w-4 text-primary" />
        <h2 className="text-sm font-semibold text-foreground">公告列表</h2>
      </div>
      {items.length > 0 ? (
        <ul className="divide-y">
          {items.map((item) => {
            const safeUrl = getSafeExternalUrl(item.url);
            return (
              <li className="p-4" key={`${item.title}-${item.url}`}>
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-sm font-semibold leading-6 text-foreground">
                        {item.title}
                      </h3>
                      {item.is_important ? (
                        <span className="rounded-md border border-primary/30 bg-secondary px-2 py-0.5 text-xs font-medium text-primary">
                          重要
                        </span>
                      ) : null}
                    </div>
                    <p className="mt-1 text-xs text-muted-foreground">
                    {item.source} · {item.type} · {formatDateTime(item.published_at)}
                    </p>
                  </div>
                  {safeUrl ? (
                    <a
                      aria-label={`打开公告：${item.title}`}
                      className="rounded-md p-1 text-muted-foreground hover:bg-muted hover:text-primary"
                      href={safeUrl}
                      rel="noopener noreferrer"
                      target="_blank"
                    >
                      <ExternalLink aria-hidden="true" className="h-4 w-4" />
                    </a>
                  ) : null}
                </div>
              </li>
            );
          })}
        </ul>
      ) : (
        <p className="p-4 text-sm leading-6 text-muted-foreground">
          暂无公司公告。报告中的公告面分析应以数据不足处理。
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
