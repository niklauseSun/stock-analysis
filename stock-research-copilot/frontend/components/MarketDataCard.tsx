import { BarChart3, Building2 } from "lucide-react";

import type { MarketData, Stock } from "@/types/stock";

type StockInfoCardProps = {
  marketData: MarketData;
  stock: Stock;
};

type MarketDataCardProps = {
  data: MarketData;
  currency: string;
};

export function StockInfoCard({ marketData, stock }: StockInfoCardProps) {
  const fields = [
    ["股票名称", stock.name],
    ["股票代码", stock.symbol],
    ["市场", stock.market],
    ["行业", marketData.industry || "暂无行业信息"]
  ];

  return (
    <section className="rounded-md border bg-card p-4">
      <div className="flex items-center gap-2">
        <Building2 aria-hidden="true" className="h-4 w-4 text-primary" />
        <h2 className="text-sm font-semibold text-foreground">股票基础信息</h2>
      </div>
      <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 text-sm">
        {fields.map(([label, value]) => (
          <div key={label}>
            <dt className="text-muted-foreground">{label}</dt>
            <dd className="mt-1 break-words font-medium text-foreground">{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

export function MarketDataCard({ currency, data }: MarketDataCardProps) {
  const fields = [
    ["当前价格", `${formatNumber(data.price)} ${currency}`],
    ["涨跌幅", `${formatNumber(data.change_percent)}%`],
    ["成交量", formatCompactNumber(data.volume)],
    ["成交额", formatCompactNumber(data.turnover)],
    ["PE", formatNumber(data.pe)],
    ["PB", formatNumber(data.pb)]
  ];

  return (
    <section className="rounded-md border bg-card p-4">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <BarChart3 aria-hidden="true" className="h-4 w-4 text-primary" />
          <h2 className="text-sm font-semibold text-foreground">行情卡片</h2>
        </div>
        <span className="text-xs text-muted-foreground">
          {data.source} · {formatDateTime(data.as_of)}
        </span>
      </div>
      <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 text-sm">
        {fields.map(([label, value]) => (
          <div key={label}>
            <dt className="text-muted-foreground">{label}</dt>
            <dd className="mt-1 font-medium text-foreground">{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

function formatNumber(value: number) {
  return new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 2,
    minimumFractionDigits: 0
  }).format(value);
}

function formatCompactNumber(value: number) {
  return new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 2,
    notation: "compact"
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
