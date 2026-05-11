"use client";

import type { FormEvent, ReactNode } from "react";
import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { CalendarDays, FileText, RefreshCw, Sparkles } from "lucide-react";

import { AIReport } from "@/components/AIReport";
import { Disclaimer } from "@/components/Disclaimer";
import { ErrorMessage } from "@/components/stock/ErrorMessage";
import { Button } from "@/components/ui/button";
import {
  generateDailyReport,
  getDailyReportByDate,
  getFriendlyDailyReportErrorMessage,
  getLatestDailyReport,
  isDailyReportNotFoundError,
  isWatchlistEmptyError
} from "@/services/dailyReportApi";
import type { DailyReportResponse } from "@/types/stock";

export function DailyReportPageClient() {
  const [report, setReport] = useState<DailyReportResponse | null>(null);
  const [dateValue, setDateValue] = useState(todayIsoDate());
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [emptyMessage, setEmptyMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);

  const loadLatest = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);
    setEmptyMessage(null);

    try {
      const latestReport = await getLatestDailyReport();
      setReport(latestReport);
      setDateValue(latestReport.report_date);
    } catch (error) {
      setReport(null);
      if (isDailyReportNotFoundError(error)) {
        setEmptyMessage("暂无自选股日报，生成后这里会显示最近一份日报。");
      } else {
        setErrorMessage(getFriendlyDailyReportErrorMessage(error));
      }
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadLatest();
  }, [loadLatest]);

  async function handleGenerate() {
    setIsGenerating(true);
    setErrorMessage(null);
    setEmptyMessage(null);

    try {
      const generatedReport = await generateDailyReport();
      setReport(generatedReport);
      setDateValue(generatedReport.report_date);
    } catch (error) {
      setReport(null);
      if (isWatchlistEmptyError(error)) {
        setEmptyMessage(getFriendlyDailyReportErrorMessage(error));
      } else {
        setErrorMessage(getFriendlyDailyReportErrorMessage(error));
      }
    } finally {
      setIsGenerating(false);
    }
  }

  async function handleDateSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!dateValue) {
      setErrorMessage("请选择日报日期。");
      return;
    }

    setIsLoading(true);
    setErrorMessage(null);
    setEmptyMessage(null);

    try {
      setReport(await getDailyReportByDate(dateValue));
    } catch (error) {
      setReport(null);
      if (isDailyReportNotFoundError(error)) {
        setEmptyMessage("暂无对应日期的自选股日报。");
      } else {
        setErrorMessage(getFriendlyDailyReportErrorMessage(error));
      }
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-background">
      <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col px-4 py-4 sm:px-6 lg:px-8">
        <header className="flex flex-col gap-3 border-b py-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="text-sm font-medium text-muted-foreground">
              Stock Research Copilot / 股研 Copilot
            </p>
            <h1 className="mt-1 text-2xl font-semibold text-foreground">自选股日报</h1>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
              基于当前自选股整理行情、新闻和公告，仅作为每日研究辅助。
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button asChild variant="outline">
              <Link href="/">返回工作台</Link>
            </Button>
            <Button asChild variant="outline">
              <Link href="/watchlist">自选股</Link>
            </Button>
          </div>
        </header>

        <section className="grid flex-1 gap-4 py-4 lg:grid-cols-[360px_minmax(0,1fr)]">
          <aside className="h-fit rounded-lg border bg-card p-4">
            <div className="flex items-center gap-2">
              <FileText aria-hidden="true" className="h-4 w-4 text-primary" />
              <h2 className="text-base font-semibold text-foreground">日报操作</h2>
            </div>
            <div className="mt-4 space-y-3">
              <Button
                className="w-full"
                disabled={isGenerating || isLoading}
                onClick={handleGenerate}
                type="button"
              >
                <Sparkles aria-hidden="true" className="mr-2 h-4 w-4" />
                {isGenerating ? "正在生成日报" : "生成今日日报"}
              </Button>
              <Button
                className="w-full"
                disabled={isLoading}
                onClick={loadLatest}
                type="button"
                variant="outline"
              >
                <RefreshCw aria-hidden="true" className="mr-2 h-4 w-4" />
                加载最新日报
              </Button>
            </div>

            <form className="mt-5 space-y-3 border-t pt-4" onSubmit={handleDateSearch}>
              <label className="block text-sm font-medium text-foreground">
                按日期查询
                <input
                  className="mt-2 h-10 w-full rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  max={todayIsoDate()}
                  onChange={(event) => setDateValue(event.target.value)}
                  type="date"
                  value={dateValue}
                />
              </label>
              <Button className="w-full" disabled={isLoading} type="submit" variant="outline">
                <CalendarDays aria-hidden="true" className="mr-2 h-4 w-4" />
                查询日报
              </Button>
            </form>

            <section className="mt-5 rounded-md border bg-background p-3">
              <h2 className="text-sm font-medium text-foreground">生成范围</h2>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">
                日报会读取当前 mock user_id 的自选股，并整理每只股票的 mock 行情、新闻和公告快照。
              </p>
            </section>
          </aside>

          <section className="min-w-0 space-y-4">
            {errorMessage ? <ErrorMessage message={errorMessage} /> : null}
            {isLoading && !report ? <LoadingState /> : null}
            {!isLoading && !report && emptyMessage ? (
              <EmptyState message={emptyMessage} />
            ) : null}
            {report ? <DailyReportView report={report} /> : null}
          </section>
        </section>
      </div>
    </main>
  );
}

