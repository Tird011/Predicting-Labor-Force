import pandas as pd

COLUMNS = ["column", "role", "type", "description", "how_derived"]

MAIN = [
    ("round_id", "ID", "int", "Survey round number: 0 = Apr 2005 ... 131 = Sep 2026", "Rounds sorted by date, annual summary rows removed"),
    ("Date", "ID", "date", "First day of the survey month (YYYY-MM-DD)", "Year and Month of the PSA file"),
    ("Year", "Feature (core)", "int", "Calendar year of the round", "PSA Year column"),
    ("Month", "ID", "text", "Month name of the round", "PSA Month column; use MonthNum for modeling"),
    ("MonthNum", "Feature (core)", "int", "Month 1-12; January rounds are consistently lower", "Month name mapped to its number"),
    ("Quarter", "Feature (core)", "int", "Quarter 1-4", "(MonthNum - 1) // 3 + 1"),
    ("TimeIdx", "Feature (core)", "int", "Months since January 2005 (linear time trend)", "(Year - 2005) * 12 + MonthNum - 1; collinear with round_id, use one"),
    ("Sex", "Feature (core)", "category", "Male or Female", "Column prefix of the PSA wide tables; one-hot encode"),
    ("AgeGroup", "Feature (core)", "category", "15-24, 25-34, 35-44, 45-54, 55-64, 65+", "Column name of the PSA wide tables; one-hot encode"),
    ("Group", "Feature (core, alternative)", "category", "Sex x AgeGroup, 12 levels", "Sex + ' ' + AgeGroup; use instead of Sex and AgeGroup, not with them"),
    ("AgeMid", "Feature (core)", "float", "Midpoint age of the group; 65+ is assumed to be 70", "15-24 = 19.5 ... 55-64 = 59.5, 65+ = 70"),
    ("MethodEra", "Feature (core)", "category", "2005-2015, 2016-2020 or 2021+ survey methodology period", "ILO flags methodology breaks in 2016 and 2021; 2021 is also when rounds became monthly"),
    ("CovidPhase", "Feature (core)", "category", "Pre-COVID (before Mar 2020), COVID shock (Mar 2020 to Dec 2021), Recovery (2022+)", "Our own judgement call; change the cut-offs only if you can justify them"),
    ("LFPR_prev", "Feature (own lag)", "float", "Same group's participation rate in the previous round (%)", "LFPR shifted one round within each Group; blank for round 0"),
    ("LFPR_prev_chg", "Feature (own lag)", "float", "Momentum: previous rate minus the rate two rounds back", "Blank for rounds 0-1"),
    ("Months_since_prev", "Feature (own lag)", "float", "Gap to the previous round in months: 3 (quarterly era) or 1 (monthly era)", "Date difference in months"),
    ("rm3", "Feature (history)", "float", "Average LFPR of the same group over its previous 3 survey rounds (%)", "Rolling mean of earlier rounds only (current round excluded); uses fewer rounds when fewer exist"),
    ("rm6", "Feature (history)", "float", "Average LFPR of the same group over its previous 6 survey rounds (%)", "Same rule with a window of 6"),
    ("rm12", "Feature (history)", "float", "Average LFPR of the same group over its previous 12 survey rounds (%)", "Same rule with a window of 12"),
    ("rm24", "Feature (history)", "float", "Average LFPR of the same group over its previous 24 survey rounds (%)", "Same rule with a window of 24"),
    ("UnempRate_prev", "Feature (conditions)", "float", "Group unemployment rate in the previous round (%)", "100 * Unemployed / LaborForce, shifted one round"),
    ("VisUnderRate_prev", "Feature (conditions)", "float", "Group visible underemployment rate in the previous round (%)", "100 * VisiblyUnderemployed / (LaborForce - Unemployed), shifted; subset of PSA's published underemployment rate"),
    ("Nat_UnempRate_prev", "Feature (conditions)", "float", "National unemployment rate, previous round (%)", "Rates Key Employment Indicators file, shifted"),
    ("Nat_UnderRate_prev", "Feature (conditions)", "float", "National underemployment rate, previous round (%)", "Rates Key Employment Indicators file, shifted"),
    ("Nat_WageShare_prev", "Feature (conditions)", "float", "Wage and salary workers as a share of the employed, previous round (%)", "Class of Worker file, shifted"),
    ("Nat_SelfEmpShare_prev", "Feature (conditions)", "float", "Self-employed without paid employees as a share of the employed, previous round (%)", "Class of Worker file, shifted"),
    ("Nat_UnpaidFamShare_prev", "Feature (conditions)", "float", "Unpaid family workers as a share of the employed, previous round (%)", "Class of Worker file, shifted"),
    ("LFPR", "TARGET", "float", "Labor force participation rate of the sex-age group in this round (%)", "100 * InLaborForce / (InLaborForce + NotInLaborForce)"),
    ("LFPR_Level", "Optional classification target", "category", "Low (<50), Medium (50-79) or High (80+)", "pd.cut on LFPR; drop it when predicting LFPR"),
    ("REF_InLF_k", "Reference only, never a feature", "float", "Persons in the labor force, thousands", "PSA Persons in the Labor Force table; the target is computed from it"),
    ("REF_NotInLF_k", "Reference only, never a feature", "float", "Persons not in the labor force, thousands", "PSA Persons Not in the Labor Force table; the target is computed from it"),
]

OCCUPATION_SHORT = {
    "Managers": "Managers",
    "Professionals": "Professionals",
    "Technicians": "Technicians",
    "Clerical": "Clerical",
    "Service and Sales": "ServiceSales",
    "Skilled Agricultural": "Agriculture",
    "Craft": "Craft",
    "Plant and Machine": "PlantMachine",
    "Elementary": "Elementary",
    "Armed Forces": "ArmedForces",
}


def occupation_entries():
    return [(f"Nat_Occ_{short}_Share_prev", "Feature (occupation mix)", "float",
             f"{full} as a share of the employed, previous round (%)",
             "Major Occupation Group file (April 2016 onward), shifted one round")
            for full, short in OCCUPATION_SHORT.items()]


def main_frame():
    return pd.DataFrame(MAIN, columns=COLUMNS)


def occupation_frame():
    return pd.DataFrame(MAIN + occupation_entries(), columns=COLUMNS)
