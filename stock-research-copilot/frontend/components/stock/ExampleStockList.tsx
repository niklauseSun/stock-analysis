import { cn } from "@/lib/utils";

const examples = ["比亚迪", "贵州茅台", "腾讯控股", "英伟达"];

type ExampleStockListProps = {
  selectedValue: string;
  disabled?: boolean;
  onSelect: (value: string) => void;
};

export function ExampleStockList({
  selectedValue,
  disabled = false,
  onSelect
}: ExampleStockListProps) {
  return (
    <section aria-labelledby="example-stocks-title" className="px-4 py-4 sm:px-6">
      <h2 className="text-sm font-medium text-foreground" id="example-stocks-title">
        示例股票
      </h2>
      <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
        {examples.map((example) => {
          const isSelected = selectedValue.trim() === example;

          return (
            <button
              className={cn(
                "h-10 rounded-md border bg-background px-3 text-sm font-medium text-foreground transition hover:border-primary hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50",
                isSelected && "border-primary bg-secondary text-primary"
              )}
              disabled={disabled}
              key={example}
              onClick={() => onSelect(example)}
              type="button"
            >
              {example}
            </button>
          );
        })}
      </div>
    </section>
  );
}
