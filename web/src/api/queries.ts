import { useQuery } from "@tanstack/react-query";
import { get } from "./client";
import type { AgeGroup, Explanation, Meta, Patterns, Series, Sex } from "./types";

const forever = { staleTime: Infinity, gcTime: Infinity, retry: 1 } as const;

export const useMeta = () => useQuery({ queryKey: ["meta"], queryFn: () => get<Meta>("/meta"), ...forever });

export const usePatterns = () =>
  useQuery({ queryKey: ["patterns"], queryFn: () => get<Patterns>("/patterns"), ...forever });

export const useExplain = (sex: Sex, age: AgeGroup, year: number | undefined, month: number | undefined) =>
  useQuery({
    queryKey: ["explain", sex, age, year, month],
    queryFn: () => get<Explanation>("/explain", { sex, age_group: age, year: year!, month: month! }),
    enabled: year !== undefined && month !== undefined,
    ...forever,
  });

export const useSeries = (sex: Sex, age: AgeGroup) =>
  useQuery({ queryKey: ["series", sex, age], queryFn: () => get<Series>("/series", { sex, age_group: age }), ...forever });
