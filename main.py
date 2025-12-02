import sys
import subprocess
import importlib

def install_dependencies():
    """
    Installs required dependencies if they are not already installed.
    """
    required_packages = [
        "streamlit",
        "pandas",
        "google-generativeai",
        "Pillow",
        "openpyxl" # Required for some pandas operations, good to have.
    ]

    missing_packages = []
    for package in required_packages:
        # Handle package names that differ from import names
        import_name = package
        if package == "google-generativeai":
            import_name = "google.generativeai"
        elif package == "Pillow":
            import_name = "PIL"

        try:
            importlib.import_module(import_name)
        except ImportError:
            missing_packages.append(package)

    if missing_packages:
        print(f"Installing missing dependencies: {', '.join(missing_packages)}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", *missing_packages])
            print("Dependencies installed successfully.")
        except subprocess.CalledProcessError as e:
            print(f"Error installing dependencies: {e}")
            sys.exit(1)

# Run dependency check before importing main libraries
install_dependencies()

import streamlit as st
import google.generativeai as genai
from PIL import Image
import pandas as pd
import json

def process_image(image, model):
    """
    Process a single image using the Gemini model to extract receipt data.
    """
    prompt = """
    Extract the following fields from this receipt/invoice:
    1. Vendor Name
    2. Date
    3. Total Amount
    4. Currency
    5. Invoice ID
    6. Tax Amount

    If a field is not visible or cannot be found, set the value to "N/A".
    Return the response as a valid JSON object.
    """

    try:
        # Generate content
        response = model.generate_content(
            [prompt, image],
            generation_config={"response_mime_type": "application/json"}
        )

        # Parse JSON
        text_response = response.text.strip()
        # Remove markdown code blocks if present (defensive coding)
        if text_response.startswith("```json"):
            text_response = text_response[7:]
        if text_response.endswith("```"):
            text_response = text_response[:-3]

        data = json.loads(text_response)

        # Ensure all keys are present
        required_keys = ["Vendor Name", "Date", "Total Amount", "Currency", "Invoice ID", "Tax Amount"]
        normalized_data = {}
        for key in required_keys:
            normalized_data[key] = data.get(key, "N/A")

        return normalized_data

    except Exception as e:
        # Log error or re-raise depending on need. Here we return None to indicate failure
        # In the main loop we will handle the error logging to UI.
        raise e

def main():
    # Page Configuration
    st.set_page_config(page_title="Receipt Parser", page_icon="🧾", layout="wide")

    # UI Layout
    st.title("🧾 AI Receipt & Invoice Parser (Data Entry Killer)")

    # Sidebar
    with st.sidebar:
        api_key = st.text_input("Google Gemini API Key", type="password")
        st.markdown("Get your API key from [Google AI Studio](https://aistudio.google.com/).")

    # Main Area
    uploaded_files = st.file_uploader("Upload Receipts/Invoices (JPG, PNG, WEBP)",
                                      type=["jpg", "png", "webp", "jpeg"],
                                      accept_multiple_files=True)

    # Extraction Logic
    if st.button("Extract Data"):
        if not api_key:
            st.warning("Please enter your Google Gemini API Key in the sidebar.")
        elif not uploaded_files:
            st.warning("Please upload at least one image.")
        else:
            # Configure GenAI
            try:
                genai.configure(api_key=api_key)
            except Exception as e:
                st.error(f"Error configuring API: {e}")
                st.stop()

            results = []
            progress_bar = st.progress(0)

            for idx, uploaded_file in enumerate(uploaded_files):
                try:
                    # Load image
                    image = Image.open(uploaded_file)

                    # Prepare Model
                    model = genai.GenerativeModel("gemini-1.5-flash")

                    data = process_image(image, model)
                    results.append(data)

                except Exception as e:
                    st.error(f"Error processing file {uploaded_file.name}: {e}")
                    results.append({k: "Error" for k in ["Vendor Name", "Date", "Total Amount", "Currency", "Invoice ID", "Tax Amount"]})

                progress_bar.progress((idx + 1) / len(uploaded_files))

            # Display Results
            if results:
                df = pd.DataFrame(results)
                st.subheader("Extracted Data")
                st.dataframe(df)

                # CSV Download
                csv = df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="Download as CSV",
                    data=csv,
                    file_name="extracted_receipts.csv",
                    mime="text/csv",
                )

if __name__ == "__main__":
    main()
