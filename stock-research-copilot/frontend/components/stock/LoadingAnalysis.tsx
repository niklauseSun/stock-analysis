import { CheckCircle2, Loader2 } from "lucide-react";

import { cn } from "@/lib/utils";

export const loadingSteps = [
  "正在解析股票",
  "正在获取行情",
  "正在获取新闻",
  "正在获取公告",
  "正在生成 AI 报告"
] as const;

type LoadingAnalysisProps = {
  activeStep: number;
};

export function LoadingAnalysis({ activeStep }: LoadingAnalysisProps) {
  return (
    <section
      aria-label="分析进度"
      aria-live="polite"
      className="border-b bg-muted/40 px-4 py-4 sm:px-6"
      role="status"
    >
      <div className="grid gap-2 sm:grid-cols-5">
        {loadingSteps.map((step, index) => {
          const isComplete = index < activeStep;
          const isActive = index === activeStep;

          return (
            <div
              className={cn(
                "flex min-h-12 items-center gap-2 rounded-md border bg-background px-3 py-2 text-sm",
                isActive && "border-primary text-primary",
                isComplete && "text-foreground"
              )}
              key={step}
            >
              {isComplete ? (
                <CheckCircle2 aria-hidden="true" className="h-4 w-4 shrink-0 text-primary" />
              ) : (
                <Loader2
                  aria-hidden="true"
                  className={cn(
                    "h-4 w-4 shrink-0 text-muted-foreground",
                    isActive && "animate-spin text-primary"
                  )}
                />
              )}
              <span>{step}</span>
            </div>
          );
        })}
      </div>
    </section>
  );
}
