"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { RefreshCw, ShieldAlert } from "lucide-react";

import { RiskBadge } from "@/components/RiskRadar";
import { ErrorMessage } from "@/components/stock/ErrorMessage";
import { Button } from "@/components/ui/button";
import { getSafeExternalUrl } from "@/lib/safeUrl";
import { getFriendlyRiskErrorMessage, listWatchlistRiskEvents } from "@/services/riskApi";
import type { RiskEvent, RiskLevel } from "@/types/stock";

export function RisksPageClient() {
  const [events, setEvents] = useState<RiskEvent[]>([]);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadEvents = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);

    try {
      setEvents(await listWatchlistRiskEvents());
    } catch (error) {
      setEvents([]);
      setErrorMessage(getFriendlyRiskErrorMessage(error));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadEvents();
  }, [loadEvents]);

  const counts = useMemo(() => countByLevel(events), [events]);

  return (
    <main className="min-h-screen bg-background">
      <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col px-4 py-4 sm:px-6 lg:px-8">
        <header className="flex flex-col gap-3 border-b py-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-medium text-muted-foreground">
              Stock Research Copilot / 股研 Copilot
            </p>
            <h1 className="mt-1 text-2xl font-semibold text-foreground">风险事件</h1>
            <p className="mt-2 text-sm leading-6 text-muted-foreground">
              基于自选股新闻和公告的规则识别结果，仅作为风险线索。
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button asChild variant="outline">
              <Link href="/">返回工作台</Link>
            </Button>
            <Button asChild variant="outline">
              <Link href="/watchlist">自选股</Link>
            </Button>
            <Button disabled={isLoading} onClick={loadEvents} type="button" variant="outline">
              <RefreshCw aria-hidden="true" className="mr-2 h-4 w-4" />
              刷新
            </Button>
          </div>
        </header>

        <section className="grid gap-4 py-4 lg:grid-cols-[320px_minmax(0,1fr)]">
          <aside className="h-fit rounded-lg border bg-card p-4">
            <div className="flex items-center gap-2">
              <ShieldAlert aria-hidden="true" className="h-4 w-4 text-primary" />
              <h2 className="text-base font-semibold text-foreground">风险线索统计</h2>
            </div>
            <dl className="mt-4 grid gap-3 text-sm">
              <Metric label="高风险线索" value={counts.high} />
              <Metric label="中风险线索" value={counts.medium} />
              <Metric label="低风险线索" value={counts.low} />
            </dl>
            <p className="mt-4 text-xs leading-5 text-muted-foreground">
              识别结果来自标题和摘要关键词匹配，需要结合原文继续核验。
            </p>
          </aside>

          <section className="min-w-0 rounded-lg border bg-card">
            <div className="border-b px-4 py-4 sm:px-6">
              <h2 className="text-base font-semibold text-foreground">事件列表</h2>
              <p className="mt-1 text-sm text-muted-foreground">共 {events.length} 条风险线索</p>
            </div>
            {errorMessage ? <ErrorMessage message={errorMessage} /> : null}
            {isLoading ? <LoadingState /> : null}
            {!isLoading && events.length === 0 ? <EmptyState /> : null}
            {!isLoading && events.length > 0 ? <RiskEventList events={events} /> : null}
          </section>
        </section>
      </div>
    </main>
  );
}

function RiskEventList({ events }: { events: RiskEvent[] }) {
  return (
    <ul className="divide-y">
      {events.map((event) => {
        const safeUrl = getSafeExternalUrl(event.source_url);
        return (
          <li className="p-4 sm:p-6" key={event.id}>
            <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-sm font-semibold text-foreground">
                    {event.symbol} · {event.event_type}
                  </h3>
                  <RiskBadge level={event.risk_level} />
                </div>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">{event.summary}</p>
              </div>
              <time className="shrink-0 text-xs text-muted-foreground">
                {formatDateTime(event.published_at)}
              </time>
            </div>
            {safeUrl ? (
              <a
                className="mt-3 block text-sm text-primary underline-offset-4 hover:underline"
                href={safeUrl}
                rel="noopener noreferrer"
                target="_blank"
              >
                {event.source_title}
              </a>
            ) : (
              <p className="mt-3 text-sm text-muted-foreground">{event.source_title}</p>
            )}
            <p className="mt-2 text-xs text-muted-foreground">
              来源：{event.source} · {event.source_type === "news" ? "新闻" : "公告"}
            </p>
          </li>
        );
      })}
    </ul>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex items-center justify-between rounded-md border bg-background px-3 py-2">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="font-semibold text-foreground">{value}</dd>
    </div>
  );
}

function EmptyState() {
  return (
    <div className="flex min-h-[360px] items-center justify-center p-6 text-center">
      <div>
        <h3 className="text-base font-semibold text-foreground">暂未发现风险线索</h3>
        <p className="mt-2 max-w-sm text-sm leading-6 text-muted-foreground">
          添加自选股后，系统会基于新闻和公告标题、摘要识别风险事件。
        </p>
      </div>
    </div>
  );
}

function LoadingState() {
  return (
    <div aria-live="polite" className="p-6 text-sm text-muted-foreground" role="status">
      正在加载风险事件...
    </div>
  );
}

function countByLevel(events: RiskEvent[]): Record<RiskLevel, number> {
  return events.reduce<Record<RiskLevel, number>>(
    (counts, event) => {
      counts[event.risk_level] += 1;
      return counts;
    },
    { high: 0, low: 0, medium: 0 }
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
