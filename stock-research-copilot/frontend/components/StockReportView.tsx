import type { ReactNode } from "react";
import Link from "next/link";

import { AIReport } from "@/components/AIReport";
import { AnnouncementList } from "@/components/AnnouncementList";
import { Disclaimer } from "@/components/Disclaimer";
import { IndustryComparison } from "@/components/IndustryComparison";
import { MarketDataCard, StockInfoCard } from "@/components/MarketDataCard";
import { NewsList } from "@/components/NewsList";
import { RiskRadar } from "@/components/RiskRadar";
import type { StockAnalysisResponse } from "@/types/stock";

type StockReportViewProps = {
  report: StockAnalysisResponse;
  showDetailLink?: boolean;
};

export function StockReportView({ report, showDetailLink = false }: StockReportViewProps) {
  return (
    <article className="min-w-0 rounded-lg border bg-background">
      <header className="border-b bg-card px-4 py-4 sm:px-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="text-sm text-muted-foreground">{report.stock.symbol}</p>
            <h1 className="mt-1 text-xl font-semibold text-foreground sm:text-2xl">
              {report.stock.name} 分析报告
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              生成时间：{formatDateTime(report.created_at)}
            </p>
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            <Badge>{report.stock.market}</Badge>
            <Badge>{report.stock.exchange}</Badge>
            <Badge>风险等级：{report.compliance_result.risk_level}</Badge>
            {showDetailLink ? (
              <Link
                className="inline-flex h-7 items-center rounded-md border bg-background px-2 font-medium text-primary underline-offset-4 hover:underline"
                href={`/report/${report.report_id}`}
              >
                打开详情页
              </Link>
            ) : null}
          </div>
        </div>
      </header>

      <div className="grid gap-4 p-4 lg:grid-cols-[minmax(0,1fr)_minmax(280px,360px)] lg:p-6">
        <div className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            <StockInfoCard marketData={report.market_data} stock={report.stock} />
            <MarketDataCard currency={report.stock.currency} data={report.market_data} />
          </div>
          <IndustryComparison symbol={report.stock.symbol} />
          <AIReport content={report.ai_report.content} />
        </div>

        <aside className="space-y-4">
          <RiskRadar symbol={report.stock.symbol} />
          <NewsList items={report.news} />
          <AnnouncementList items={report.announcements} />
          <Disclaimer complianceResult={report.compliance_result} />
        </aside>
      </div>
    </article>
  );
}

function Badge({ children }: { children: ReactNode }) {
  return (
    <span className="inline-flex h-7 items-center rounded-md border bg-background px-2 font-medium text-muted-foreground">
      {children}
    </span>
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
