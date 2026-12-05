
import pandas as pd
import matplotlib.pyplot as plt
import os

# Define input and output paths
impactSummaryPath = "results/tables/impactSummary.csv"
recoverySummaryPath = "results/tables/recoverySummary.csv"
figuresPath = "results/figures"

# Verify that the required summary files exist
if not os.path.exists(impactSummaryPath):
    print("Impact summary file not found.")
    exit(1)

if not os.path.exists(recoverySummaryPath):
    print("Recovery summary file not found.")
    exit(1)

# Load the summary files
impactSummary = pd.read_csv(impactSummaryPath)
recoverySummary = pd.read_csv(recoverySummaryPath)

os.makedirs(figuresPath, exist_ok=True)

# Define the impact and recovery categories
operationalCategories = [
    "Manual Operation",
    "Production Halt",
    "Service Disruption",
    "Service Diversion"
]

recoveryCategories = [
    "System Isolation",
    "Restoration from Backups",
    "System Rebuild"
]

# Figure 1 - Operational disruption by year
operationalImpact = impactSummary[
    impactSummary["category"].isin(operationalCategories)
]

operationalImpact = operationalImpact.pivot(
    index="incidentYear",
    columns="category",
    values="reportedPercentage"
)

figure, axis = plt.subplots(figsize=(10, 6))
operationalImpact.plot(kind="bar", ax=axis)
axis.set_title("Operational Disruption by Year")
axis.set_xlabel("Year")
axis.set_ylabel("Reported Incidents (%)")
axis.set_ylim(0, 100)
axis.tick_params(axis="x", rotation=0)
axis.legend(title="Disruption Category")
figure.tight_layout()
figure.savefig(f"{figuresPath}/operationalDisruption.png", dpi=300)
plt.close(figure)

print("Operational disruption figure generated.")

# Figure 2 - Patient care disruption by year
patientCareImpact = impactSummary[
    impactSummary["category"] == "Patient Care Disruption"
].set_index("incidentYear")

figure, axis = plt.subplots(figsize=(10, 6))
patientCareImpact[
    ["reported", "reportedAbsent", "notReported"]
].plot(kind="bar", stacked=True, ax=axis)
axis.set_title("Patient Care Disruption by Year")
axis.set_xlabel("Year")
axis.set_ylabel("Number of Incidents")
axis.tick_params(axis="x", rotation=0)
axis.legend(["Reported", "Reported Absent", "Not Reported"])
figure.tight_layout()
figure.savefig(f"{figuresPath}/patientCareDisruption.png", dpi=300)
plt.close(figure)

print("Patient care disruption figure generated.")

# Figure 3 - Recovery methods by year
recoveryMethods = impactSummary[
    impactSummary["category"].isin(recoveryCategories)
]

recoveryMethods = recoveryMethods.pivot(
    index="incidentYear",
    columns="category",
    values="reportedPercentage"
)

figure, axis = plt.subplots(figsize=(10, 6))
recoveryMethods.plot(kind="bar", ax=axis)
axis.set_title("Recovery Methods by Year")
axis.set_xlabel("Year")
axis.set_ylabel("Reported Incidents (%)")
axis.set_ylim(0, 100)
axis.tick_params(axis="x", rotation=0)
axis.legend(title="Recovery Method")
figure.tight_layout()
figure.savefig(f"{figuresPath}/recoveryMethods.png", dpi=300)
plt.close(figure)

print("Recovery methods figure generated.")

# Figure 4 - Average recovery durations by year
recoveryDurations = recoverySummary.groupby("incidentYear")[
    ["partialRecoveryDays", "fullRecoveryDays"]
].mean()

figure, axis = plt.subplots(figsize=(10, 6))

if recoveryDurations.notna().any().any():
    recoveryDurations.plot(kind="bar", ax=axis)
    axis.legend(["Partial Recovery", "Full Recovery"])
    axis.tick_params(axis="x", rotation=0)
else:
    axis.text(
        0.5, 0.5,
        "Recovery duration information unavailable",
        ha="center",
        va="center",
        transform=axis.transAxes
    )

axis.set_title("Average Recovery Duration by Year")
axis.set_xlabel("Year")
axis.set_ylabel("Average Number of Days")
figure.tight_layout()
figure.savefig(f"{figuresPath}/recoveryDurations.png", dpi=300)
plt.close(figure)

print("Recovery duration figure generated.")

# Figure 5 - Availability of recovery information
recoveryAvailability = recoverySummary.groupby("incidentYear")[
    ["partialRecoveryDays", "fullRecoveryDays"]
].count()

figure, axis = plt.subplots(figsize=(10, 6))
recoveryAvailability.plot(kind="bar", ax=axis)
axis.set_title("Availability of Recovery Information")
axis.set_xlabel("Year")
axis.set_ylabel("Incidents with Available Durations")
axis.set_ylim(0, 6)
axis.tick_params(axis="x", rotation=0)
axis.legend(["Partial Recovery", "Full Recovery"])
figure.tight_layout()
figure.savefig(f"{figuresPath}/recoveryAvailability.png", dpi=300)
plt.close(figure)

print("Recovery availability figure generated.")

# Display the figure generation summary
print("\n========================================")
print("Figure Generation Summary")
print("========================================")
print("Total figures generated: 5")
print("Figure resolution: 300 DPI")
print("Figures saved in results/figures/")
print("Figure generation completed successfully.")
print("========================================")
