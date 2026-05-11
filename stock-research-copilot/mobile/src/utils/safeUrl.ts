import { Linking } from "react-native";

export function getSafeExternalUrl(value: string | null | undefined): string | null {
  if (!value) {
    return null;
  }

  try {
    const url = new URL(value.trim());
    return url.protocol === "http:" || url.protocol === "https:" ? url.toString() : null;
  } catch {
    return null;
  }
}

export async function openSafeExternalUrl(value: string | null | undefined): Promise<void> {
  const safeUrl = getSafeExternalUrl(value);
  if (!safeUrl) {
    return;
  }

  try {
    const supported = await Linking.canOpenURL(safeUrl);
    if (supported) {
      await Linking.openURL(safeUrl);
    }
  } catch {
    // External links are optional metadata; ignore failures instead of surfacing runtime noise.
  }
}
