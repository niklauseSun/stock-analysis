"use client";

import { useEffect, useMemo, useState } from "react";
import { ShieldAlert } from "lucide-react";

import { getSafeExternalUrl } from "@/lib/safeUrl";
import { getFriendlyRiskErrorMessage, listStockRiskEvents } from "@/services/riskApi";
import type { RiskEvent, RiskLevel } from "@/types/stock";

type RiskRadarProps = {
  symbol: string;
};

export function RiskRadar({ symbol }: RiskRadarProps) {
  const [events, setEvents] = useState<RiskEvent[]>([]);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setErrorMessage(null);

    listStockRiskEvents(symbol)
      .then((nextEvents) => {
        if (isMounted) {
          setEvents(nextEvents);
        }
      })
      .catch((error: unknown) => {
        if (isMounted) {
          setEvents([]);
          setErrorMessage(getFriendlyRiskErrorMessage(error));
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

  const counts = useMemo(() => countByLevel(events), [events]);
  const maxCount = Math.max(1, counts.high, counts.medium, counts.low);

  return (
    <section className="rounded-md border bg-card">
      <div className="flex items-center gap-2 border-b px-4 py-3">
        <ShieldAlert aria-hidden="true" className="h-4 w-4 text-primary" />
        <h2 className="text-sm font-semibold text-foreground">风险雷达</h2>
      </div>

      {isLoading ? (
        <p className="p-4 text-sm text-muted-foreground">正在识别风险线索...</p>
      ) : errorMessage ? (
        <p className="p-4 text-sm leading-6 text-muted-foreground">{errorMessage}</p>
      ) : events.length === 0 ? (
        <p className="p-4 text-sm leading-6 text-muted-foreground">
          暂未基于公开新闻和公告识别到风险线索。
        </p>
      ) : (
        <div className="space-y-4 p-4">
          <div className="grid grid-cols-3 gap-2 text-xs">
            <RiskMeter label="高" level="high" maxCount={maxCount} value={counts.high} />
            <RiskMeter label="中" level="medium" maxCount={maxCount} value={counts.medium} />
            <RiskMeter label="低" level="low" maxCount={maxCount} value={counts.low} />
          </div>
          <ul className="space-y-3">
            {events.slice(0, 4).map((event) => {
              const safeUrl = getSafeExternalUrl(event.source_url);
              return (
                <li className="rounded-md border bg-background p-3" key={event.id}>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-medium text-foreground">
                      {event.event_type}
                    </span>
                    <RiskBadge level={event.risk_level} />
                  </div>
                  <p className="mt-2 text-xs leading-5 text-muted-foreground">
                    {event.summary}
                  </p>
                  {safeUrl ? (
                    <a
                      className="mt-2 block truncate text-xs text-primary underline-offset-4 hover:underline"
                      href={safeUrl}
                      rel="noopener noreferrer"
                      target="_blank"
                    >
                      {event.source_title}
                    </a>
                  ) : (
                    <p className="mt-2 truncate text-xs text-muted-foreground">
                      {event.source_title}
                    </p>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </section>
  );
}

export function RiskBadge({ level }: { level: RiskLevel }) {
  const label = level === "high" ? "高风险线索" : level === "medium" ? "中风险线索" : "低风险线索";
  const className =
    level === "high"
      ? "border-red-200 bg-red-50 text-red-700"
      : level === "medium"
        ? "border-amber-200 bg-amber-50 text-amber-700"
        : "border-emerald-200 bg-emerald-50 text-emerald-700";

  return (
    <span className={`rounded-md border px-2 py-1 text-xs font-medium ${className}`}>
      {label}
    </span>
  );
}

function RiskMeter({
  label,
  level,
  maxCount,
  value
}: {
  label: string;
  level: RiskLevel;
  maxCount: number;
  value: number;
}) {
  const width = `${Math.max(value / maxCount, 0.08) * 100}%`;
  const barClassName =
    level === "high" ? "bg-red-500" : level === "medium" ? "bg-amber-500" : "bg-emerald-500";

  return (
    <div className="rounded-md border bg-background p-2">
      <div className="flex items-center justify-between gap-2">
        <span className="font-medium text-foreground">{label}</span>
        <span className="text-muted-foreground">{value}</span>
      </div>
      <div className="mt-2 h-1.5 rounded-full bg-muted">
        <div className={`h-1.5 rounded-full ${barClassName}`} style={{ width }} />
      </div>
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
