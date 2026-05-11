"use client";

import type { FormEvent, ReactNode } from "react";
import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Plus, RefreshCw, Trash2 } from "lucide-react";

import { ErrorMessage } from "@/components/stock/ErrorMessage";
import { Button } from "@/components/ui/button";
import {
  addWatchlistItem,
  deleteWatchlistItem,
  getFriendlyWatchlistErrorMessage,
  listWatchlist
} from "@/services/watchlistApi";
import {
  getFriendlyRiskErrorMessage,
  listWatchlistRiskEvents
} from "@/services/riskApi";
import type { RiskEvent, RiskLevel, WatchlistItem } from "@/types/stock";

const DEFAULT_GROUP_NAME = "默认";

export function WatchlistPageClient() {
  const [items, setItems] = useState<WatchlistItem[]>([]);
  const [symbol, setSymbol] = useState("");
  const [groupName, setGroupName] = useState(DEFAULT_GROUP_NAME);
  const [note, setNote] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [riskErrorMessage, setRiskErrorMessage] = useState<string | null>(null);
  const [riskEvents, setRiskEvents] = useState<RiskEvent[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [deletingSymbol, setDeletingSymbol] = useState<string | null>(null);

  const groupedItems = useMemo(() => groupWatchlistItems(items), [items]);
  const riskEventsBySymbol = useMemo(() => groupRiskEventsBySymbol(riskEvents), [riskEvents]);

  const loadRiskEvents = useCallback(async () => {
    try {
      setRiskEvents(await listWatchlistRiskEvents());
      setRiskErrorMessage(null);
    } catch (error) {
      setRiskEvents([]);
      setRiskErrorMessage(getFriendlyRiskErrorMessage(error));
    }
  }, []);

  const loadWatchlist = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);
    setRiskErrorMessage(null);

    try {
      const nextItems = await listWatchlist();
      setItems(nextItems);
      await loadRiskEvents();
    } catch (error) {
      setErrorMessage(getFriendlyWatchlistErrorMessage(error));
    } finally {
      setIsLoading(false);
    }
  }, [loadRiskEvents]);

  useEffect(() => {
    void loadWatchlist();
  }, [loadWatchlist]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const normalizedSymbol = symbol.trim();
    if (!normalizedSymbol) {
      setErrorMessage("请输入股票名称或代码。");
      return;
    }

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      const item = await addWatchlistItem({
        symbol: normalizedSymbol,
        group_name: groupName.trim() || DEFAULT_GROUP_NAME,
        note: note.trim() || undefined
      });
      setItems((currentItems) => [item, ...currentItems]);
      setSymbol("");
      setNote("");
      void loadRiskEvents();
    } catch (error) {
      setErrorMessage(getFriendlyWatchlistErrorMessage(error));
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleDelete(item: WatchlistItem) {
    const confirmed = window.confirm(`确认从自选股删除 ${item.stock.name}（${item.symbol}）吗？`);
    if (!confirmed) {
      return;
    }

    setDeletingSymbol(item.symbol);
    setErrorMessage(null);

    try {
      await deleteWatchlistItem(item.symbol);
      setItems((currentItems) =>
        currentItems.filter((currentItem) => currentItem.symbol !== item.symbol)
      );
      setRiskEvents((currentEvents) =>
        currentEvents.filter((currentEvent) => currentEvent.symbol !== item.symbol)
      );
    } catch (error) {
      setErrorMessage(getFriendlyWatchlistErrorMessage(error));
    } finally {
      setDeletingSymbol(null);
    }
  }

  return (
    <main className="min-h-screen bg-background">
      <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col px-4 py-4 sm:px-6 lg:px-8">
        <header className="flex flex-col gap-3 border-b py-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-medium text-muted-foreground">
              Stock Research Copilot / 股研 Copilot
            </p>
            <h1 className="mt-1 text-2xl font-semibold text-foreground">自选股</h1>
            <p className="mt-2 text-sm leading-6 text-muted-foreground">
              跟踪关注股票的基础行情、分组备注和公开信息风险线索。
            </p>
          </div>
          <div className="flex gap-2">
            <Button asChild variant="outline">
              <Link href="/">返回工作台</Link>
            </Button>
            <Button asChild variant="outline">
              <Link href="/daily-report">日报</Link>
            </Button>
            <Button asChild variant="outline">
              <Link href="/risks">风险</Link>
            </Button>
            <Button disabled={isLoading} onClick={loadWatchlist} type="button" variant="outline">
              <RefreshCw aria-hidden="true" className="mr-2 h-4 w-4" />
              刷新
            </Button>
          </div>
        </header>

        <section className="grid flex-1 gap-4 py-4 lg:grid-cols-[360px_minmax(0,1fr)]">
          <aside className="h-fit rounded-lg border bg-card p-4">
            <h2 className="text-base font-semibold text-foreground">添加自选股</h2>
            <form className="mt-4 space-y-4" onSubmit={handleSubmit}>
              <label className="block text-sm font-medium text-foreground">
                股票名称或代码
                <input
                  className="mt-2 h-10 w-full rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  disabled={isSubmitting}
                  onChange={(event) => setSymbol(event.target.value)}
                  placeholder="比亚迪 / 002594 / NVDA"
                  value={symbol}
                />
              </label>
              <label className="block text-sm font-medium text-foreground">
                分组
                <input
                  className="mt-2 h-10 w-full rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  disabled={isSubmitting}
                  onChange={(event) => setGroupName(event.target.value)}
                  value={groupName}
                />
              </label>
              <label className="block text-sm font-medium text-foreground">
                备注
                <textarea
                  className="mt-2 min-h-20 w-full resize-none rounded-md border bg-background px-3 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  disabled={isSubmitting}
                  onChange={(event) => setNote(event.target.value)}
                  placeholder="可选，例如：关注财报和销量"
                  value={note}
                />
              </label>
              <Button className="w-full" disabled={isSubmitting} type="submit">
                <Plus aria-hidden="true" className="mr-2 h-4 w-4" />
                添加自选股
              </Button>
            </form>
            <p className="mt-4 text-xs leading-5 text-muted-foreground">
              当前使用 mock user_id 保存自选股，后续接入登录系统后会切换为真实用户。
            </p>
          </aside>

          <section className="min-w-0 rounded-lg border bg-card">
            <div className="flex items-center justify-between gap-3 border-b px-4 py-4 sm:px-6">
              <div>
                <h2 className="text-base font-semibold text-foreground">自选股列表</h2>
                <p className="mt-1 text-sm text-muted-foreground">
                  共 {items.length} 只股票
                </p>
              </div>
            </div>

            {errorMessage ? <ErrorMessage message={errorMessage} /> : null}
            {riskErrorMessage ? <ErrorMessage message={riskErrorMessage} /> : null}
            {isLoading ? <LoadingState /> : null}
            {!isLoading && items.length === 0 ? <EmptyState /> : null}
            {!isLoading && items.length > 0 ? (
              <div className="divide-y">
                {groupedItems.map(([group, groupItems]) => (
                  <section key={group}>
                    <div className="bg-muted/50 px-4 py-2 text-xs font-semibold text-muted-foreground sm:px-6">
                      {group}
                    </div>
                    <WatchlistTable
                      deletingSymbol={deletingSymbol}
                      items={groupItems}
                      onDelete={handleDelete}
                      riskEventsBySymbol={riskEventsBySymbol}
                    />
                  </section>
                ))}
              </div>
            ) : null}
          </section>
        </section>
      </div>
    </main>
  );
}

