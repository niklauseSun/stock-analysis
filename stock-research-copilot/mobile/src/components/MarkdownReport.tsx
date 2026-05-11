import Markdown from "react-native-markdown-display";

import { colors } from "@/theme";
import { openSafeExternalUrl } from "@/utils/safeUrl";

export function MarkdownReport({ content }: { content: string }) {
  return (
    <Markdown
      onLinkPress={(url) => {
        void openSafeExternalUrl(url);
        return false;
      }}
      rules={{
        image: () => null
      }}
      style={{
        body: {
          color: colors.text,
          fontSize: 14,
          lineHeight: 22
        },
        bullet_list: {
          marginBottom: 8
        },
        heading2: {
          color: colors.text,
          fontSize: 17,
          fontWeight: "800",
          lineHeight: 24,
          marginBottom: 8,
          marginTop: 12
        },
        hr: {
          backgroundColor: colors.border
        },
        list_item: {
          marginBottom: 4
        },
        paragraph: {
          marginBottom: 8
        },
        strong: {
          fontWeight: "800"
        }
      }}
    >
      {content}
    </Markdown>
  );
}
