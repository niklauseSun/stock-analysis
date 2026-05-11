import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { Card, Screen } from "@/components/Layout";
import { colors, disclaimerText } from "@/theme";

const RISK_OPTIONS = [
  { label: "稳健", value: "conservative" },
  { label: "平衡", value: "balanced" },
  { label: "积极", value: "aggressive" }
] as const;

type RiskValue = (typeof RISK_OPTIONS)[number]["value"];

export function SettingsScreen() {
  const [riskPreference, setRiskPreference] = useState<RiskValue>("balanced");

  return (
    <Screen
      subtitle="移动端第一版仅保存本地展示状态，后续可接入用户画像 API。"
      title="设置"
    >
      <Card title="风险偏好">
        <Text style={styles.helper}>
          风险偏好只影响后续研究展示侧重点，不会生成任何交易动作建议。
        </Text>
        <View style={styles.segmented}>
          {RISK_OPTIONS.map((option) => {
            const selected = riskPreference === option.value;
            return (
              <Pressable
                accessibilityRole="button"
                key={option.value}
                onPress={() => setRiskPreference(option.value)}
                style={[styles.segment, selected ? styles.segmentSelected : null]}
              >
                <Text style={[styles.segmentText, selected ? styles.segmentTextSelected : null]}>
                  {option.label}
                </Text>
              </Pressable>
            );
          })}
        </View>
      </Card>

      <Card title="免责声明">
        <Text style={styles.disclaimer}>{disclaimerText}</Text>
        <Text style={styles.disclaimer}>
          本移动端不接入券商账户，不提供下单、自动交易、收益预测或确定性价格判断功能。
        </Text>
      </Card>
    </Screen>
  );
}

const styles = StyleSheet.create({
  disclaimer: {
    color: colors.muted,
    fontSize: 13,
    lineHeight: 20
  },
  helper: {
    color: colors.muted,
    fontSize: 13,
    lineHeight: 20
  },
  segment: {
    alignItems: "center",
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    flex: 1,
    minHeight: 42,
    justifyContent: "center"
  },
  segmentSelected: {
    backgroundColor: colors.primarySoft,
    borderColor: colors.primary
  },
  segmentText: {
    color: colors.muted,
    fontSize: 14,
    fontWeight: "700"
  },
  segmentTextSelected: {
    color: colors.primary
  },
  segmented: {
    flexDirection: "row",
    gap: 8
  }
});
