"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { BarChart3, FileSearch, type LucideIcon, Newspaper, ShieldCheck } from "lucide-react";

import { StockReportView } from "@/components/StockReportView";
import { ErrorMessage } from "@/components/stock/ErrorMessage";
import { ExampleStockList } from "@/components/stock/ExampleStockList";
import { LoadingAnalysis, loadingSteps } from "@/components/stock/LoadingAnalysis";
import { StockSearchBox } from "@/components/stock/StockSearchBox";
import {
  analyzeStock,
  cacheStockReport,
  getFriendlyApiErrorMessage
} from "@/services/stockApi";
import type { StockAnalysisResponse } from "@/types/stock";

export function StockResearchWorkspace() {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [analysis, setAnalysis] = useState<StockAnalysisResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [activeStep, setActiveStep] = useState(0);

  useEffect(() => {
    if (!isLoading) {
      return;
    }

    setActiveStep(0);
    const interval = window.setInterval(() => {
      setActiveStep((currentStep) => Math.min(currentStep + 1, loadingSteps.length - 1));
    }, 900);

    return () => window.clearInterval(interval);
  }, [isLoading]);

  const canRetry = query.trim().length > 0 && !isLoading;

  async function runAnalysis() {
    const normalizedQuery = query.trim();
    if (!normalizedQuery) {
      setErrorMessage("请输入股票名称或代码。");
      return;
    }

    setIsLoading(true);
    setErrorMessage(null);

    try {
      const nextAnalysis = await analyzeStock({
        query: normalizedQuery,
        report_type: "summary"
      });
      cacheStockReport(nextAnalysis);
      setAnalysis(nextAnalysis);
      router.push(`/report/${nextAnalysis.report_id}`);
    } catch (error) {
      setAnalysis(null);
      setErrorMessage(getFriendlyApiErrorMessage(error));
    } finally {
      setIsLoading(false);
      setActiveStep(loadingSteps.length - 1);
    }
  }

  return (
    <main className="min-h-screen bg-background">
      <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col px-4 py-4 sm:px-6 lg:px-8">
        <header className="border-b bg-background py-4">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <p className="text-sm font-medium text-muted-foreground">
                Stock Research Copilot / 股研 Copilot
              </p>
              <h1 className="mt-2 text-2xl font-semibold text-foreground sm:text-3xl">
                股票研究工作台
              </h1>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
                帮助个人投资者看懂股票，而不是预测涨跌。
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link
                className="inline-flex h-10 items-center rounded-md border px-3 text-sm font-medium text-foreground hover:bg-muted"
                href="/watchlist"
              >
                自选股
              </Link>
              <Link
                className="inline-flex h-10 items-center rounded-md border px-3 text-sm font-medium text-foreground hover:bg-muted"
                href="/daily-report"
              >
                日报
              </Link>
              <Link
                className="inline-flex h-10 items-center rounded-md border px-3 text-sm font-medium text-foreground hover:bg-muted"
                href="/risks"
              >
                风险
              </Link>
              <Link
                className="inline-flex h-10 items-center rounded-md border px-3 text-sm font-medium text-foreground hover:bg-muted"
                href="/settings/profile"
              >
                设置
              </Link>
              <div className="inline-flex w-fit items-center gap-2 rounded-md border px-3 py-2 text-sm text-muted-foreground">
                <ShieldCheck aria-hidden="true" className="h-4 w-4 text-primary" />
                研究辅助，不构成投资建议
              </div>
            </div>
          </div>
        </header>

        <section className="grid flex-1 gap-4 py-4 lg:grid-cols-[minmax(0,420px)_minmax(0,1fr)]">
          <aside className="h-fit overflow-hidden rounded-lg border bg-card">
            <StockSearchBox
              disabled={isLoading}
              onChange={setQuery}
              onSubmit={runAnalysis}
              value={query}
            />
            <ExampleStockList
              disabled={isLoading}
              onSelect={setQuery}
              selectedValue={query}
            />
            {isLoading ? <LoadingAnalysis activeStep={activeStep} /> : null}
            {errorMessage ? (
              <ErrorMessage
                message={errorMessage}
                onRetry={canRetry ? runAnalysis : undefined}
              />
            ) : null}
            <ResearchBoundary />
          </aside>

          <section className={analysis ? "min-w-0" : "min-w-0 rounded-lg border bg-card"}>
            {analysis ? <StockReportView report={analysis} showDetailLink /> : <EmptyReport />}
          </section>
        </section>
      </div>
    </main>
  );
}

function ResearchBoundary() {
  return (
    <section className="px-4 py-4 sm:px-6">
      <h2 className="text-sm font-medium text-foreground">风险提示</h2>
      <p className="mt-2 text-sm leading-6 text-muted-foreground">
        本页面生成内容仅用于投资研究辅助和信息参考，不构成任何投资建议、买卖建议或收益承诺。
      </p>
    </section>
  );
}

function EmptyReport() {
  return (
    <div className="flex min-h-[560px] flex-col">
      <div className="border-b px-4 py-4 sm:px-6">
        <h2 className="text-base font-semibold text-foreground">分析报告</h2>
        <p className="mt-1 text-sm text-muted-foreground">等待生成研究报告。</p>
      </div>
      <div className="grid gap-3 p-4 sm:grid-cols-3 sm:p-6">
        <StatusPanel icon={BarChart3} title="行情" value="Mock Provider" />
        <StatusPanel icon={Newspaper} title="新闻" value="Mock Provider" />
        <StatusPanel icon={FileSearch} title="公告" value="Mock Provider" />
      </div>
      <div className="mx-4 mb-4 flex flex-1 items-center justify-center rounded-md border border-dashed p-6 text-center text-sm leading-6 text-muted-foreground sm:mx-6 sm:mb-6">
        报告会在完成股票解析、行情快照、新闻和公告整理后显示。
      </div>
    </div>
  );
}

type StatusPanelProps = {
  icon: LucideIcon;
  title: string;
  value: string;
};

function StatusPanel({ icon: Icon, title, value }: StatusPanelProps) {
  return (
    <div className="rounded-md border bg-background p-3">
      <div className="flex items-center gap-2 text-xs text-muted-foreground">
        <Icon aria-hidden="true" className="h-4 w-4 text-primary" />
        {title}
      </div>
      <p className="mt-2 text-sm font-semibold text-foreground">{value}</p>
    </div>
  );
}
