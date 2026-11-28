export const EVALUATION_SOURCE = "notebooks/project_code.ipynb, Stage 8";

export const TEST_BASELINES = [
  { key: "group", label: "Group average", mse: 27.32, note: "Same value for every date" },
  { key: "previous", label: "Previous round", mse: 6.6, note: "Copy the last survey" },
  { key: "recent", label: "Average of last 3 rounds", mse: 3.44, note: "Simple lookup, no learning" },
  { key: "model", label: "Random forest", mse: 3.23, note: "The model on this page" },
] as const;

export const BACKTEST = [
  { cut: "Apr 2020", model: 16.56, lookup: 8.55 },
  { cut: "Aug 2021", model: 5.75, lookup: 3.92 },
  { cut: "Jun 2022", model: 8.88, lookup: 3.61 },
  { cut: "Apr 2023", model: 9.41, lookup: 9.67 },
  { cut: "Feb 2024", model: 2.89, lookup: 2.72 },
  { cut: "Dec 2024", model: 3.89, lookup: 5.12 },
  { cut: "Oct 2025", model: 2.58, lookup: 2.55 },
] as const;

export const BOOTSTRAP = { difference: 0.22, low: -0.63, high: 1.43 };
export const BACKTEST_MEAN = { model: 7.14, lookup: 5.16 };
