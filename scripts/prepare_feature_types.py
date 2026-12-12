
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "data/metadata"

profile = pd.read_csv(METADATA / "data_profile.csv")
exclusion = pd.read_csv(METADATA / "exclusion_table.csv")

# Variables excluded from model inputs
excluded = {"child_id", "flourishing_all4"}
excluded.update(exclusion["column"].dropna())

# Continuous variables
continuous = {
    "HEIGHT": "Height measurement",
    "SC_AGE_YEARS": "Child age in years",
    "A1_AGE": "Age of the first adult",
    "A2_AGE": "Age of the second adult",
    "BIRTHWT_OZ_S": "Birth weight in ounces",
    "BREASTFEDEND_MO_S": "Age at breastfeeding cessation in months"
}

# Federal poverty level variables
for i in range(1, 7):
    continuous[f"FPL_I{i}"] = "Family income as a percentage of the federal poverty level"

# Categorical variables
categorical = {
    "SC_SEX": "Sex category",
    "STRATUM": "Sampling stratum code",
    "FIPSST": "State identification code",
    "FORMTYPE": "Survey form type",
    "TENURE": "Housing tenure category",
    "HHLANGUAGE": "Household language category",
    "BIRTH_MO": "Birth month category",
    "nomObesity6to17_23": "Obesity status category"
}

# Categorical variables identified from the course variable directory
categorical.update({
    "ChHlthSt_23": "Child health status category",
    "WgtConcn_23": "Parental concern about child weight",
    "TeethCond_23": "Dental health status category",
    "BrstEver_23": "Breastfeeding history category",
    "BMI4_23": "Weight status in four categories",
    "BMI3_23": "Weight status in three categories",
    "ToldOverweight_23": "Reported overweight status",
    "LowBWght_23": "Low birth weight indicator",
    "BornPre_23": "Premature birth indicator",
    "Currins_23": "Current health insurance status",
    "instype_23": "Health insurance type",
    "age3_23": "Three child age groups",
    "age5_23": "Five child age groups",
    "sex_23": "Child sex category",
    "race4_23": "Race and ethnicity category",
    "race7_23": "Seven race and ethnicity categories",
    "HHLanguage_23": "Primary household language",
    "famstruct5_23": "Family structure category",
    "AdultEduc_23": "Adult education category",
    "BornUSA_23": "Birth country indicator",
    "Smoking_23": "Household smoking status",
    "SmkInside_23": "Indoor smoking status",
    "EmploymentSt_23": "Caregiver employment status"
})



# Additional quantitative measurements
continuous.update({
    "WEIGHT": "Weight measurement",
    "FWC": "Numerical survey sampling weight",
    "FRSTSOLIDS_MO_S": "Age at introduction of solid foods in months",
    "FRSTSOLIDS_WK_S": "Age at introduction of solid foods in weeks",
    "FRSTSOLIDS_DAY_S": "Age at introduction of solid foods in days",
    "FRSTFORMULA_MO_S": "Age at introduction of formula in months",
    "FRSTFORMULA_WK_S": "Age at introduction of formula in weeks",
    "FRSTFORMULA_DAY_S": "Age at introduction of formula in days",
    "BREASTFEDEND_WK_S": "Age at breastfeeding cessation in weeks",
    "BREASTFEDEND_DAY_S": "Age at breastfeeding cessation in days"
})

# Additional categorical variables
categorical.update({
    "A1_MARITAL": "Marital status of the first adult",
    "A2_MARITAL": "Marital status of the second adult",
    "A1_GRADE": "Education level of the first adult",
    "A2_GRADE": "Education level of the second adult",
    "A1_SEX": "Sex category of the first adult",
    "A2_SEX": "Sex category of the second adult",
    "A1_PHYSHEALTH": "Physical health rating",
    "A2_PHYSHEALTH": "Physical health rating",
    "A1_MENTHEALTH": "Mental health rating",
    "A2_MENTHEALTH": "Mental health rating",
    "BMICLASS": "Body mass index category",
    "DIABETES": "Diabetes status",
    "ALLERGIES": "Allergy status",
    "TOTKIDS_R": "Grouped number of children",
    "SC_RACE_R": "Race category",
    "INSTYPE": "Health insurance type",
    "CURRINS": "Current insurance status",
    "BIRTHWT_L": "Low birth weight indicator",
    "BIRTHWT_VL": "Very low birth weight indicator",
    "SC_CSHCN": "Special health care needs indicator"
})


