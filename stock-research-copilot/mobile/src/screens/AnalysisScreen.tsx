import type { BottomTabScreenProps } from "@react-navigation/bottom-tabs";
import { useEffect, useState } from "react";
import { StyleSheet, Text, TextInput, View } from "react-native";

import type { StockAnalysisResponse } from "@stock-research-copilot/shared";

import { analyzeStock, getFriendlyApiErrorMessage } from "@/api/client";
import {
  AnnouncementPreview,
  MarketSnapshot,
  NewsPreview
} from "@/components/ReportSections";
import {
  Card,
  ErrorState,
  LoadingState,
  PrimaryButton,
  Screen
} from "@/components/Layout";
import { MarkdownReport } from "@/components/MarkdownReport";
import type { RootTabParamList } from "@/navigation/types";
import { colors, disclaimerText } from "@/theme";

type Props = BottomTabScreenProps<RootTabParamList, "Analyze">;

const LOADING_STEPS = [
  "正在解析股票",
  "正在获取行情",
  "正在获取新闻",
  "正在获取公告",
  "正在生成 AI 报告"
];

export function AnalysisScreen({ route }: Props) {
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [query, setQuery] = useState(route.params?.initialQuery ?? "");
  const [report, setReport] = useState<StockAnalysisResponse | null>(null);

  useEffect(() => {
    if (route.params?.initialQuery) {
      setQuery(route.params.initialQuery);
    }
  }, [route.params?.initialQuery]);

  async function handleAnalyze() {
    const trimmedQuery = query.trim();
    if (!trimmedQuery) {
      setErrorMessage("请输入股票名称或代码。");
      return;
    }

    setErrorMessage(null);
    setIsLoading(true);
    try {
      setReport(
        await analyzeStock({
          query: trimmedQuery,
          report_type: "summary"
        })
      );
    } catch (error) {
      setErrorMessage(getFriendlyApiErrorMessage(error));
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <Screen
      subtitle="输入股票名称或代码，生成基于公开信息的研究摘要。"
      title="个股分析"
    >
      <Card>
        <Text style={styles.inputLabel}>股票名称或代码</Text>
        <TextInput
          autoCapitalize="characters"
          onChangeText={setQuery}
          placeholder="例如：比亚迪 / 002594 / NVDA"
          placeholderTextColor={colors.muted}
          returnKeyType="search"
          style={styles.input}
          value={query}
        />
        <PrimaryButton disabled={isLoading} label="生成研究报告" onPress={handleAnalyze} />
      </Card>

      {isLoading ? (
        <Card title="处理中">
          {LOADING_STEPS.map((step) => (
            <LoadingState key={step} message={step} />
          ))}
        </Card>
      ) : null}

      {errorMessage ? <ErrorState message={errorMessage} /> : null}

      {report ? (
        <View style={styles.reportStack}>
          <MarketSnapshot data={report.market_data} stock={report.stock} />
          <Card title="AI 核心报告">
            <MarkdownReport content={report.ai_report.content} />
          </Card>
          <NewsPreview items={report.news} />
          <AnnouncementPreview items={report.announcements} />
          <Card title="合规与风险提示">
            <Text style={styles.disclaimer}>{disclaimerText}</Text>
            <Text style={styles.disclaimer}>不构成投资建议、买卖建议或收益承诺。</Text>
          </Card>
        </View>
      ) : (
        <Card title="报告预览">
          <Text style={styles.mutedText}>
            尚未生成报告。移动端仅提供研究辅助展示，不提供交易能力。
          </Text>
        </Card>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  disclaimer: {
    color: colors.muted,
    fontSize: 13,
    lineHeight: 20
  },
  input: {
    backgroundColor: "#FFFFFF",
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    color: colors.text,
    fontSize: 16,
    minHeight: 46,
    paddingHorizontal: 12
  },
  inputLabel: {
    color: colors.text,
    fontSize: 14,
    fontWeight: "700"
  },
  mutedText: {
    color: colors.muted,
    fontSize: 14,
    lineHeight: 20
  },
  reportStack: {
    gap: 14
  }
});
