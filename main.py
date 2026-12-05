
import os
import sys
import subprocess
import pandas as pd

# Define project and script locations
projectPath = os.path.dirname(os.path.abspath(__file__))
os.chdir(projectPath)

selectionScript = "scripts/select_incidents.py"
analysisScript = "scripts/analyze_incidents.py"
figuresScript = "scripts/generate_figures.py"

selectedIncidentsPath = "data/processed/selectedIncidents.csv"
incidentCodingPath = "coding/incidentCoding.csv"
impactSummaryPath = "results/tables/impactSummary.csv"
recoverySummaryPath = "results/tables/recoverySummary.csv"

# Execute an individual script
def runScript(scriptPath):
    if not os.path.exists(scriptPath):
        print(f"Script not found: {scriptPath}")
        return False

    executionResult = subprocess.run(
        [sys.executable, scriptPath]
    )

    return executionResult.returncode == 0

# Verify that incident selection is complete
def selectionComplete():
    if not os.path.exists(selectedIncidentsPath):
        return False

    selectedIncidents = pd.read_csv(selectedIncidentsPath)

    return (
        len(selectedIncidents) == 24
        and selectedIncidents["uuid"].nunique() == 24
        and selectedIncidents["incidentYear"]
        .value_counts().to_dict()
        == {2020: 6, 2021: 6, 2022: 6, 2023: 6}
    )

# Generate updated analysis results
def runAnalysis():
    if not selectionComplete():
        print("Incident selection must be completed first.")
        return False

    # Remove previous summaries to prevent outdated results
    for summaryPath in [impactSummaryPath, recoverySummaryPath]:
        if os.path.exists(summaryPath):
            os.remove(summaryPath)

    if not runScript(analysisScript):
        return False

    if not (
        os.path.exists(impactSummaryPath)
        and os.path.exists(recoverySummaryPath)
    ):
        print("Final analysis is not yet available.")
        print("Complete the manual evidence classification.")
        return False

    return True

# Control the complete research workflow
def runWorkflow():
    print("\nStarting complete research workflow.")

    print("\nStage 1 - Incident selection")

    if not runScript(selectionScript):
        return

    if not selectionComplete():
        print("Incident selection is incomplete.")
        return

    print("\nStage 2 - Evidence extraction and analysis")

    if not runAnalysis():
        if not os.path.exists(incidentCodingPath):
            return

        print("\nManual classification file:")
        print(incidentCodingPath)

        choice = input(
            "Has manual classification been completed? (Y/N): "
        ).strip().upper()

        if choice != "Y":
            print("Workflow paused.")
            print("Resume after completing manual classification.")
            return

        if not runAnalysis():
            return

    print("\nStage 3 - Figure generation")

    if not runScript(figuresScript):
        return

    print("\n========================================")
    print("Complete workflow executed successfully.")
    print("Research tables: results/tables/")
    print("Research figures: results/figures/")
    print("========================================")

# Display the application menu
def displayMenu():
    print("\n========================================")
    print("HEALTHCARE RANSOMWARE ANALYSIS")
    print("========================================")
    print("1. Select and verify incidents")
    print("2. Extract incident evidence")
    print("3. Analyze completed classifications")
    print("4. Generate research figures")
    print("5. Run complete workflow")
    print("6. Exit")
    print("========================================")

# Main program entry point
def main():
    while True:
        displayMenu()

        choice = input("Enter your selection: ").strip()

        if choice == "1":
            runScript(selectionScript)

        elif choice == "2":
            if selectionComplete():
                runScript(analysisScript)
            else:
                print("Complete incident selection first.")

        elif choice == "3":
            runAnalysis()

        elif choice == "4":
            if runAnalysis():
                runScript(figuresScript)

        elif choice == "5":
            runWorkflow()

        elif choice == "6":
            print("Program terminated.")
            break

        else:
            print("Invalid selection. Please try again.")

if __name__ == "__main__":
    main()