rows = []

# Classify each variable
for column in profile["column"]:

    if column in excluded:
        continue

    if column in continuous:
        feature_type = "continuous"
        reason = continuous[column]

    elif column in categorical:
        feature_type = "categorical"
        reason = categorical[column]

    else:
        feature_type = ""
        reason = ""

    rows.append({
        "column": column,
        "type": feature_type,
        "reason": reason
    })

# Create the feature types DataFrame
feature_types = pd.DataFrame(rows)

# Save the draft CSV file
output = METADATA / "feature_types_draft.csv"

feature_types.to_csv(
    output,
    index=False,
    encoding="utf-8"
)

# Display classification summary
print("Draft file created successfully.")
print("Total features:", len(feature_types))

print("Continuous:",
      (feature_types["type"] == "continuous").sum())

print("Categorical:",
      (feature_types["type"] == "categorical").sum())

print("Pending review:",
      (feature_types["type"] == "").sum())


# Prepare a list of variables requiring further review
pending = feature_types[
    feature_types["type"] == ""
][["column"]]

pending = pending.merge(
    profile[["column", "dtype_raw", "n_unique_mapped"]],
    on="column",
    how="left"
)

pending = pending.sort_values(
    "n_unique_mapped",
    ascending=False
)

pending.to_csv(
    METADATA / "pending_features.csv",
    index=False,
    encoding="utf-8"
)

print("Pending feature list created.")


from pypdf import PdfReader
import re

# Read the course variable directory
pdf_path = ROOT / "docs/course/Complete Variable Names.pdf"

reader = PdfReader(pdf_path)

pdf_text = ""

for page in reader.pages:
    pdf_text += page.extract_text() + "\n"

# Match pending variables with the course directory
matched = []
unmatched = []

for column in pending["column"]:

    pattern = r"\b" + re.escape(column) + r"\b"

    if re.search(pattern, pdf_text, re.IGNORECASE):
        matched.append(column)
    else:
        unmatched.append(column)

print("Matched with course directory:", len(matched))
print("Not found in course directory:", len(unmatched))

pd.DataFrame({
    "column": matched
}).to_csv(
    METADATA / "matched_features.csv",
    index=False
)

pd.DataFrame({
    "column": unmatched
}).to_csv(
    METADATA / "unmatched_features.csv",
    index=False
)

# Extract text around matched variable names
review_rows = []

for column in matched:

    pattern = r"\b" + re.escape(column) + r"\b"
    match = re.search(pattern, pdf_text, re.IGNORECASE)

    if match:
        start = max(0, match.start() - 100)
        end = min(len(pdf_text), match.end() + 250)

        context = pdf_text[start:end]
        context = " ".join(context.split())

        review_rows.append({
            "column": column,
            "source_context": context,
            "type": "",
            "reason": ""
        })

review = pd.DataFrame(review_rows)

review.to_csv(
    METADATA / "course_feature_review.csv",
    index=False,
    encoding="utf-8"
)

print("Course feature review file created.")
print("Variables extracted:", len(review))

# Read the official NSCH variable list
official_pdf = (
    ROOT / "docs/course/2023-NSCH-Topical-Variable-List.pdf"
)

reader = PdfReader(official_pdf)

official_text = "\n".join(
    page.extract_text() or ""
    for page in reader.pages
)

# Identify official variable headings
pattern = r"^([A-Z][A-Z0-9_]*)\s+-\s+(.+)$"

