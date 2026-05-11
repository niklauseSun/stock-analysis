import { Ionicons } from "@expo/vector-icons";
import { NavigationContainer } from "@react-navigation/native";
import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { StatusBar } from "expo-status-bar";
import { SafeAreaProvider } from "react-native-safe-area-context";

import type { RootTabParamList } from "@/navigation/types";
import { AnalysisScreen } from "@/screens/AnalysisScreen";
import { DailyReportScreen } from "@/screens/DailyReportScreen";
import { HomeScreen } from "@/screens/HomeScreen";
import { SettingsScreen } from "@/screens/SettingsScreen";
import { WatchlistScreen } from "@/screens/WatchlistScreen";
import { colors } from "@/theme";

const Tab = createBottomTabNavigator<RootTabParamList>();

export default function App() {
  return (
    <SafeAreaProvider>
      <NavigationContainer>
        <StatusBar style="dark" />
        <Tab.Navigator
          screenOptions={({ route }) => ({
            headerShown: false,
            tabBarActiveTintColor: colors.primary,
            tabBarInactiveTintColor: colors.muted,
            tabBarLabelStyle: { fontSize: 11, fontWeight: "600" },
            tabBarStyle: {
              borderTopColor: colors.border,
              height: 64,
              paddingBottom: 9,
              paddingTop: 7
            },
            tabBarIcon: ({ color, size }) => (
              <Ionicons color={color} name={tabIcon(route.name)} size={size} />
            )
          })}
        >
          <Tab.Screen component={HomeScreen} name="Home" options={{ title: "首页" }} />
          <Tab.Screen component={WatchlistScreen} name="Watchlist" options={{ title: "自选" }} />
          <Tab.Screen component={AnalysisScreen} name="Analyze" options={{ title: "分析" }} />
          <Tab.Screen component={DailyReportScreen} name="DailyReport" options={{ title: "日报" }} />
          <Tab.Screen component={SettingsScreen} name="Settings" options={{ title: "设置" }} />
        </Tab.Navigator>
      </NavigationContainer>
    </SafeAreaProvider>
  );
}

function tabIcon(routeName: keyof RootTabParamList) {
  switch (routeName) {
    case "Home":
      return "grid-outline";
    case "Watchlist":
      return "star-outline";
    case "Analyze":
      return "search-outline";
    case "DailyReport":
      return "newspaper-outline";
    case "Settings":
      return "settings-outline";
    default:
      return "ellipse-outline";
  }
}