type WatchlistTableProps = {
  deletingSymbol: string | null;
  items: WatchlistItem[];
  onDelete: (item: WatchlistItem) => void;
  riskEventsBySymbol: Map<string, RiskEvent[]>;
};

function WatchlistTable({
  deletingSymbol,
  items,
  onDelete,
  riskEventsBySymbol
}: WatchlistTableProps) {
  return (
    <>
      <div className="hidden overflow-x-auto md:block">
        <table className="w-full min-w-[760px] text-left text-sm">
          <thead className="border-b text-xs text-muted-foreground">
            <tr>
              <th className="px-4 py-3 font-medium sm:px-6">股票</th>
              <th className="px-4 py-3 font-medium">当前价格</th>
              <th className="px-4 py-3 font-medium">涨跌幅</th>
              <th className="px-4 py-3 font-medium">行业</th>
              <th className="px-4 py-3 font-medium">风险标签</th>
              <th className="px-4 py-3 font-medium">备注</th>
              <th className="px-4 py-3 text-right font-medium sm:px-6">操作</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {items.map((item) => (
              <tr key={item.id}>
                <td className="px-4 py-4 sm:px-6">
                  <div className="font-medium text-foreground">{item.stock.name}</div>
                  <div className="mt-1 text-xs text-muted-foreground">{item.symbol}</div>
                </td>
                <td className="px-4 py-4 font-medium text-foreground">
                  {formatPrice(item.market_data.price, item.stock.currency)}
                </td>
                <td className="px-4 py-4">
                  <ChangePercent value={item.market_data.change_percent} />
                </td>
                <td className="px-4 py-4 text-muted-foreground">{item.market_data.industry}</td>
                <td className="px-4 py-4">
                  <RiskTag events={riskEventsBySymbol.get(item.symbol) ?? []} />
                </td>
                <td className="max-w-44 px-4 py-4 text-muted-foreground">
                  <span className="line-clamp-2">{item.note || "暂无备注"}</span>
                </td>
                <td className="px-4 py-4 text-right sm:px-6">
                  <Button
                    aria-label={`删除 ${item.stock.name}`}
                    disabled={deletingSymbol === item.symbol}
                    onClick={() => onDelete(item)}
                    size="sm"
                    type="button"
                    variant="ghost"
                  >
                    <Trash2 aria-hidden="true" className="h-4 w-4" />
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <ul className="divide-y md:hidden">
        {items.map((item) => (
          <li className="p-4" key={item.id}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="font-medium text-foreground">{item.stock.name}</h3>
                <p className="mt-1 text-xs text-muted-foreground">{item.symbol}</p>
              </div>
              <Button
                aria-label={`删除 ${item.stock.name}`}
                disabled={deletingSymbol === item.symbol}
                onClick={() => onDelete(item)}
                size="sm"
                type="button"
                variant="ghost"
              >
                <Trash2 aria-hidden="true" className="h-4 w-4" />
              </Button>
            </div>
            <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <Metric label="当前价格" value={formatPrice(item.market_data.price, item.stock.currency)} />
              <Metric label="涨跌幅" value={<ChangePercent value={item.market_data.change_percent} />} />
              <Metric label="行业" value={item.market_data.industry} />
              <Metric
                label="风险标签"
                value={<RiskTag events={riskEventsBySymbol.get(item.symbol) ?? []} />}
              />
            </dl>
            {item.note ? (
              <p className="mt-3 text-sm leading-6 text-muted-foreground">{item.note}</p>
            ) : null}
          </li>
        ))}
      </ul>
    </>
  );
}

function Metric({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div>
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="mt-1 font-medium text-foreground">{value}</dd>
    </div>
  );
}

function ChangePercent({ value }: { value: number }) {
  const isPositive = value > 0;
  const isNegative = value < 0;
  const className = isPositive
    ? "text-red-600"
    : isNegative
      ? "text-emerald-600"
      : "text-muted-foreground";

  return <span className={className}>{formatPercent(value)}</span>;
}

function RiskTag({ events }: { events: RiskEvent[] }) {
  if (events.length === 0) {
    return (
      <span className="rounded-md border bg-background px-2 py-1 text-xs text-muted-foreground">
        暂未发现风险线索
      </span>
    );
  }

  const highestLevel = getHighestRiskLevel(events);
  const className =
    highestLevel === "high"
      ? "border-red-200 bg-red-50 text-red-700"
      : highestLevel === "medium"
        ? "border-amber-200 bg-amber-50 text-amber-700"
        : "border-emerald-200 bg-emerald-50 text-emerald-700";
  const label = highestLevel === "high" ? "高" : highestLevel === "medium" ? "中" : "低";

  return (
    <span className={`rounded-md border px-2 py-1 text-xs font-medium ${className}`}>
      {label}风险线索 {events.length}
    </span>
  );
}

function EmptyState() {
  return (
    <div className="flex min-h-[360px] items-center justify-center p-6 text-center">
      <div>
        <h3 className="text-base font-semibold text-foreground">暂无自选股</h3>
        <p className="mt-2 max-w-sm text-sm leading-6 text-muted-foreground">
          添加股票后，这里会展示名称、代码、基础行情、行业和风险标签占位。
        </p>
      </div>
    </div>
  );
}

function LoadingState() {
  return (
    <div
      aria-live="polite"
      className="p-6 text-sm text-muted-foreground"
      role="status"
    >
      正在加载自选股...
    </div>
  );
}

function groupWatchlistItems(items: WatchlistItem[]) {
  const groups = new Map<string, WatchlistItem[]>();
  for (const item of items) {
    const group = item.group_name || DEFAULT_GROUP_NAME;
    groups.set(group, [...(groups.get(group) ?? []), item]);
  }
  return Array.from(groups.entries());
}

function groupRiskEventsBySymbol(events: RiskEvent[]) {
  const groups = new Map<string, RiskEvent[]>();
  for (const event of events) {
    groups.set(event.symbol, [...(groups.get(event.symbol) ?? []), event]);
  }
  return groups;
}

function getHighestRiskLevel(events: RiskEvent[]): RiskLevel {
  if (events.some((event) => event.risk_level === "high")) {
    return "high";
  }
  if (events.some((event) => event.risk_level === "medium")) {
    return "medium";
  }
  return "low";
}

function formatPrice(value: number, currency: string) {
  return `${new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 2,
    minimumFractionDigits: 0
  }).format(value)} ${currency}`;
}

function formatPercent(value: number) {
  const formatted = new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 2,
    minimumFractionDigits: 2,
    signDisplay: "always"
  }).format(value);
  return `${formatted}%`;
}
