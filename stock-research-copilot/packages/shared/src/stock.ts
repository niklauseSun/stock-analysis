export type Stock = {
  symbol: string;
  name: string;
  market: string;
  exchange: string;
  currency: string;
};

export type MarketData = {
  symbol: string;
  price: number;
  change: number;
  change_percent: number;
  open: number;
  high: number;
  low: number;
  volume: number;
  turnover: number;
  market_cap: number;
  pe: number;
  pb: number;
  industry: string;
  source: string;
  as_of: string;
};

export type NewsItem = {
  title: string;
  summary: string;
  source: string;
  published_at: string;
  url: string;
  keywords: string[];
  sentiment: "positive" | "neutral" | "negative";
};

export type Announcement = {
  title: string;
  type: string;
  published_at: string;
  url: string;
  summary: string;
  source: string;
  is_important: boolean;
};

export type ComplianceResult = {
  passed: boolean;
  risk_level: "low" | "medium" | "high";
  matched_terms: string[];
  actions: string[];
};

export type AIReport = {
  content: string;
  format: "markdown";
};

export type StockAnalysisRequest = {
  query: string;
  market?: string;
  report_type?: string;
};

export type StockAnalysisResponse = {
  report_id: string;
  stock: Stock;
  market_data: MarketData;
  news: NewsItem[];
  announcements: Announcement[];
  ai_report: AIReport;
  compliance_result: ComplianceResult;
  created_at: string;
};

export type WatchlistCreateRequest = {
  symbol: string;
  group_name?: string;
  note?: string;
};

export type WatchlistItem = {
  id: string;
  user_id: string;
  symbol: string;
  group_name: string;
  note: string | null;
  created_at: string;
  stock: Stock;
  market_data: MarketData;
  risk_label: string;
};

export type DailyReportContent = {
  content: string;
  format: "markdown";
  sections: string[];
  stock_count: number;
  source_warnings: string[];
  compliance_result: ComplianceResult;
};

export type DailyReportResponse = {
  id: string;
  user_id: string;
  report_date: string;
  content: DailyReportContent;
  model_name: string;
  created_at: string;
};

export type RiskLevel = "low" | "medium" | "high";

export type RiskEvent = {
  id: string;
  symbol: string;
  event_type:
    | "大股东减持"
    | "业绩下滑"
    | "亏损扩大"
    | "商誉减值"
    | "监管处罚"
    | "问询函"
    | "诉讼仲裁"
    | "债务风险"
    | "高管变动"
    | "股权质押"
    | "解禁"
    | "重大重组失败"
    | "行业政策风险";
  risk_level: RiskLevel;
  summary: string;
  source_type: "news" | "announcement";
  source: string;
  source_title: string;
  source_url: string;
  published_at: string;
  matched_keywords: string[];
  created_at: string;
};

export type IndustryComparisonMetrics = {
  market_cap: number | null;
  revenue: number | null;
  net_profit: number | null;
  gross_margin: number | null;
  net_margin: number | null;
  roe: number | null;
  pe: number | null;
  pb: number | null;
  revenue_yoy: number | null;
  net_profit_yoy: number | null;
  return_1m: number | null;
  return_1y: number | null;
};

export type IndustryComparisonItem = {
  stock: Stock;
  industry: string;
  is_target: boolean;
  metrics: IndustryComparisonMetrics;
  data_quality_notes: string[];
  source: string;
};

export type IndustryComparisonResponse = {
  stock: Stock;
  industry: string;
  comparison: IndustryComparisonItem[];
  ai_summary: AIReport;
  compliance_result: ComplianceResult;
  generated_at: string;
};

export type MarketPreference = "CN" | "HK" | "US" | "ALL";
export type InvestmentStyle = "value" | "growth" | "dividend" | "short_term" | "long_term";
export type UserRiskProfile = "conservative" | "balanced" | "aggressive";
export type FocusFactor = "financials" | "news" | "valuation" | "technical" | "policy" | "risk";

export type UserProfile = {
  user_id: string;
  market_preference: MarketPreference;
  industries: string[];
  investment_style: InvestmentStyle;
  risk_profile: UserRiskProfile;
  focus_factors: FocusFactor[];
  created_at?: string | null;
  updated_at?: string | null;
};

export type UserProfileUpdateRequest = {
  market_preference: MarketPreference;
  industries: string[];
  investment_style: InvestmentStyle;
  risk_profile: UserRiskProfile;
  focus_factors: FocusFactor[];
};

export type ApiErrorResponse = {
  error?: {
    code?: string;
    message?: string;
    details?: unknown;
  };
};