headings = list(
    re.finditer(pattern, official_text, re.MULTILINE)
)

print("Official PDF pages:", len(reader.pages))
print("Official variable headings:", len(headings))


# Extract official variable definitions
official_variables = {}

for i, match in enumerate(headings):

    column = match.group(1).strip()
    description = match.group(2).strip()

    start = match.end()

    if i + 1 < len(headings):
        end = headings[i + 1].start()
    else:
        end = len(official_text)

    official_variables[column.upper()] = {
        "description": description,
        "context": official_text[start:end].strip()
    }

# Match dataset features with official definitions
official_rows = []

for column in profile["column"]:

    if column in excluded:
        continue

    entry = official_variables.get(column.upper())

    if entry is not None:

        official_rows.append({
            "column": column,
            "description": entry["description"],
            "response_definition": entry["context"],
            "source": "NSCH 2023 Topical Variable List"
        })

# Save official feature definitions
official_review = pd.DataFrame(official_rows)

official_review.to_csv(
    METADATA / "official_feature_review.csv",
    index=False,
    encoding="utf-8"
)

# Display matching summary
print("\n--- Official Source Matching ---")

print("Official definitions:", len(official_variables))

print("Matched dataset features:", len(official_review))

print("Unmatched dataset features:",
      len(feature_types) - len(official_review))

print("Official feature review file created.")


# Quantitative variables identified from official definitions
continuous.update({
    "SESPLANYR": "Age at first special education plan in years",
    "SESPLANMO": "Age at first special education plan in months",
    "K4Q37": "Age at first special services in years",
    "SPCSERVMO": "Age at first special services in months",
    "K11Q43R": "Number of residential moves",
    "HHCOUNT": "Number of people living in the household",
    "FAMCOUNT": "Number of family members",
    "TOTAGE_0_5": "Number of children aged 0 to 5",
    "TOTAGE_6_11": "Number of children aged 6 to 11",
    "TOTAGE_12_17": "Number of children aged 12 to 17",
    "TOTCSHCN": "Number of children with special health care needs",
    "TOTNONSHCN": "Number of children without special health care needs",
    "TOTMALE": "Number of male children",
    "TOTFEMALE": "Number of female children"
})

categorical.update({
    "HOUSE_GEN": "Parental nativity category"
})

# Classify features using official response definitions
for index, row in feature_types.iterrows():

    column = row["column"]

    if row["type"] != "":
        continue

    if column in continuous:
        feature_types.at[index, "type"] = "continuous"
        feature_types.at[index, "reason"] = continuous[column]

    elif column in categorical:
        feature_types.at[index, "type"] = "categorical"
        feature_types.at[index, "reason"] = categorical[column]

    else:
        entry = official_variables.get(column.upper())

        if entry is None:
            continue

        response_codes = re.findall(
            r"^\s*\d+\s*=",
            entry["context"],
            re.MULTILINE
        )

        if len(response_codes) >= 2:

            feature_types.at[index, "type"] = "categorical"

            feature_types.at[index, "reason"] = (
                "Coded response categories: "
                + entry["description"]
            )

# Save updated feature classifications
feature_types.to_csv(
    METADATA / "feature_types_draft.csv",
    index=False,
    encoding="utf-8"
)

# Update remaining features
remaining = feature_types[
    feature_types["type"] == ""
][["column"]]

remaining = remaining.merge(
    profile[["column", "dtype_raw", "n_unique_mapped"]],
    on="column",
    how="left"
)

remaining.to_csv(
    METADATA / "pending_features.csv",
    index=False,
    encoding="utf-8"
)

# Display updated classification results
print("\n--- Updated Classification ---")
print("Total features:", len(feature_types))

print("Continuous:",
      (feature_types["type"] == "continuous").sum())

print("Categorical:",
      (feature_types["type"] == "categorical").sum())

print("Pending review:", len(remaining))


