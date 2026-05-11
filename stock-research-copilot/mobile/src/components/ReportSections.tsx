import { Pressable, StyleSheet, Text, View } from "react-native";

import type {
  Announcement,
  MarketData,
  NewsItem,
  Stock
} from "@stock-research-copilot/shared";

import { Card, MetricRow } from "@/components/Layout";
import { colors } from "@/theme";
import { getSafeExternalUrl, openSafeExternalUrl } from "@/utils/safeUrl";

export function MarketSnapshot({
  data,
  stock
}: {
  data: MarketData;
  stock: Stock;
}) {
  const changeTone = data.change_percent >= 0 ? "positive" : "negative";
  return (
    <Card title={`${stock.name} ${stock.symbol}`}>
      <MetricRow label="当前价格" value={`${data.price.toFixed(2)} ${stock.currency}`} />
      <MetricRow
        label="涨跌幅"
        tone={changeTone}
        value={`${data.change >= 0 ? "+" : ""}${data.change.toFixed(2)} / ${
          data.change_percent >= 0 ? "+" : ""
        }${data.change_percent.toFixed(2)}%`}
      />
      <MetricRow label="成交量" value={formatNumber(data.volume)} />
      <MetricRow label="成交额" value={formatCurrency(data.turnover, stock.currency)} />
      <MetricRow label="PE / PB" value={`${data.pe.toFixed(2)} / ${data.pb.toFixed(2)}`} />
      <Text style={styles.timestamp}>
        来源：{data.source} · 数据时间：{formatDateTime(data.as_of)}
      </Text>
    </Card>
  );
}

export function NewsPreview({ items }: { items: NewsItem[] }) {
  return (
    <Card title="相关新闻">
      {items.length === 0 ? (
        <Text style={styles.emptyText}>暂无新闻数据。</Text>
      ) : (
        items.slice(0, 5).map((item) => (
          <SourceItem
            key={`${item.source}-${item.title}`}
            meta={`${item.source} · ${formatDateTime(item.published_at)}`}
            summary={item.summary}
            title={item.title}
            url={item.url}
          />
        ))
      )}
    </Card>
  );
}

export function AnnouncementPreview({ items }: { items: Announcement[] }) {
  return (
    <Card title="公司公告">
      {items.length === 0 ? (
        <Text style={styles.emptyText}>暂无公告数据。</Text>
      ) : (
        items.slice(0, 5).map((item) => (
          <SourceItem
            key={`${item.published_at}-${item.title}`}
            meta={`${item.source} · ${item.type}${item.is_important ? " · 重要" : ""} · ${formatDateTime(
              item.published_at
            )}`}
            summary={item.summary}
            title={item.title}
            url={item.url}
          />
        ))
      )}
    </Card>
  );
}

function SourceItem({
  meta,
  summary,
  title,
  url
}: {
  meta: string;
  summary: string;
  title: string;
  url: string;
}) {
  const safeUrl = getSafeExternalUrl(url);

  return (
    <Pressable
      accessibilityRole="link"
      disabled={!safeUrl}
      onPress={() => {
        void openSafeExternalUrl(safeUrl);
      }}
      style={({ pressed }) => [
        styles.sourceItem,
        !safeUrl ? styles.disabledSourceItem : null,
        pressed ? styles.pressed : null
      ]}
    >
      <Text style={styles.sourceTitle}>{title}</Text>
      <Text style={styles.sourceMeta}>{meta}</Text>
      <Text numberOfLines={3} style={styles.sourceSummary}>
        {summary}
      </Text>
    </Pressable>
  );
}

function formatCurrency(value: number, currency: string) {
  if (value >= 100_000_000) {
    return `${(value / 100_000_000).toFixed(2)} 亿 ${currency}`;
  }
  if (value >= 10_000) {
    return `${(value / 10_000).toFixed(2)} 万 ${currency}`;
  }
  return `${value.toFixed(0)} ${currency}`;
}

function formatDateTime(value: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    month: "2-digit"
  }).format(new Date(value));
}

function formatNumber(value: number) {
  return new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 0,
    notation: value >= 100_000 ? "compact" : "standard"
  }).format(value);
}

const styles = StyleSheet.create({
  emptyText: {
    color: colors.muted,
    fontSize: 14
  },
  disabledSourceItem: {
    opacity: 0.72
  },
  pressed: {
    opacity: 0.78
  },
  sourceItem: {
    borderBottomColor: colors.border,
    borderBottomWidth: StyleSheet.hairlineWidth,
    gap: 5,
    paddingBottom: 12
  },
  sourceMeta: {
    color: colors.muted,
    fontSize: 12
  },
  sourceSummary: {
    color: colors.muted,
    fontSize: 13,
    lineHeight: 19
  },
  sourceTitle: {
    color: colors.text,
    fontSize: 14,
    fontWeight: "700",
    lineHeight: 20
  },
  timestamp: {
    color: colors.muted,
    fontSize: 12,
    marginTop: 4
  }
});
