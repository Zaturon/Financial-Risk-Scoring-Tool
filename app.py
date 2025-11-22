import math
from typing import Dict, Any, List

import pandas as pd
import streamlit as st


# --------- MODEL LOGIC --------- #

MODEL_FIELDS: List[str] = [
    "NAICS Code",
    "High Credit - Average (USD)",
    "Total Payment Experiences",
    "Highest Credit (USD)",
    "Years with Current Management",
    "D&B Average Days Beyond Terms",
    "Number of Satisfactory Payments",
    "Employees",
    "Number of Negative Payments",
    "Sales (Revenue) (USD)",
    "Return on Assets (%)",
    "ROCE (%)",
    "DnB Failure Score",
    "DnB PAYDEX",
    "DnB Rating",
]


def _is_blank(v: Any) -> bool:
    return v is None or (isinstance(v, str) and v.strip() == "")


def _safe_float(v: Any) -> Any:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if s == "":
        return None
    try:
        return float(s)
    except ValueError:
        return None


def risk_band(score: float) -> Dict[str, str]:
    """
    Map Overall Risk Score (100–0) to emoji + risk label (no colour name).
    100–80: Low Risk
    79–60: Low–Medium Risk
    59–40: Medium Risk
    39–20: Medium–High Risk
    19–0 : High Risk
    """
    if score >= 80:
        return {"emoji": "🟩", "label": "Low Risk"}
    elif score >= 60:
        return {"emoji": "🟩", "label": "Low–Medium Risk"}
    elif score >= 40:
        return {"emoji": "🟨", "label": "Medium Risk"}
    elif score >= 20:
        return {"emoji": "🟧", "label": "Medium–High Risk"}
    else:
        return {"emoji": "🟥", "label": "High Risk"}


def lscore_band(bucket: int) -> Dict[str, str]:
    """
    Map L-Score bucket 1–5 to emoji + risk label using same logic as Overall Risk.
    1 = Low Risk, ..., 5 = High Risk.
    """
    mapping = {
        1: ("🟩", "Low Risk"),
        2: ("🟩", "Low–Medium Risk"),
        3: ("🟨", "Medium Risk"),
        4: ("🟧", "Medium–High Risk"),
        5: ("🟥", "High Risk"),
    }
    emoji, label = mapping.get(bucket, ("⬜", "Unclassified"))
    return {"emoji": emoji, "label": label}


def depth_band(depth_score: float) -> str:
    """
    Map data depth % (0–100) to an emoji.
    >=80: green, >=50: yellow, >=25: orange, else red.
    """
    if depth_score >= 80:
        return "🟩"
    elif depth_score >= 50:
        return "🟨"
    elif depth_score >= 25:
        return "🟧"
    else:
        return "🟥"


