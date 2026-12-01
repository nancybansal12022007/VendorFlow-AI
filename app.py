from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
import pandas as pd
import streamlit as st

from database import (
    init_db,
    list_applications,
    save_application,
    get_application,
    find_duplicate_document_hashes,
    save_document_fingerprints,
)
from verification import validate_vendor, REQUIRED_DOCUMENTS
from ocr_utils import (
    extract_uploaded_document_text,
    calculate_document_hash,
)
from document_checks import compare_documents
st.set_page_config(page_title="VendorFlow AI", page_icon="ðŸ§¾", layout="wide")
init_db()

st.markdown("""
<style>
    .block-container {padding-top: 1.7rem; padding-bottom: 2.5rem;}
    [data-testid="stMetric"] {background: #f5f8fc; padding: 14px 16px; border-radius: 12px; border: 1px solid #e7edf5;}
    .small-muted {color: #68778a; font-size: 0.88rem;}
</style>
""", unsafe_allow_html=True)

if "last_result_id" not in st.session_state:
    st.session_state.last_result_id = None

with st.sidebar:
    st.title("ðŸ§¾ VendorFlow AI")
    st.caption("Vendor onboarding & verification")
    page = st.radio("Navigation", ["Overview", "New application", "Application history", "About & limitations"])
    st.divider()
    st.caption("Demo environment â€¢ Fictional data only")

applications = list_applications()

if page == "Overview":
    st.title("Vendor onboarding dashboard")
    st.caption("Review submissions, verification outcomes and exceptions in one place.")
    total = len(applications)
    approved = sum(row["status"] == "APPROVED" for row in applications)
    pending = sum(row["status"] == "PENDING" for row in applications)
    rejected = sum(row["status"] == "REJECTED" for row in applications)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total applications", total)
    c2.metric("Approved", approved)
    c3.metric("Pending review", pending)
    c4.metric("Rejected", rejected)
    st.subheader("Recent applications")
    if applications:
        frame = pd.DataFrame([{
            "ID": row["id"], "Submitted": row["submitted_at"], "Vendor": row["vendor_name"],
            "Country": row["country"], "Status": row["status"],
        } for row in applications])
        st.dataframe(frame, use_container_width=True, hide_index=True)
        selected_id = st.selectbox("Open application ID", [row["id"] for row in applications], format_func=lambda x: f"#{x} â€” {next(r['vendor_name'] for r in applications if r['id'] == x)}")
        if st.button("View selected application", type="primary"):
            st.session_state.view_application_id = selected_id
            st.rerun()
        if st.session_state.get("view_application_id"):
            detail = get_application(st.session_state.view_application_id)
            if detail:
                st.divider()
                st.subheader(f"Application #{detail['id']} â€” {detail['vendor_name']}")
                st.write(f"**Status:** {detail['status']}")
                st.write(detail["explanation"])
                for check in detail["result"]["checks"]:
                    st.write(f"**{check['status']} Â· {check['name']}** â€” {check['detail']}")
    else:
        st.info("No applications yet. Open **New application** to submit your first vendor.")

