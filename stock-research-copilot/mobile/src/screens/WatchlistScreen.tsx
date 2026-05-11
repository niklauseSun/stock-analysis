import { useCallback, useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";

import type { WatchlistItem } from "@stock-research-copilot/shared";

import {
  getFriendlyApiErrorMessage,
  listWatchlist
} from "@/api/client";
import {
  EmptyState,
  ErrorState,
  LoadingState,
  Screen,
  SecondaryButton
} from "@/components/Layout";
import { colors } from "@/theme";

export function WatchlistScreen() {
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [items, setItems] = useState<WatchlistItem[]>([]);

  const load = useCallback(async () => {
    setErrorMessage(null);
    setIsLoading(true);
    try {
      setItems(await listWatchlist());
    } catch (error) {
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
      subtitle="展示自选股基础行情与风险标签。"
      title="自选股"
    >
      {isLoading ? <LoadingState message="正在获取自选股" /> : null}
      {!isLoading && errorMessage ? <ErrorState message={errorMessage} onRetry={load} /> : null}
      {!isLoading && !errorMessage && items.length === 0 ? (
        <EmptyState message="当前 mock 用户还没有自选股。" title="暂无自选股" />
      ) : null}
      {!isLoading && !errorMessage && items.length > 0 ? (
        <View style={styles.list}>
          {items.map((item) => (
            <WatchlistRow item={item} key={item.id} />
          ))}
        </View>
      ) : null}
    </Screen>
  );
}

function WatchlistRow({ item }: { item: WatchlistItem }) {
  const changeTone = item.market_data.change_percent >= 0 ? styles.positive : styles.negative;
  return (
    <View style={styles.row}>
      <View style={styles.rowHeader}>
        <View style={styles.stockText}>
          <Text style={styles.stockName}>{item.stock.name}</Text>
          <Text style={styles.stockMeta}>
            {item.symbol} · {item.market_data.industry}
          </Text>
        </View>
        <View style={styles.priceBlock}>
          <Text style={styles.price}>{item.market_data.price.toFixed(2)}</Text>
          <Text style={[styles.change, changeTone]}>
            {item.market_data.change_percent >= 0 ? "+" : ""}
            {item.market_data.change_percent.toFixed(2)}%
          </Text>
        </View>
      </View>
      <View style={styles.tagRow}>
        <RiskTag label={item.risk_label || "待观察"} />
        <Text style={styles.groupName}>{item.group_name}</Text>
      </View>
    </View>
  );
}

function RiskTag({ label }: { label: string }) {
  return (
    <View style={styles.riskTag}>
      <Text style={styles.riskTagText}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  change: {
    fontSize: 13,
    fontWeight: "800"
  },
  groupName: {
    color: colors.muted,
    fontSize: 12
  },
  list: {
    gap: 12
  },
  negative: {
    color: colors.danger
  },
  positive: {
    color: colors.positive
  },
  price: {
    color: colors.text,
    fontSize: 16,
    fontWeight: "800"
  },
  priceBlock: {
    alignItems: "flex-end",
    gap: 4
  },
  riskTag: {
    backgroundColor: colors.primarySoft,
    borderRadius: 8,
    paddingHorizontal: 9,
    paddingVertical: 5
  },
  riskTagText: {
    color: colors.primary,
    fontSize: 12,
    fontWeight: "700"
  },
  row: {
    backgroundColor: colors.card,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    gap: 12,
    padding: 14
  },
  rowHeader: {
    alignItems: "flex-start",
    flexDirection: "row",
    justifyContent: "space-between"
  },
  stockMeta: {
    color: colors.muted,
    fontSize: 12
  },
  stockName: {
    color: colors.text,
    fontSize: 16,
    fontWeight: "800"
  },
  stockText: {
    flex: 1,
    gap: 4
  },
  tagRow: {
    alignItems: "center",
    flexDirection: "row",
    justifyContent: "space-between"
  }
});
