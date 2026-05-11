"use client";

import type { FormEvent, ReactNode } from "react";
import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Check, RefreshCw, Save, Settings2 } from "lucide-react";

import { ErrorMessage } from "@/components/stock/ErrorMessage";
import { Button } from "@/components/ui/button";
import {
  getFriendlyUserProfileErrorMessage,
  getUserProfile,
  updateUserProfile
} from "@/services/userProfileApi";
import type {
  FocusFactor,
  InvestmentStyle,
  MarketPreference,
  UserProfile,
  UserRiskProfile
} from "@/types/stock";

const MARKET_OPTIONS: Array<{ label: string; value: MarketPreference }> = [
  { label: "全部市场", value: "ALL" },
  { label: "A 股", value: "CN" },
  { label: "港股", value: "HK" },
  { label: "美股", value: "US" }
];

const STYLE_OPTIONS: Array<{ description: string; label: string; value: InvestmentStyle }> = [
  { description: "关注估值、现金流和资产质量", label: "价值", value: "value" },
  { description: "关注营收增速、利润增速和行业空间", label: "成长", value: "growth" },
  { description: "关注分红稳定性和现金流覆盖", label: "分红", value: "dividend" },
  { description: "关注近期新闻、公告和波动", label: "短期跟踪", value: "short_term" },
  { description: "关注长期竞争力和财务质量", label: "长期研究", value: "long_term" }
];

const RISK_OPTIONS: Array<{ description: string; label: string; value: UserRiskProfile }> = [
  { description: "更强调风险、回撤和数据不足", label: "保守", value: "conservative" },
  { description: "平衡呈现机会、风险和数据限制", label: "均衡", value: "balanced" },
  { description: "补充成长弹性，同时提示波动风险", label: "积极", value: "aggressive" }
];

const INDUSTRY_OPTIONS = [
  "新能源车",
  "白酒",
  "半导体",
  "互联网服务",
  "医药",
  "银行",
  "消费电子",
  "光伏",
  "军工",
  "软件服务"
];

const FACTOR_OPTIONS: Array<{ description: string; label: string; value: FocusFactor }> = [
  { description: "收入、利润、现金流和资产负债", label: "财务", value: "financials" },
  { description: "新闻变化和来源可信度", label: "新闻", value: "news" },
  { description: "PE、PB 和可比口径", label: "估值", value: "valuation" },
  { description: "行情表现和量价变化", label: "技术", value: "technical" },
  { description: "监管、产业和宏观政策", label: "政策", value: "policy" },
  { description: "风险事件和不确定性", label: "风险", value: "risk" }
];

const DEFAULT_PROFILE: UserProfile = {
  focus_factors: ["financials", "risk"],
  industries: [],
  investment_style: "long_term",
  market_preference: "ALL",
  risk_profile: "balanced",
  user_id: "mock-user"
};