# Derived quantitative feature candidates
derived_continuous = {
    "CondCnt_23": "Number of health conditions",
    "cntdiff": "Number of functional difficulties",
    "ACEct_23": "Number of adverse childhood experiences",
    "ACE6ctHH_23": "Count of household adverse childhood experiences",
    "ACEctComm_23": "Count of community adverse childhood experiences",
    "MedRiskct_23": "Number of medical risk factors",
    "SocRiskct_23": "Number of social risk factors",
    "RelHlthRiskct_23": "Number of relational health risk factors",
    "WCRIdomains_23": "Number of whole child risk domains",
    "flrsh0to5ct": "Count of early childhood flourishing indicators",
    "flrsh6to17ct": "Count of school-age flourishing indicators"
}

# Derived categorical feature candidates
derived_categorical = {
    "hispanic_23": "Hispanic origin category",
    "raceASIA_23": "Race and ethnicity category",
    "PrntNativity_23": "Parental nativity category",
    "hisplang_23": "Language category",
    "povlev4_23": "Four poverty level categories",
    "povSCHIP_23": "Grouped family poverty level",
    "MilitarySt_23": "Military status category",
    "BMI4_6to17_23": "Four weight status categories",
    "BMI3_6to17_23": "Three weight status categories",
    "Cond2more_23": "Indicator of two or more health conditions",
    "Diff2more_23": "Indicator of two or more difficulties",
    "ACE2more_23": "Indicator of two or more adverse experiences",
    "ACE2more6HH_23": "Grouped household adverse experiences",
    "ACE1moreComm_23": "Community adverse experience indicator",
    "RiskCombo_23": "Combination of risk domains",
    "CSHCN_23": "Special health care needs status",
    "CSHCNtype_23": "Special health care needs category",
    "CSHCNComplex_23": "Complexity of special health care needs",
    "CSHCNExpanded_23": "Expanded special health care needs status",
    "CSHCNComplexExp_23": "Expanded complexity category"
}

# Classify derived feature candidates
for index, row in feature_types.iterrows():

    column = row["column"]

    if row["type"] != "":
        continue

    if column in derived_continuous:
        feature_types.at[index, "type"] = "continuous"
        feature_types.at[index, "reason"] = derived_continuous[column]

    elif column in derived_categorical:
        feature_types.at[index, "type"] = "categorical"
        feature_types.at[index, "reason"] = derived_categorical[column]

    elif column.startswith(("npm", "nom", "sm")) and column.endswith("_23"):
        feature_types.at[index, "type"] = "categorical"
        feature_types.at[index, "reason"] = (
            "Derived survey performance or outcome indicator"
        )

# Save updated draft
feature_types.to_csv(
    METADATA / "feature_types_draft.csv",
    index=False,
    encoding="utf-8"
)

# Update pending features
remaining = feature_types[
    feature_types["type"] == ""
][["column"]]

remaining = remaining.merge(
    profile[["column", "dtype_raw", "n_unique_mapped"]],
    on="column",
    how="left"
)

remaining.to_csv(
    METADATA / "pending_features.csv",
    index=False,
    encoding="utf-8"
)

print("\n--- Derived Feature Classification ---")
print("Total features:", len(feature_types))
print("Continuous:", (feature_types["type"] == "continuous").sum())
print("Categorical:", (feature_types["type"] == "categorical").sum())
print("Pending review:", len(remaining))

