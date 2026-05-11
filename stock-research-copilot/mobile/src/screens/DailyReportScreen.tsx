import { useCallback, useEffect, useState } from "react";
import { StyleSheet, Text } from "react-native";

import type { DailyReportResponse } from "@stock-research-copilot/shared";

import { getFriendlyApiErrorMessage, getLatestDailyReport } from "@/api/client";
import {
  Card,
  EmptyState,
  ErrorState,
  LoadingState,
  Screen,
  SecondaryButton
} from "@/components/Layout";
import { MarkdownReport } from "@/components/MarkdownReport";
import { colors, disclaimerText } from "@/theme";

export function DailyReportScreen() {
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [report, setReport] = useState<DailyReportResponse | null>(null);

  const load = useCallback(async () => {
    setErrorMessage(null);
    setIsLoading(true);
    try {
      setReport(await getLatestDailyReport());
    } catch (error) {
      setReport(null);
      setErrorMessage(getFriendlyApiErrorMessage(error));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <Screen
      rightAction={<SecondaryButton label="刷新" onPress={load} />}
      subtitle="展示最近一次自选股 AI 日报。"
      title="自选股日报"
    >
      {isLoading ? <LoadingState message="正在获取最新日报" /> : null}
      {!isLoading && errorMessage ? <ErrorState message={errorMessage} onRetry={load} /> : null}
      {!isLoading && !errorMessage && !report ? (
        <EmptyState message="暂无日报。请先生成自选股日报。" title="暂无日报" />
      ) : null}
      {report ? (
        <>
          <Card title={`日报日期：${report.report_date}`}>
            <Text style={styles.meta}>
              覆盖自选股：{report.content.stock_count} 只 · 模型：{report.model_name}
            </Text>
            <MarkdownReport content={report.content.content} />
          </Card>
          <Card title="风险提示">
            <Text style={styles.disclaimer}>{disclaimerText}</Text>
          </Card>
        </>
      ) : null}
    </Screen>
  );
}

const styles = StyleSheet.create({
  disclaimer: {
    color: colors.muted,
    fontSize: 13,
    lineHeight: 20
  },
  meta: {
    color: colors.muted,
    fontSize: 13
  }
});
