import { ShieldCheck } from "lucide-react";

import type { ComplianceResult } from "@/types/stock";

const DEFAULT_DISCLAIMER =
  "本报告基于公开信息和系统自动分析生成，仅用于投资研究辅助和信息参考，不构成任何投资建议、买卖建议或收益承诺。证券市场存在风险，投资需谨慎。用户应结合自身风险承受能力、投资目标和专业意见独立决策。";

type DisclaimerProps = {
  complianceResult?: ComplianceResult;
  disclaimer?: string;
};

export function Disclaimer({
  complianceResult,
  disclaimer = DEFAULT_DISCLAIMER
}: DisclaimerProps) {
  return (
    <section className="rounded-md border bg-accent p-4 text-accent-foreground">
      <div className="flex items-center gap-2">
        <ShieldCheck aria-hidden="true" className="h-4 w-4" />
        <h2 className="text-sm font-semibold">合规和风险提示</h2>
      </div>
      <p className="mt-3 text-sm font-medium">不构成投资建议</p>
      <p className="mt-2 text-sm leading-6">{disclaimer}</p>
      {complianceResult ? (
        <dl className="mt-4 grid grid-cols-2 gap-3 text-xs">
          <div>
            <dt className="opacity-80">风险等级</dt>
            <dd className="mt-1 font-semibold">{complianceResult.risk_level}</dd>
          </div>
          <div>
            <dt className="opacity-80">合规状态</dt>
            <dd className="mt-1 font-semibold">
              {complianceResult.passed ? "通过" : "已安全改写"}
            </dd>
          </div>
        </dl>
      ) : null}
    </section>
  );
}