export function ProfileSettingsPageClient() {
  const [profile, setProfile] = useState<UserProfile>(DEFAULT_PROFILE);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);

  const selectedStyle = useMemo(
    () => STYLE_OPTIONS.find((option) => option.value === profile.investment_style),
    [profile.investment_style]
  );
  const selectedRisk = useMemo(
    () => RISK_OPTIONS.find((option) => option.value === profile.risk_profile),
    [profile.risk_profile]
  );

  const loadProfile = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);
    setSuccessMessage(null);

    try {
      setProfile(await getUserProfile());
    } catch (error) {
      setErrorMessage(getFriendlyUserProfileErrorMessage(error));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadProfile();
  }, [loadProfile]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (profile.focus_factors.length === 0) {
      setErrorMessage("至少选择一个关注因素。");
      return;
    }

    setIsSaving(true);
    setErrorMessage(null);
    setSuccessMessage(null);

    try {
      const nextProfile = await updateUserProfile({
        focus_factors: profile.focus_factors,
        industries: profile.industries,
        investment_style: profile.investment_style,
        market_preference: profile.market_preference,
        risk_profile: profile.risk_profile
      });
      setProfile(nextProfile);
      setSuccessMessage("画像设置已保存，后续研究报告会按这些偏好调整侧重点。");
    } catch (error) {
      setErrorMessage(getFriendlyUserProfileErrorMessage(error));
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <main className="min-h-screen bg-background">
      <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col px-4 py-4 sm:px-6 lg:px-8">
        <header className="flex flex-col gap-3 border-b py-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="text-sm font-medium text-muted-foreground">
              Stock Research Copilot / 股研 Copilot
            </p>
            <h1 className="mt-1 text-2xl font-semibold text-foreground">用户画像设置</h1>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
              设置研究偏好后，报告会调整信息权重，但不会生成买卖建议、仓位建议或收益承诺。
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button asChild variant="outline">
              <Link href="/">返回工作台</Link>
            </Button>
            <Button disabled={isLoading} onClick={loadProfile} type="button" variant="outline">
              <RefreshCw aria-hidden="true" className="mr-2 h-4 w-4" />
              刷新
            </Button>
          </div>
        </header>

        <section className="grid flex-1 gap-4 py-4 lg:grid-cols-[minmax(0,1fr)_320px]">
          <form className="space-y-4" onSubmit={handleSubmit}>
            <section className="rounded-lg border bg-card p-4 sm:p-6">
              <div className="flex items-center gap-2">
                <Settings2 aria-hidden="true" className="h-4 w-4 text-primary" />
                <h2 className="text-base font-semibold text-foreground">基础偏好</h2>
              </div>

              <div className="mt-5 grid gap-4 md:grid-cols-3">
                <Field label="市场偏好">
                  <select
                    className="h-10 w-full rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    disabled={isLoading || isSaving}
                    onChange={(event) =>
                      updateProfile("market_preference", event.target.value as MarketPreference)
                    }
                    value={profile.market_preference}
                  >
                    {MARKET_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </Field>

                <Field label="投资风格">
                  <select
                    className="h-10 w-full rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    disabled={isLoading || isSaving}
                    onChange={(event) =>
                      updateProfile("investment_style", event.target.value as InvestmentStyle)
                    }
                    value={profile.investment_style}
                  >
                    {STYLE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </Field>

                <Field label="风险偏好">
                  <select
                    className="h-10 w-full rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    disabled={isLoading || isSaving}
                    onChange={(event) =>
                      updateProfile("risk_profile", event.target.value as UserRiskProfile)
                    }
                    value={profile.risk_profile}
                  >
                    {RISK_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </Field>
              </div>
            </section>

            <section className="rounded-lg border bg-card p-4 sm:p-6">
              <h2 className="text-base font-semibold text-foreground">关注行业</h2>
              <div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {INDUSTRY_OPTIONS.map((industry) => (
                  <ToggleOption
                    checked={profile.industries.includes(industry)}
                    disabled={isLoading || isSaving}
                    key={industry}
                    label={industry}
                    onChange={() => toggleIndustry(industry)}
                  />
                ))}
              </div>
            </section>

            <section className="rounded-lg border bg-card p-4 sm:p-6">
              <h2 className="text-base font-semibold text-foreground">关注因素</h2>
              <div className="mt-4 grid gap-3 md:grid-cols-2">
                {FACTOR_OPTIONS.map((factor) => (
                  <ToggleOption
                    checked={profile.focus_factors.includes(factor.value)}
                    description={factor.description}
                    disabled={isLoading || isSaving}
                    key={factor.value}
                    label={factor.label}
                    onChange={() => toggleFocusFactor(factor.value)}
                  />
                ))}
              </div>
            </section>

            {errorMessage ? <ErrorMessage message={errorMessage} /> : null}
            {successMessage ? (
              <div className="flex items-start gap-2 rounded-lg border bg-card p-4 text-sm leading-6 text-emerald-700">
                <Check aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" />
                <p>{successMessage}</p>
              </div>
            ) : null}

            <div className="flex justify-end">
              <Button disabled={isLoading || isSaving} type="submit">
                <Save aria-hidden="true" className="mr-2 h-4 w-4" />
                {isSaving ? "保存中..." : "保存画像"}
              </Button>
            </div>
          </form>

          <aside className="h-fit rounded-lg border bg-card p-4 sm:p-6">
            <h2 className="text-base font-semibold text-foreground">报告侧重点</h2>
            <dl className="mt-4 space-y-4 text-sm">
              <div>
                <dt className="text-muted-foreground">当前用户</dt>
                <dd className="mt-1 font-medium text-foreground">{profile.user_id}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">风格说明</dt>
                <dd className="mt-1 leading-6 text-foreground">
                  {selectedStyle?.description ?? "暂无说明"}
                </dd>
              </div>
              <div>
                <dt className="text-muted-foreground">风险问卷结果</dt>
                <dd className="mt-1 leading-6 text-foreground">
                  {selectedRisk?.description ?? "暂无说明"}
                </dd>
              </div>
            </dl>
            <p className="mt-5 text-xs leading-5 text-muted-foreground">
              当前使用 mock user_id 保存画像。画像只影响研究报告的信息侧重点，不会改变合规边界。
            </p>
          </aside>
        </section>
      </div>
    </main>
  );

  function updateProfile<K extends keyof UserProfile>(key: K, value: UserProfile[K]) {
    setProfile((currentProfile) => ({
      ...currentProfile,
      [key]: value
    }));
  }

  function toggleIndustry(industry: string) {
    setProfile((currentProfile) => ({
      ...currentProfile,
      industries: currentProfile.industries.includes(industry)
        ? currentProfile.industries.filter((item) => item !== industry)
        : [...currentProfile.industries, industry]
    }));
  }

  function toggleFocusFactor(factor: FocusFactor) {
    setProfile((currentProfile) => ({
      ...currentProfile,
      focus_factors: currentProfile.focus_factors.includes(factor)
        ? currentProfile.focus_factors.filter((item) => item !== factor)
        : [...currentProfile.focus_factors, factor]
    }));
  }
}

function Field({ children, label }: { children: ReactNode; label: string }) {
  return (
    <label className="block text-sm font-medium text-foreground">
      {label}
      <div className="mt-2">{children}</div>
    </label>
  );
}

function ToggleOption({
  checked,
  description,
  disabled,
  label,
  onChange
}: {
  checked: boolean;
  description?: string;
  disabled?: boolean;
  label: string;
  onChange: () => void;
}) {
  return (
    <label className="flex min-h-12 cursor-pointer items-start gap-3 rounded-md border bg-background p-3 text-sm">
      <input
        checked={checked}
        className="mt-1 h-4 w-4 rounded border"
        disabled={disabled}
        onChange={onChange}
        type="checkbox"
      />
      <span>
        <span className="block font-medium text-foreground">{label}</span>
        {description ? (
          <span className="mt-1 block text-xs leading-5 text-muted-foreground">
            {description}
          </span>
        ) : null}
      </span>
    </label>
  );
}
