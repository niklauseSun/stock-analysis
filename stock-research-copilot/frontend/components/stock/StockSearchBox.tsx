import { FileText, Search } from "lucide-react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

type StockSearchBoxProps = {
  value: string;
  disabled?: boolean;
  onChange: (value: string) => void;
  onSubmit: () => void;
};

export function StockSearchBox({
  value,
  disabled = false,
  onChange,
  onSubmit
}: StockSearchBoxProps) {
  return (
    <form
      aria-label="股票分析"
      className="border-b bg-card px-4 py-4 sm:px-6"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
    >
      <label className="text-sm font-medium text-foreground" htmlFor="stock-query">
        股票代码或名称
      </label>
      <div className="mt-3 flex flex-col gap-3 sm:flex-row">
        <div className="relative min-w-0 flex-1">
          <Search
            aria-hidden="true"
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
          />
          <input
            aria-describedby="stock-query-hint"
            autoComplete="off"
            className={cn(
              "h-11 w-full rounded-md border bg-background pl-9 pr-3 text-base outline-none",
              "transition placeholder:text-muted-foreground focus-visible:ring-2",
              "focus-visible:ring-ring sm:text-sm"
            )}
            disabled={disabled}
            id="stock-query"
            name="query"
            onChange={(event) => onChange(event.target.value)}
            placeholder="比亚迪 / 002594 / NVDA"
            type="search"
            value={value}
          />
        </div>
        <Button className="h-11 gap-2" disabled={disabled} type="submit">
          <FileText aria-hidden="true" className="h-4 w-4" />
          生成分析报告
        </Button>
      </div>
      <p className="sr-only" id="stock-query-hint">
        输入股票名称或代码后生成研究报告。
      </p>
    </form>
  );
}