function DailyReportView({ report }: { report: DailyReportResponse }) {
  return (
    <article className="min-w-0 rounded-lg border bg-background">
      <header className="border-b bg-card px-4 py-4 sm:px-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="text-sm text-muted-foreground">日报日期：{report.report_date}</p>
            <h2 className="mt-1 text-xl font-semibold text-foreground">自选股 AI 日报</h2>
            <p className="mt-2 text-sm text-muted-foreground">
              生成时间：{formatDateTime(report.created_at)}
            </p>
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            <Badge>{report.model_name}</Badge>
            <Badge>{report.content.stock_count} 只自选股</Badge>
            <Badge>风险等级：{report.content.compliance_result.risk_level}</Badge>
          </div>
        </div>
      </header>

      <div className="grid gap-4 p-4 lg:grid-cols-[minmax(0,1fr)_minmax(280px,340px)] lg:p-6">
        <div className="space-y-4">
          {report.content.source_warnings.length > 0 ? (
            <section className="rounded-md border bg-card p-4">
              <h3 className="text-sm font-semibold text-foreground">数据提示</h3>
              <ul className="mt-3 list-disc space-y-1 pl-5 text-sm leading-6 text-muted-foreground">
                {report.content.source_warnings.map((warning) => (
                  <li key={warning}>{warning}</li>
                ))}
              </ul>
            </section>
          ) : null}
          <AIReport content={report.content.content} />
        </div>
        <aside className="space-y-4">
          <section className="rounded-md border bg-card p-4">
            <h3 className="text-sm font-semibold text-foreground">章节</h3>
            <ul className="mt-3 space-y-2 text-sm text-muted-foreground">
              {report.content.sections.map((section) => (
                <li key={section}>{section}</li>
              ))}
            </ul>
          </section>
          <Disclaimer complianceResult={report.content.compliance_result} />
        </aside>
      </div>
    </article>
  );
}

function EmptyState({ message }: { message: string }) {
  return (
    <div className="flex min-h-[520px] items-center justify-center rounded-lg border bg-card p-6 text-center">
      <div>
        <h2 className="text-base font-semibold text-foreground">暂无日报内容</h2>
        <p className="mt-2 max-w-sm text-sm leading-6 text-muted-foreground">{message}</p>
        <Button asChild className="mt-4" variant="outline">
          <Link href="/watchlist">管理自选股</Link>
        </Button>
      </div>
    </div>
  );
}

function LoadingState() {
  return (
    <div
      aria-live="polite"
      className="rounded-lg border bg-card p-6 text-sm text-muted-foreground"
      role="status"
    >
      正在读取自选股日报...
    </div>
  );
}

function Badge({ children }: { children: ReactNode }) {
  return (
    <span className="inline-flex h-7 items-center rounded-md border bg-background px-2 font-medium text-muted-foreground">
      {children}
    </span>
  );
}

function todayIsoDate() {
  const today = new Date();
  const year = today.getFullYear();
  const month = String(today.getMonth() + 1).padStart(2, "0");
  const day = String(today.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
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
