import streamlit as st
from datetime import datetime
import datetime as dt
import pandas as pd

# Florida CFO Rates
cfo_rates = {
    (2026, 2): 0.0825, (2026, 1): 0.0844,
    (2025, 4): 0.0865, (2025, 3): 0.0890, (2025, 2): 0.0915, (2025, 1): 0.0938,
    (2024, 4): 0.0950, (2024, 3): 0.0946, (2024, 2): 0.0934, (2024, 1): 0.0909,
    (2023, 4): 0.0854, (2023, 3): 0.0769, (2023, 2): 0.0658, (2023, 1): 0.0552
}

# Sample Medicare Part B Fee Schedule (Update with exact regional rates)
medicare_rates = {
    "99203": 113.89, "99213": 92.00, "97110": 31.50, 
    "98940": 28.00, "72141": 250.00
}

# Page Configuration
st.set_page_config(page_title="Gonzalez & Associates - PIP Calculator", layout="wide")
st.title("Gonzalez & Associates: PIP Calculation Hub")

# Create Tabs for the two tools
tab1, tab2 = st.tabs(["Interest & Demand Generator", "Medicare CPT Billing Calculator"])

# --- TAB 1: Interest & Demand Generator ---
with tab1:
    st.header("Statutory Interest & Demand Letter")
    
    col1, col2 = st.columns(2)
    with col1:
        insurer_name = st.text_input("Insurer Name")
        patient_name = st.text_input("Patient Name")
        provider_name = st.text_input("Medical Provider")
        claim_number = st.text_input("Claim Number")
        principal = st.number_input("Overdue Principal Amount ($)", min_value=0.0, format="%.2f")
        
    with col2:
        notice_date = st.date_input("Date of Notice", value=None)
        end_date = st.date_input("End Date / Payment Date", value=datetime.today())
        include_penalty = st.checkbox("Include 10% Statutory Penalty")
        postage = st.number_input("Postage Cost ($)", value=8.50, format="%.2f")

    if st.button("Generate Calculation & Letter", type="primary"):
        if notice_date and end_date and principal > 0:
            total_days = (end_date - notice_date).days
            
            if total_days <= 30:
                st.warning("Claim is not yet overdue (within 30 days). No interest owed.")
            else:
                overdue_date = notice_date + dt.timedelta(days=30)
                overdue_year = overdue_date.year
                overdue_quarter = (overdue_date.month - 1) // 3 + 1
                
                rate = cfo_rates.get((overdue_year, overdue_quarter))
                
                if rate is None:
                    st.error(f"Rate for Q{overdue_quarter} {overdue_year} is not in the system yet.")
                else:
                    interest = float(principal) * rate * (total_days / 365.0)
                    penalty = float(principal) * 0.10 if include_penalty else 0.0
                    total_demand = float(principal) + interest + float(postage) + penalty
                    
                    st.success("Calculation Complete")
                    
                    # Display Metrics
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Total Days Unpaid", total_days)
                    m2.metric("Applicable CFO Rate", f"{rate * 100:.2f}%")
                    m3.metric("Interest Owed", f"${interest:.2f}")
                    m4.metric("Total Demand", f"${total_demand:.2f}")
                    
                    st.subheader("Draft Demand Letter")
                    letter_text = f"""VIA CERTIFIED MAIL

To: {insurer_name}
Re: Patient: {patient_name}
    Provider: {provider_name}
    Claim Number: {claim_number}
    Date of Notice: {notice_date.strftime('%B %d, %Y')}

NOTICE OF INTENT TO INITIATE LITIGATION PURSUANT TO FLA. STAT. § 627.736(10)

Dear Sir/Madam,

Please be advised that this firm represents {provider_name} in connection with the above-referenced claim for Personal Injury Protection (PIP) benefits. 

Demand is hereby made pursuant to Florida Statute § 627.736(10) for payment of overdue medical benefits. The insurer received written notice of the covered loss on {notice_date.strftime('%B %d, %Y')}. More than 30 days have elapsed, and the claim remains unpaid or underpaid.

The current itemized amount due is as follows:
Overdue Principal: ${principal:.2f}
Statutory Interest (at {rate * 100:.2f}%): ${interest:.2f}
"""
                    if include_penalty:
                        letter_text += f"Statutory Penalty (10%): ${penalty:.2f}\n"
                    
                    letter_text += f"""Postage: ${postage:.2f}
-----------------------------
Total Amount Demanded: ${total_demand:.2f}

If payment in the amount of ${total_demand:.2f} is not received within thirty (30) days of receipt of this notice, we will file suit to recover the overdue benefits, plus attorney's fees and costs pursuant to Fla. Stat. § 627.428 and § 627.736(8).

Sincerely,

Managing Partner
The Law Offices of Gonzalez & Associates, LLC
"""
                    st.text_area("Copy Text Below:", value=letter_text, height=450)
        else:
            st.error("Please ensure dates are selected and principal is greater than 0.")

# --- TAB 2: Medicare CPT Calculator ---
with tab2:
    st.header("Medicare PIP Fee Schedule Calculator")
    st.write("Calculates Florida PIP statutory limits: 80% of 200% of the Medicare Part B fee schedule.")
    
    st.write("Enter the CPT codes and quantities from the CMS-1500 form below.")
    
    # Initialize an empty dataframe for user input
    if 'cpt_data' not in st.session_state:
        st.session_state['cpt_data'] = pd.DataFrame([{"CPT Code": "", "Quantity": 1}])
        
    edited_df = st.data_editor(st.session_state['cpt_data'], num_rows="dynamic", use_container_width=True)
    
    if st.button("Calculate Statutory Payout"):
        total_medicare = 0.0
        errors = []
        
        for index, row in edited_df.iterrows():
            code = str(row['CPT Code']).strip()
            qty = row['Quantity']
            
            if code:
                if code in medicare_rates:
                    total_medicare += medicare_rates[code] * float(qty)
                else:
                    errors.append(code)
                    
        if errors:
            st.error(f"The following CPT codes are not in the database: {', '.join(errors)}")
            
        if total_medicare > 0:
            pip_200 = total_medicare * 2.0
            pip_80_of_200 = pip_200 * 0.80
            
            st.success("Fee Schedule Calculation Complete")
            c1, c2, c3 = st.columns(3)
            c1.metric("Base Medicare Total", f"${total_medicare:.2f}")
            c2.metric("200% Threshold", f"${pip_200:.2f}")
            c3.metric("80% Statutory Payable", f"${pip_80_of_200:.2f}")