def score_company(inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Core scoring function.
    """
    x = {k: _safe_float(inputs.get(k)) for k in MODEL_FIELDS}

    def get(name: str):
        return x.get(name)

    # ----- MAIN NUMERIC FEATURES (rows 3–10) -----

    # NAICS Code (default 334417)
    D3 = 334417 if _is_blank(get("NAICS Code")) else get("NAICS Code")
    F3 = math.log(1 + max(D3, -0.999))
    G3 = 2.110361361365758

    # High Credit - Average (USD) (default 500)
    D4 = 500 if _is_blank(get("High Credit - Average (USD)")) else get("High Credit - Average (USD)")
    F4 = math.log(1 + max(D4, -0.999))
    G4 = 0.001617231065703826

    # Total Payment Experiences (default 2)
    D5 = 2 if _is_blank(get("Total Payment Experiences")) else get("Total Payment Experiences")
    F5 = math.log(1 + max(D5, -0.999))
    G5 = -0.2400917931235346

    # Years with Current Management (default 21)
    D6 = 21 if _is_blank(get("Years with Current Management")) else get("Years with Current Management")
    F6 = math.log(1 + max(D6, -0.999))
    G6 = 0.0921809345412241

    # D&B Average Days Beyond Terms (default 11)
    D7 = 11 if _is_blank(get("D&B Average Days Beyond Terms")) else get("D&B Average Days Beyond Terms")
    F7 = D7
    G7 = 0.01224122197219003

    # Employees (default 15)
    D8 = 15 if _is_blank(get("Employees")) else get("Employees")
    F8 = math.log(1 + max(D8, -0.999))
    G8 = -0.02028656318117785

    # ROA input (%) -> processed as decimal; default 4.5%
    D9_input = 4.5 if _is_blank(get("Return on Assets (%)")) else get("Return on Assets (%)")
    D9 = D9_input / 100.0
    F9 = D9
    G9 = -0.02211571181432605

    # ROCE input (%) -> used as percent; default 3.42%
    D10 = 3.42 if _is_blank(get("ROCE (%)")) else get("ROCE (%)")
    F10 = D10
    G10 = -0.00680856531598224

    H3 = G3 * F3
    H4 = G4 * F4
    H5 = G5 * F5
    H6 = G6 * F6
    H7 = G7 * F7
    H8 = G8 * F8
    H9 = G9 * F9
    H10 = G10 * F10

    # ----- MISSING FLAGS (rows 11–20) -----
    G11 = 1.028504680426576
    G12 = 0.7344545619332375
    G13 = -1.528402562363019
    G14 = -0.5574459476195658
    G15 = -2.306628444837312
    G16 = -0.3701003374146182
    G17 = -0.4587180932969104
    G18 = 1.8808267191246
    G19 = -0.3024319076112628
    G20 = -0.6443768516150058

    F11 = 1 if _is_blank(get("Highest Credit (USD)")) else 0
    F12 = 1 if _is_blank(get("D&B Average Days Beyond Terms")) else 0
    F13 = 1 if _is_blank(get("High Credit - Average (USD)")) else 0
    F14 = 1 if _is_blank(get("Total Payment Experiences")) else 0
    F15 = 1 if _is_blank(get("NAICS Code")) else 0
    F16 = 1 if _is_blank(get("Number of Satisfactory Payments")) else 0
    F17 = 1 if _is_blank(get("Number of Negative Payments")) else 0
    F18 = 1 if _is_blank(get("Years with Current Management")) else 0
    F19 = 1 if _is_blank(get("Employees")) else 0
    F20 = 1 if _is_blank(get("Sales (Revenue) (USD)")) else 0

    H11 = G11 * F11
    H12 = G12 * F12
    H13 = G13 * F13
    H14 = G14 * F14
    H15 = G15 * F15
    H16 = G16 * F16
    H17 = G17 * F17
    H18 = G18 * F18
    H19 = G19 * F19
    H20 = G20 * F20

    # Intercept
    intercept = -27.0355642522623

    # Logit and PD
    logit = (
        H3 + H4 + H5 + H6 + H7 + H8 + H9 + H10 +
        H11 + H12 + H13 + H14 + H15 + H16 + H17 + H18 + H19 + H20 +
        intercept
    )
    pd_val = 1 / (1 + math.exp(-logit))

    # L-Score bucket thresholds
    K4 = 0.09348981216566328
    K6 = 0.2119894820258642
    K8 = 0.2850542834311591
    K10 = 0.5402326427136307

    if pd_val <= K4:
        lscore_bucket = 1
    elif pd_val <= K6:
        lscore_bucket = 2
    elif pd_val <= K8:
        lscore_bucket = 3
    elif pd_val <= K10:
        lscore_bucket = 4
    else:
        lscore_bucket = 5

    # ----- FAILURE SCORE / PAYDEX / RATING COMPONENTS -----
    failure = get("DnB Failure Score")
    paydex = get("DnB PAYDEX")
    rating = get("DnB Rating")

    C22 = "" if _is_blank(failure) else failure
    C23 = "" if _is_blank(paydex) else paydex
    C24 = "" if _is_blank(rating) else rating

    # Failure Score bucket
    if C22 == "":
        F22 = 3
    else:
        if C22 <= 10:
            F22 = 5
        elif C22 <= 25:
            F22 = 4
        elif C22 <= 50:
            F22 = 3
        elif C22 <= 75:
            F22 = 2
        else:
            F22 = 1
    G22 = 0.35
    H22 = F22 * G22

    # PAYDEX bucket
    if C23 == "":
        F23 = 3
    else:
        if C23 < 50:
            F23 = 5
        elif C23 < 70:
            F23 = 4
        elif C23 < 80:
            F23 = 3
        elif C23 <= 90:
            F23 = 2
        else:
            F23 = 1
    G23 = 0.2
    H23 = F23 * G23

    # DnB Rating bucket
    if C24 == "":
        F24 = 3
    else:
        F24 = C24
    G24 = 0.1
    H24 = F24 * G24

    # ----- RELIABILITY & COMPOSITE -----
    missing_flags_count = sum(
        1 for f in [F11, F12, F13, F14, F15, F16, F17, F18, F19, F20] if f == 1
    )

    if missing_flags_count * 0.035 == 1:
        reliability_scalar = 1.8
    else:
        reliability_scalar = min(1 / (1 - (missing_flags_count * 0.035)), 1.8)

    if missing_flags_count >= 8:
        lscore_plus_failure = H22
    else:
        lscore_plus_failure = (lscore_bucket * reliability_scalar) * 0.35 + H22

    composite_raw = H23 + H24 + lscore_plus_failure

    # Overall Risk Score (100–0)
    overall_risk_score = (1 - (composite_raw / 5.0)) * 100.0

    # Overall Risk Rating
    if F22 == 3 and F23 == 3 and F24 == 3 and missing_flags_count >= 8:
        overall_risk_rating = "Request Financials"
    else:
        if composite_raw <= 1.8:
            overall_risk_rating = "Low"
        elif composite_raw <= 2.6:
            overall_risk_rating = "Med-Low"
        elif composite_raw <= 3.4:
            overall_risk_rating = "Medium"
        elif composite_raw <= 4.2:
            overall_risk_rating = "Med-High"
        else:
            overall_risk_rating = "High"

    # Data depth (0–100)
    data_depth_fraction = 1.0 - (missing_flags_count / 10.0)
    data_depth_score = data_depth_fraction * 100.0

    if data_depth_fraction >= 0.8:
        data_availability_label = "Excellent Data Availability – Full Strength"
    elif data_depth_fraction >= 0.5:
        data_availability_label = "Moderate Data Availability – Directional Strength"
    elif data_depth_fraction >= 0.25:
        data_availability_label = "Weak Data Availability – Limited Strength"
    else:
        data_availability_label = "Overridden by Failure Score"

    rb = risk_band(overall_risk_score)
    lb = lscore_band(lscore_bucket)
    depth_emoji = depth_band(data_depth_score)

    return {
        "Logit (Z)": logit,
        "PD (Probability)": pd_val,
        "L-Score Bucket": lscore_bucket,
        "Failure Score Bucket": F22,
        "PAYDEX Bucket": F23,
        "DnB Rating Bucket": F24,
        "Missing Flags Count": missing_flags_count,
        "Reliability Scalar": reliability_scalar,
        "L-Score + Failure Weighed": lscore_plus_failure,
        "Composite Raw Score (0-5)": composite_raw,
        "Overall Risk Score (100-0)": overall_risk_score,
        "Overall Risk Rating": overall_risk_rating,
        "Overall Risk Score Band Emoji": rb["emoji"],
        "Overall Risk Score Band Label": rb["label"],
        "L-Score Band Emoji": lb["emoji"],
        "L-Score Band Label": lb["label"],
        "Data Depth Score (100-0)": data_depth_score,
        "Data Depth Band Emoji": depth_emoji,
        "Data Availability Label": data_availability_label,
        "Processed ROA (decimal)": D9,
        "Processed ROCE (%)": D10,
    }


# --------- STREAMLIT UI --------- #

st.set_page_config(
    page_title="L-Score Composite Risk Tool",
    layout="wide",
)

st.title("L-Score Composite Risk & Data Depth Tool")

st.markdown(
    """
This tool mirrors the **L-Score v2.1.2** Excel scoring engine and is designed for SCM use.

- Use **Single Company** for ad-hoc checks.
- Use **Batch Upload** to score many suppliers at once.
"""
)

tab_single, tab_batch, tab_docs = st.tabs(["Single Company", "Batch Upload", "Variable Guide"])


# --- Single Company tab --- #
with tab_single:
    st.subheader("Single Company Scoring")

    with st.form("single_company_form"):
        col1, col2 = st.columns(2)

        with col1:
            naics = st.text_input(
                "🏭 NAICS Code",
                value="",
                help="Industry classification code identifying the sector the company operates in."
            )
            hc_avg = st.text_input(
                "💳 High Credit - Average (USD)",
                value="",
                help="Typical high credit limit historically extended to this business."
            )
            total_pay = st.text_input(
                "📄 Total Payment Experiences",
                value="",
                help="Number of trade/payment experiences reported on the file."
            )
            highest_credit = st.text_input(
                "💰 Highest Credit (USD)",
                value="",
                help="Highest single credit amount extended to the company."
            )
            years_mgmt = st.text_input(
                "👤 Years with Current Management",
                value="",
                help="Tenure of the current management team in years."
            )
            db_dbt = st.text_input(
                "⏱️ D&B Average Days Beyond Terms",
                value="",
                help="Average number of days payments are made beyond agreed terms."
            )
            sat_pays = st.text_input(
                "✅ Number of Satisfactory Payments",
                value="",
                help="Number of payments reported as satisfactory/on time."
            )
            employees = st.text_input(
                "👥 Employees",
                value="",
                help="Number of employees; proxy for company size."
            )

        with col2:
            neg_pays = st.text_input(
                "⚠️ Number of Negative Payments",
                value="",
                help="Number of payments reported as slow/derogatory."
            )
            sales = st.text_input(
                "📊 Sales (Revenue) (USD)",
                value="",
                help="Annual revenue in US dollars, if available."
            )
            roa = st.text_input(
                "📈 Return on Assets (%)",
                value="",
                help="Return on Assets as a percentage (e.g. 4.5 for 4.5%)."
            )
            roce = st.text_input(
                "📈 ROCE (%)",
                value="",
                help="Return on Capital Employed as a percentage (e.g. 3.42)."
            )
            failure_score = st.text_input(
                "📉 DnB Failure Score",
                value="50",
                help="DnB Failure Score; lower values represent higher risk of failure."
            )
            paydex = st.text_input(
                "📊 DnB PAYDEX",
                value="70",
                help="DnB PAYDEX score; higher values indicate better payment performance."
            )
            dnb_rating = st.text_input(
                "🏦 DnB Rating",
                value="4",
                help="DnB Rating class used as a proxy for size and strength."
            )

        submitted = st.form_submit_button("Calculate")

        if submitted:
            in_dict = {
                "NAICS Code": naics,
                "High Credit - Average (USD)": hc_avg,
                "Total Payment Experiences": total_pay,
                "Highest Credit (USD)": highest_credit,
                "Years with Current Management": years_mgmt,
                "D&B Average Days Beyond Terms": db_dbt,
                "Number of Satisfactory Payments": sat_pays,
                "Employees": employees,
                "Number of Negative Payments": neg_pays,
                "Sales (Revenue) (USD)": sales,
                "Return on Assets (%)": roa,
                "ROCE (%)": roce,
                "DnB Failure Score": failure_score,
                "DnB PAYDEX": paydex,
                "DnB Rating": dnb_rating,
            }

            result = score_company(in_dict)

            st.markdown("---")
            st.subheader("Overall Risk Results")

            # Top metrics: Overall Risk Score & Rating
            top_cols = st.columns(2)

            score_rounded = round(result["Overall Risk Score (100-0)"])
            top_cols[0].metric(
                "Overall Risk Score (100–0)",
                f"{result['Overall Risk Score Band Emoji']} {score_rounded}",
            )

            top_cols[1].metric(
                "Overall Risk Rating",
                result["Overall Risk Rating"],
            )

            # ====== RESULT DESCRIPTIONS ======
            st.markdown("#### Result Descriptions")
            st.markdown(
                """
- **Overall Risk Score (100–0)** – Numeric summary of risk; higher scores indicate *lower* expected risk.
- **Overall Risk Rating** – Risk bucket (Low / Med-Low / Medium / Med-High / High / Request Financials) derived from the composite model.

**Score Bucket Reference (Overall Risk Score):**
- 100–80: Low Risk  
- 79–60: Low–Medium Risk  
- 59–40: Medium Risk  
- 39–20: Medium–High Risk  
- 19–0: High Risk  
"""
            )

            # ====== L-SCORE RISK RATING ======
            st.markdown("#### L-Score Risk Rating")
            st.markdown(
                f"{result['L-Score Band Emoji']} {int(result['L-Score Bucket'])} — {result['L-Score Band Label']}"
            )

            # ====== L-SCORE DATA DEPTH ======
            st.markdown("### L-Score Data Quality / Depth")
            dq_cols = st.columns(2)
            depth_rounded = round(result["Data Depth Score (100-0)"])
            dq_cols[0].metric(
                "L-Score Data Depth Score (100–0)",
                f"{result['Data Depth Band Emoji']} {depth_rounded}% — {result['Data Availability Label']}",
            )
            dq_cols[1].metric(
                "Missing Flags Count",
                int(result["Missing Flags Count"]),
            )

            st.markdown(
                """
**L-Score Bucket Reference:**
- 1: Low Risk  
- 2: Low–Medium Risk  
- 3: Medium Risk  
- 4: Medium–High Risk  
- 5: High Risk  
"""
            )

            # ====== INTERNAL MODEL DETAILS ======
            st.markdown("#### Internal Result Descriptions")
            st.markdown(
                """
- **L-Score Bucket** – Internal logistic model bucket based on estimated probability of distress.
- **Failure Score Bucket / PAYDEX Bucket / DnB Rating Bucket** – DnB inputs translated into 1–5 buckets, then weighted in the composite.
- **Composite Raw Score (0–5)** – Underlying composite score used to derive the Overall Risk Score and Rating.
- **L-Score + Failure Weighed** – Combination of L-Score bucket and Failure Score under the reliability scalar.
- **Reliability Scalar** – Adjustment factor reflecting the amount of missing data in key model drivers.
- **Data Depth Score (100–0)** – Completeness of the dataset driving the L-Score component.
- **Data Availability Label** – Qualitative statement on how strong the underlying data foundation is for interpretation.
- **Logit (Z) & PD (Probability)** – Logistic regression output and implied probability of distress.
"""
            )

            st.markdown("#### Full Detail (Technical JSON)")
            st.json(result)


# --- Batch Upload tab --- #
with tab_batch:
    st.subheader("Batch Upload Scoring")

    st.markdown(
        """
Upload a **CSV** or **Excel (.xlsx)** file with columns named exactly:

- `NAICS Code`
- `High Credit - Average (USD)`
- `Total Payment Experiences`
- `Highest Credit (USD)`
- `Years with Current Management`
- `D&B Average Days Beyond Terms`
- `Number of Satisfactory Payments`
- `Employees`
- `Number of Negative Payments`
- `Sales (Revenue) (USD)`
- `Return on Assets (%)` *(input as percent, e.g. 4.5 for 4.5% ROA)*
- `ROCE (%)` *(input as percent, e.g. 3.42)*
- `DnB Failure Score`
- `DnB PAYDEX`
- `DnB Rating`

Extra columns are allowed and will be preserved.
"""
    )

    uploaded = st.file_uploader(
        "Upload supplier file", type=["csv", "xlsx"], accept_multiple_files=False
    )

    if uploaded is not None:
        try:
            if uploaded.name.lower().endswith(".csv"):
                df_in = pd.read_csv(uploaded)
            else:
                df_in = pd.read_excel(uploaded)

            missing = [c for c in MODEL_FIELDS if c not in df_in.columns]

            if missing:
                st.error(
                    "The following required columns are missing:\n\n"
                    + "\n".join(f"- {m}" for m in missing)
                )
            else:
                st.success(
                    f"File loaded. {len(df_in)} row(s). All required columns present."
                )

                def score_row(row: pd.Series) -> Dict[str, Any]:
                    inp = {field: row.get(field) for field in MODEL_FIELDS}
                    return score_company(inp)

                scored_rows = df_in.apply(
                    lambda r: pd.Series(score_row(r), index=None), axis=1
                )

                scored_prefixed = scored_rows.add_prefix("Model - ")

                df_out = pd.concat([df_in, scored_prefixed], axis=1)

                st.markdown("### Preview of scored data")
                st.dataframe(df_out.head(25))

                csv_bytes = df_out.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "Download full scored file (CSV)",
                    data=csv_bytes,
                    file_name="scored_suppliers.csv",
                    mime="text/csv",
                )
        except Exception as e:
            st.error(f"Error reading or processing file: {e}")


# --- Variable Guide tab --- #
with tab_docs:
    st.subheader("Variable & Output Guide")

    st.markdown(
        """
### Input Variables

- **🏭 NAICS Code** – Industry classification code identifying the sector the company operates in.
- **💳 High Credit - Average (USD)** – Typical high credit limit historically extended to this business.
- **📄 Total Payment Experiences** – Count of trade/payment experiences in the file.
- **💰 Highest Credit (USD)** – Maximum single credit amount extended to the company.
- **👤 Years with Current Management** – Tenure of the current management team, proxy for stability.
- **⏱️ D&B Average Days Beyond Terms** – Average days that payments are late compared to agreed terms.
- **✅ Number of Satisfactory Payments** – Number of payments reported as satisfactory/on time.
- **⚠️ Number of Negative Payments** – Number of payments reported as slow, delinquent, or derogatory.
- **👥 Employees** – Headcount; proxy for company size and operational scale.
- **📊 Sales (Revenue) (USD)** – Annual revenue in USD, used where available as size/profitability context.
- **📈 Return on Assets (%)** – Profitability relative to total assets (entered as percent; model processes as decimal).
- **📈 ROCE (%)** – Return on Capital Employed (entered and processed as percent).
- **📉 DnB Failure Score** – DnB-provided failure risk indicator, mapped into a 1–5 bucket.
- **📊 DnB PAYDEX** – DnB payment performance score, mapped into a 1–5 bucket.
- **🏦 DnB Rating** – DnB size/strength class, mapped into a 1–5 bucket.

### Key Outputs

- **Overall Risk Score (100–0)** – Higher = lower expected risk. Derived from the composite raw score and model weighting.
- **Overall Risk Rating** – Risk bucket (Low / Med-Low / Medium / Med-High / High / Request Financials).
- **L-Score Bucket** – Underlying logistic regression bucket based on model PD (1 = Low Risk, 5 = High Risk).
- **L-Score Data Depth Score (100–0)** – Completeness of the dataset driving the L-Score component.
- **Data Availability Label** – Qualitative statement on the strength of the underlying data for interpretation.
"""
    )
