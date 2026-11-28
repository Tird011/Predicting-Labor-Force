export type Sex = "Male" | "Female";
export type AgeGroup = "15-24" | "25-34" | "35-44" | "45-54" | "55-64" | "65+";

export interface Metrics { MSE: number; RMSE: number; MAE: number; R2: number }

export interface Meta {
  sexes: Sex[];
  age_groups: AgeGroup[];
  first_date: string;
  last_date: string;
  model: string;
  feature_set: string;
  test_metrics: Metrics;
  train_period: [string, string];
  test_period: [string, string];
}

export interface PatternCell {
  sex: Sex;
  age_group: AgeGroup;
  prediction: number;
  actual: number;
  lookup: number | null;
  in_training_data: boolean;
}

export interface PatternRound {
  round_id: number;
  date: string;
  year: number;
  month: number;
  era: string;
  covid_phase: string;
  in_training_data: boolean;
  cells: PatternCell[];
}

export interface Patterns {
  band_half_width: number;
  test_start: string;
  rounds: PatternRound[];
}

export interface EncodedValue { name: string; value: number }

export interface TreeVotes {
  count: number;
  min: number;
  median: number;
  max: number;
  std: number;
  votes: number[];
}

export interface Explanation {
  input: { sex: Sex; age_group: AgeGroup; year: number; month: number };
  features: Record<string, string | number>;
  encoding: EncodedValue[];
  prediction: number;
  band: { low: number; high: number; basis: string };
  actual: number | null;
  lookup: { value: number | null; basis: string };
  in_training_data: boolean;
  trees: TreeVotes | null;
  model: { name: string; feature_set: string; test_metrics: Metrics };
}

export interface SeriesPoint {
  date: string;
  actual: number;
  predicted: number;
  lookup: number | null;
  in_training_data: boolean;
}

export interface Series { sex: Sex; age_group: AgeGroup; points: SeriesPoint[] }

export interface Prediction {
  input: { sex: Sex; age_group: AgeGroup; year: number; month: number };
  features: Record<string, string | number>;
  prediction: number;
  band: { low: number; high: number; basis: string };
  actual: number | null;
  lookup: { value: number | null; basis: string };
  in_training_data: boolean;
  model: { name: string; feature_set: string; test_metrics: Metrics };
}