# Additional categorical feature groups
categorical_groups = {
    "Health condition status": """
        allergies_23 autoimmune_23 asthma_23 blood_23
        palsy_23 CystFib_23 Type2diabetes_23 DownSynd_23
        FASD_23 seizure_23 heart_23 headache_23
        tourette_23 anxiety_23 depress_23 behavior_23
        DevDelay_23 IntDisab_23 speech_23 learning_23
        autism_23 ADHD_23 hearing_23 vision_23
    """,

    "Health condition severity category": """
        AllerSev_23 AsthmSev_23 AutoimmuneSev_23
        BloodSev_23 PalsySev_23 Type2DiabetSev_23
        SeizSev_23 HeartSev_23 HeadSev_23 TouretSev_23
        AnxietSev_23 DepresSev_23 BehavSev_23
        DevDelSev_23 IntDisSev_23 SpeechSev_23
        LearnSev_23 AutismSev_23 ADHDSev_23
    """,

    "Functional difficulty response category": """
        DiffBreath_23 DiffSwall_23 DiffDigest_23
        DiffPain_23 DiffHands_23 DiffCoor_23
        DiffMem_23 DiffWalk_23 DiffDress_23
        DiffErrand_23
    """,

    "Health insurance status or coverage category": """
        CurrIns_23 InsGap_23 InsAdeq_23 insurance_23
        benefits_23 allows_23
    """,

    "Health care access or service indicator": """
        MedCare_23 VideoPhone_23 PrevMed_23
        PrivateTalk_23 DentCare_23 DentCare2_23
        PrevDent_23 MedDentCare_23 MentHCare_23
        SpecCare_23 EyeDoctor_23 EyeExam_23
        RecEyeExam_23 HospitalStay_23
        DevScrnng_23 SpecServ_23 MedHome_23
        PerDrNs_23 UsualSck_23
        ForgoneCare_23 ForgoneMed_23 ForgoneDent_23
        ForgoneVis_23 ForgoneHear_23 ForgoneMH_23
    """,

    "School participation or performance category": """
        SchlEngage_23 grades6to11_23 grades12to17_23
        ReptGrade_23 AftSchAct_23 sports_23 clubs_23
        lessons_23 volunteer_23 workpay_23 mentor_23
    """,

    "Adverse childhood experience indicator": """
        ACEdivorce_23 ACEdeath_23 ACEjail_23
        ACEdomviol_23 ACEneighviol_23 ACEmhealth_23
        ACEdrug_23 ACEdiscrim_23 ACEHealthDiscrim_23
    """,

    "Family or household assistance indicator": """
        WIC_23 CashAss_23 FoodStamp_23 MealFree_23
        EBTCards_23 SSI_23 SSIDisability_23
        HousingInstab_23 EverHomeless_23
    """,

    "Neighborhood condition indicator": """
        NbhdSupp_23 NbhdSafe_23 SchlSafe_23
        SideWlks_23 park_23 RecCentr_23 library_23
        litter_23 housing_23 vandal_23
    """,

    "Parent health status category": """
        MothPhyH_23 FathPhyH_23 MotherMH_23
        FatherMH_23 MotherHSt_23 FatherHSt_23
    """
}

# Create feature-specific classification entries
for reason, columns in categorical_groups.items():
    for column in columns.split():
        categorical[column] = reason

categorical.update({
    "HrsSleep_23": "Adequate sleep indicator",
    "FamResilience_23": "Family resilience category",
    "FoodSit_23": "Food insufficiency category",
    "BedTime_23": "Bedtime regularity category",
    "HomeEvic_23": "Caregiver eviction-related stress category"
})

# Update unclassified features
for index, row in feature_types.iterrows():

    column = row["column"]

    if row["type"] == "" and column in categorical:
        feature_types.at[index, "type"] = "categorical"
        feature_types.at[index, "reason"] = categorical[column]

# Save the updated draft
feature_types.to_csv(
    METADATA / "feature_types_draft.csv",
    index=False,
    encoding="utf-8"
)

# Update the remaining feature list
remaining = feature_types[
    feature_types["type"] == ""
][["column"]]

remaining = remaining.merge(
    profile[["column", "dtype_raw", "n_unique_mapped"]],
    on="column",
    how="left"
)

remaining.to_csv(
    METADATA / "pending_features.csv",
    index=False,
    encoding="utf-8"
)

print("\n--- Grouped Feature Classification ---")
print("Total features:", len(feature_types))
print("Continuous:", (feature_types["type"] == "continuous").sum())
print("Categorical:", (feature_types["type"] == "categorical").sum())
print("Pending review:", len(remaining))