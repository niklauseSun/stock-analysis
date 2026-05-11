"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { ErrorMessage } from "@/components/stock/ErrorMessage";
import { StockReportView } from "@/components/StockReportView";
import { Button } from "@/components/ui/button";
import {
  getFriendlyApiErrorMessage,
  getStockReport,
  readCachedStockReport
} from "@/services/stockApi";
import type { StockAnalysisResponse } from "@/types/stock";

type ReportPageClientProps = {
  reportId: string;
};

export function ReportPageClient({ reportId }: ReportPageClientProps) {
  const [report, setReport] = useState<StockAnalysisResponse | null>(() =>
    readCachedStockReport(reportId)
  );
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setErrorMessage(null);

    getStockReport(reportId)
      .then((nextReport) => {
        if (isMounted) {
          setReport(nextReport);
        }
      })
      .catch((error: unknown) => {
        if (isMounted) {
          setReport(null);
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
  }, [reportId]);

  return (
    <main className="min-h-screen bg-background">
      <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col px-4 py-4 sm:px-6 lg:px-8">
        <header className="flex flex-col gap-3 border-b py-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-medium text-muted-foreground">
              Stock Research Copilot / 股研 Copilot
            </p>
            <h1 className="mt-1 text-2xl font-semibold text-foreground">报告详情</h1>
          </div>
          <Button asChild variant="outline">
            <Link href="/">返回工作台</Link>
          </Button>
        </header>

        <section className="py-4">
          {isLoading && !report ? <ReportLoading /> : null}
          {errorMessage ? (
            <ErrorMessage message={errorMessage} />
          ) : null}
          {report ? <StockReportView report={report} /> : null}
        </section>
      </div>
    </main>
  );
}

function ReportLoading() {
  return (
    <div
      aria-live="polite"
      className="rounded-lg border bg-card p-6 text-sm text-muted-foreground"
      role="status"
    >
      正在加载分析报告...
    </div>
  );
}
