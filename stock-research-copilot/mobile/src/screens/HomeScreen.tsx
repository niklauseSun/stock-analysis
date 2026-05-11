import type { BottomTabScreenProps } from "@react-navigation/bottom-tabs";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { Ionicons } from "@expo/vector-icons";

import { Card, Screen } from "@/components/Layout";
import type { RootTabParamList } from "@/navigation/types";
import { colors } from "@/theme";

type Props = BottomTabScreenProps<RootTabParamList, "Home">;

const QUICK_STOCKS = ["比亚迪", "贵州茅台", "腾讯控股", "英伟达"];

export function HomeScreen({ navigation }: Props) {
  return (
    <Screen
      eyebrow="Stock Research Copilot / 股研 Copilot"
      subtitle="帮助个人投资者整理公开信息、理解风险和生成研究摘要。"
      title="研究工作台"
    >
      <Card title="今日市场">
        <Text style={styles.placeholder}>
          市场概览待接入真实指数与宏观数据。当前移动端优先展示自选股、个股分析和日报。
        </Text>
      </Card>

      <View style={styles.entryGrid}>
        <EntryCard
          icon="star-outline"
          label="自选股"
          meta="查看行情与风险标签"
          onPress={() => navigation.navigate("Watchlist")}
        />
        <EntryCard
          icon="search-outline"
          label="股票搜索"
          meta="输入名称或代码生成研究报告"
          onPress={() => navigation.navigate("Analyze")}
        />
        <EntryCard
          icon="chatbubble-ellipses-outline"
          label="AI 快问"
          meta="用问题方式进入分析流程"
          onPress={() => navigation.navigate("Analyze", { initialQuery: "比亚迪 风险" })}
        />
        <EntryCard
          icon="newspaper-outline"
          label="自选股日报"
          meta="查看最近一次日报"
          onPress={() => navigation.navigate("DailyReport")}
        />
      </View>

      <Card title="示例股票">
        <View style={styles.quickList}>
          {QUICK_STOCKS.map((name) => (
            <Pressable
              accessibilityRole="button"
              key={name}
              onPress={() => navigation.navigate("Analyze", { initialQuery: name })}
              style={({ pressed }) => [styles.quickChip, pressed ? styles.pressed : null]}
            >
              <Text style={styles.quickChipText}>{name}</Text>
            </Pressable>
          ))}
        </View>
      </Card>
    </Screen>
  );
}

function EntryCard({
  icon,
  label,
  meta,
  onPress
}: {
  icon: keyof typeof Ionicons.glyphMap;
  label: string;
  meta: string;
  onPress: () => void;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [styles.entryCard, pressed ? styles.pressed : null]}
    >
      <Ionicons color={colors.primary} name={icon} size={22} />
      <Text style={styles.entryLabel}>{label}</Text>
      <Text style={styles.entryMeta}>{meta}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  entryCard: {
    backgroundColor: colors.card,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    flexBasis: "48%",
    gap: 8,
    minHeight: 132,
    padding: 14
  },
  entryGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 12
  },
  entryLabel: {
    color: colors.text,
    fontSize: 16,
    fontWeight: "800"
  },
  entryMeta: {
    color: colors.muted,
    fontSize: 13,
    lineHeight: 18
  },
  placeholder: {
    color: colors.muted,
    fontSize: 14,
    lineHeight: 21
  },
  pressed: {
    opacity: 0.78
  },
  quickChip: {
    backgroundColor: colors.primarySoft,
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 9
  },
  quickChipText: {
    color: colors.primary,
    fontSize: 14,
    fontWeight: "700"
  },
  quickList: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10
  }
});
