import { AlertTriangle } from "lucide-react";

import { Button } from "@/components/ui/button";

type ErrorMessageProps = {
  message: string;
  onRetry?: () => void;
};

export function ErrorMessage({ message, onRetry }: ErrorMessageProps) {
  return (
    <section
      aria-live="assertive"
      className="border-b border-destructive/30 bg-destructive/5 px-4 py-4 sm:px-6"
      role="alert"
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex gap-3">
          <AlertTriangle
            aria-hidden="true"
            className="mt-0.5 h-5 w-5 shrink-0 text-destructive"
          />
          <div>
            <h2 className="text-sm font-semibold text-foreground">分析请求未完成</h2>
            <p className="mt-1 text-sm leading-6 text-muted-foreground">{message}</p>
          </div>
        </div>
        {onRetry ? (
          <Button className="self-start sm:self-auto" onClick={onRetry} type="button" variant="outline">
            重试
          </Button>
        ) : null}
      </div>
    </section>
  );
}
