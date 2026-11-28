import type { AgeGroup, Sex } from "@/api/types";

export const SEXES: Sex[] = ["Male", "Female"];
export const AGE_GROUPS: AgeGroup[] = ["15-24", "25-34", "35-44", "45-54", "55-64", "65+"];


export const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

export const ageLabel = (age: AgeGroup) => age.replace("-", "–");
export const monthYear = (year: number, month: number) => `${MONTHS[month - 1]} ${year}`;
export const shortMonthYear = (year: number, month: number) => `${MONTHS[month - 1].slice(0, 3)} ${year}`;

export const cellIndex = (sex: Sex, age: AgeGroup) => SEXES.indexOf(sex) * AGE_GROUPS.length + AGE_GROUPS.indexOf(age);