elif page == "New application":
    st.title("New vendor application")
    st.caption("Use fictional/sample information for this demonstration. Do not upload real banking or identity documents.")
    with st.form("vendor_submission", clear_on_submit=False):
        st.subheader("1. Company information")
        col1, col2 = st.columns(2)
        with col1:
            vendor_name = st.text_input("Registered vendor / company name *", placeholder="Example: Northstar Technologies Pvt Ltd")
            country = st.selectbox("Country *", ["India", "United States", "United Kingdom", "Other"])
            registration_number = st.text_input("Company registration number *", placeholder="Use a fictional test value")
            tax_id = st.text_input("Tax registration ID *", placeholder="For India, enter a 15-character GSTIN-shaped test value")
        with col2:
            business_email = st.text_input("Business email *", placeholder="accounts@example.com")
            bank_account_holder = st.text_input("Bank account holder name *", placeholder="Must be consistent with company name")
            bank_account_number = st.text_input("Bank account number *", placeholder="Use a fictional test value")
            ifsc_code = st.text_input("IFSC / bank routing code *", placeholder="Example format only; not verified")
        st.subheader("2. Supporting documents")
        uploads = {}
        for document in REQUIRED_DOCUMENTS:
            uploads[document] = st.file_uploader(document, type=["pdf", "png", "jpg", "jpeg"], key=f"upload_{document}")
        submitted = st.form_submit_button("Run vendor verification", type="primary", use_container_width=True)

    if submitted:
        vendor = {
            "vendor_name": vendor_name.strip(), "country": country,
            "registration_number": registration_number.strip(), "tax_id": tax_id.strip(),
            "bank_account_holder": bank_account_holder.strip(),
            "bank_account_number": bank_account_number.strip(),
            "ifsc_code": ifsc_code.strip(), "business_email": business_email.strip(),
        }
        uploaded_names = [name for name, file in uploads.items() if file is not None]
        # Extract text from uploaded documents without changing approval rules.
        ocr_results = {}
        document_hashes = {}

        for document_name, uploaded_file in uploads.items():
            if uploaded_file is not None:
                document_hashes[
                    calculate_document_hash(uploaded_file)
                ] = document_name

                try:
                    extracted_text = extract_uploaded_document_text(uploaded_file)
                    ocr_results[document_name] = {
                        "status": "SUCCESS" if extracted_text.strip() else "NO TEXT FOUND",
                        "text": extracted_text
                    }
                except Exception as error:
                    ocr_results[document_name] = {
                        "status": "ERROR",
                        "text": str(error)
                    }
            if uploaded_file is not None:
                try:
                    extracted_text = extract_uploaded_document_text(uploaded_file)
                    ocr_results[document_name] = {
                        "status": "SUCCESS" if extracted_text.strip() else "NO TEXT FOUND",
                        "text": extracted_text
                    }
                except Exception as error:
                    ocr_results[document_name] = {
                        "status": "ERROR",
                        "text": str(error)
                    }

        st.session_state.last_ocr_results = ocr_results
        st.session_state.last_vendor_for_ocr = vendor
        existing = list_applications()
        # Show each step as it executes; this is real rule execution, not a simulated result.
        status_box = st.status("Running verification workflowâ€¦", expanded=True)
        status_box.write("Step 1/5 Â· Receiving vendor submission")
        status_box.write("Step 2/5 Â· Checking required information and document presence")
        status_box.write("Step 3/5 Â· Validating tax ID and email formats")
        status_box.write("Step 4/5 Â· Comparing company / bank-holder names and screening duplicates")
        result = validate_vendor(vendor, set(uploaded_names), existing)
	        # Check uploaded files against previously submitted documents.
        duplicate_hashes = find_duplicate_document_hashes(document_hashes)

        if duplicate_hashes:
            duplicate_details = []

            for file_hash, previous in duplicate_hashes.items():
                current_name = document_hashes[file_hash]

                duplicate_details.append(
                    f"{current_name} matches {previous['document_name']} "
                    f"from application #{previous['application_id']}"
                )

            result["status"] = "PENDING"
            result["explanation"] += (
                " Duplicate document detected. Human review is required."
            )

            result.setdefault("checks", []).append({
                "name": "Duplicate document screening",
                "status": "REVIEW",
                "detail": "; ".join(duplicate_details)
            })
        else:
            result.setdefault("checks", []).append({
                "name": "Duplicate document screening",
                "status": "PASS",
                "detail": "No previously submitted identical files found."
            })
        status_box.write("Step 5/5 Â· Applying decision policy and preparing audit result")
        timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
        application_id = save_application(vendor, result, uploaded_names, timestamp)
        save_document_fingerprints(application_id, document_hashes)
        status_box.update(label=f"Verification completed Â· Application #{application_id}", state="complete", expanded=False)
        st.session_state.last_result_id = application_id
        st.rerun()

    if st.session_state.last_result_id:
        detail = get_application(st.session_state.last_result_id)
        if detail:
            st.divider()
            st.subheader(f"Latest result Â· Application #{detail['id']}")
            if detail["status"] == "APPROVED":
                st.success("APPROVED")
            elif detail["status"] == "REJECTED":
                st.error("REJECTED")
            else:
                st.warning("PENDING â€” human review required")
            st.write(detail["explanation"])
           
            # Phase 4: Compare OCR information with application data
            if (
                st.session_state.get("last_ocr_results")
                and st.session_state.get("last_vendor_for_ocr")
            ):
                st.subheader("Intelligent document verification")

                comparison_checks = compare_documents(
                    st.session_state.last_vendor_for_ocr,
                    st.session_state.last_ocr_results
                )

                for check in comparison_checks:
                    if check["status"] == "MATCH":
                        st.success(f'{check["name"]} â€” MATCH')
                    elif check["status"] == "MISMATCH":
                        st.error(f'{check["name"]} â€” MISMATCH')
                    else:
                        st.warning(f'{check["name"]} â€” REVIEW')
                    st.caption(check["detail"])
                st.subheader("Document OCR results")

                for document_name, ocr_data in st.session_state.last_ocr_results.items():
                    with st.expander(f"{document_name} â€” {ocr_data['status']}"):
                        if ocr_data["status"] == "SUCCESS":
                            st.text_area(
                                "Extracted text",
                                value=ocr_data["text"],
                                height=180,
                                disabled=True,
                                key=f"ocr_result_{document_name}"
                            )
                        else:
                            st.warning(ocr_data["text"])
            st.subheader("Verification audit trail")
            for check in detail["result"]["checks"]:
                icon = "âœ…" if check["status"] == "PASS" else "âš ï¸"
                st.markdown(f"{icon} **{check['name']} â€” {check['status']}**  \n{check['detail']}")
            st.download_button("Download verification result (JSON)", data=json.dumps(detail["result"], indent=2), file_name=f"vendorflow_result_{detail['id']}.json", mime="application/json")

