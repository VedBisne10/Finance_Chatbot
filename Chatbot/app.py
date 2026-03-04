from flask import Flask, render_template, request, session
import pandas as pd

app = Flask(__name__)
app.secret_key = "some-random-string"

# ---------------- DATA ----------------
df = pd.read_csv("BCG.csv")
df.columns = df.columns.str.replace("\n", " ").str.strip()
df = df.sort_values(["Company", "Fiscal Year"]).reset_index(drop=True)

# CONSOLIDATED STATEMENTS OF OPERATIONS
df["Revenue Growth (%)"] = (
    df.groupby("Company")["Total Revenue (USD millions)"]
    .pct_change() * 100
)
df["Net Income Growth (%)"] = (
    df.groupby("Company")["Net Income  (USD millions)"]
    .pct_change() * 100
)

# CONSOLIDATED STATEMENTS OF CASH FLOWS
df["Operating Cash Flow Growth (%)"] = (
    df.groupby("Company")["Cash Flow from Operating Activities (USD millions)"]
    .pct_change() * 100
)

# CONSOLIDATED BALANCE SHEETS
df["Asset Growth (%)"] = (
    df.groupby("Company")["Total Assets (USD millions)"]
    .pct_change() * 100
)
df["Liability Growth (%)"] = (
    df.groupby("Company")["Total Liabilities (USD millions)"]
    .pct_change() * 100
)

# New Column Assets to Liabilities Ratio
df["Assets to Liabilities Ratio"] = (
    df["Total Assets (USD millions)"] / df["Total Liabilities (USD millions)"]
)

companies = df["Company"].str.lower().unique()

alias_map = {
    "revenue growth": "Revenue Growth (%)",
    "revenue": "Total Revenue (USD millions)",
    "net income growth": "Net Income Growth (%)",
    "net income": "Net Income  (USD millions)",
    "profit": "Net Income (USD millions)",
    "cash flow growth": "Operating Cash Flow Growth (%)",
    "cash flow": "Cash Flow from Operating Activities (USD millions)",
    "assets": "Total Assets (USD millions)",
    "liabilities": "Total Liabilities (USD millions)",
    "asset growth": "Asset Growth (%)",
    "liability growth": "Liability Growth (%)",
    "assets to liability ratio": "Assets to Liabilities Ratio"
}

# Function for checking if company exists in the dataset
def check_company(user_input):
    for company in companies:
        if company in user_input:
            return company.title()
    return None

# Function for checking for a specific year
def detect_year(user_input):
    for word in user_input.split():
        if word.isdigit() and len(word) == 4:
            return int(word)
    return None

# Checking if the the column exists in the dataset
def detect_metric(user_input):
    for alias in sorted(alias_map, key=len, reverse=True):
        if alias in user_input:
            return alias
    return None

# Fetching column name using alias
def fetch_value(company, column, year=None):
    company_data = df[df["Company"] == company]

    if year:
        year_data = company_data[company_data["Fiscal Year"] == year]
        if year_data.empty:
            return None
        return year_data.iloc[0][column]

    # If no year specified return latest value
    return company_data.iloc[-1][column]

# ROUTE 
@app.route("/", methods=["GET", "POST"])
def index():
    response = ""

    if request.method == "POST":
        user_input = request.form["user_input"].lower()

        if user_input == "exit":
            session.pop("company", None)
            response = "Conversation ended. Please mention a company again."
            return render_template("index.html", response=response)

        # Detect company
        detected_company = check_company(user_input)
        if detected_company:
            session["company"] = detected_company
            response = f"Okay, so you need the financial data of {detected_company}."
            return render_template("index.html", response=response)

        # If company not set yet
        if "company" not in session:
            response = "Please mention a company first."
            return render_template("index.html", response=response)

        # Detect metric
        alias = detect_metric(user_input)
        if not alias:
            response = "Please ask about revenue, growth, income, cash flow, etc."
            return render_template("index.html", response=response)

        column = alias_map[alias]
        year = detect_year(user_input)

        value = fetch_value(session["company"], column, year)
        if value is None:
            response = f"Data for {session['company']} in {year} is not available."
            return render_template("index.html", response=response)

        if year:
            response = f"{session['company']}'s {alias} in {year} was approximately {value:.2f}."
        else:
            response = f"The latest {session['company']} {alias} that is for the year 2025 is approximately {value:.2f}."


    return render_template("index.html", response=response)

if __name__ == "__main__":
    app.run(debug=True)