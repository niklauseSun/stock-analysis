export type RootTabParamList = {
  Home: undefined;
  Watchlist: undefined;
  Analyze:
    | {
        initialQuery?: string;
      }
    | undefined;
  DailyReport: undefined;
  Settings: undefined;
};