elif page == "Application history":
    st.title("Application history")
    st.caption("A persistent local audit log stored in SQLite on this deployment instance.")
    if applications:
        df = pd.DataFrame([{
            "ID": row["id"], "Submitted at": row["submitted_at"], "Vendor": row["vendor_name"],
            "Tax ID": row["tax_id"], "Status": row["status"],
        } for row in applications])
        st.dataframe(df, use_container_width=True, hide_index=True)
        chosen = st.number_input("Application ID to inspect", min_value=1, max_value=max(row["id"] for row in applications), step=1)
        if st.button("Load audit details"):
            st.session_state.history_detail_id = int(chosen)
        if st.session_state.get("history_detail_id"):
            detail = get_application(st.session_state.history_detail_id)
            if detail:
                st.subheader(f"Audit details Â· #{detail['id']}")
                st.write(f"**{detail['vendor_name']} â€” {detail['status']}**")
                st.write(detail["explanation"])
                for check in detail["result"]["checks"]:
                    st.write(f"{check['status']} Â· {check['name']}: {check['detail']}")
            else:
                st.warning("No application found with that ID.")
        st.download_button("Export application history (CSV)", data=df.to_csv(index=False), file_name="vendorflow_history.csv", mime="text/csv")
    else:
        st.info("No history yet. Submit a vendor application to populate this page.")

else:
    st.title("About VendorFlow AI")
    st.markdown("""
    **Purpose:** demonstrate an end-to-end vendor onboarding workflow with deterministic checks, explicit decision reasons and an audit trail.

    **What this demo checks**
    - Required fields and presence of three document uploads.
    - Basic email format.
    - GSTIN-shaped format for India (not checksum or live registration status).
    - Exact company / bank-holder name match after common legal-suffix normalization.
    - Duplicate tax ID and company registration number within this app's own database.

    **Important limitations**
    - Uploaded files are not OCR-processed, stored, or authenticated in this starter version; only their presence and filename are recorded.
    - No live GSTN, MCA, bank, sanctions, or external KYC checks are performed.
    - A valid-looking format does not prove a tax ID or bank account is genuine.
    - Mismatches and uncertain evidence go to human review. The demo does not automatically reject a vendor based only on a format mismatch.
    - This is a candidate case-study prototype, not production onboarding software. Use synthetic data only.
    """)
    st.info("For a real deployment, add authentication, role-based access, encrypted document storage, retention controls, external verification providers, and an approved compliance policy.")

st.divider()
st.caption("VendorFlow AI Â· Candidate case-study prototype Â· Use synthetic data only")


