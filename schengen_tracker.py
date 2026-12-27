
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import mplcursors
import argparse
from pathlib import Path

# --------------------------------------------------
# Configuration
# --------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent

# Process optional command-line arguments
parser = argparse.ArgumentParser(
    description="Schengen 90/180-Day Rolling Calculator"
)

parser.add_argument(
    "csv_file",
    nargs="?",
    default="schengen_trips.csv",
    help="CSV file containing trip date spans"
)

args = parser.parse_args()

# Determine the input file location
INPUT_FILE = SCRIPT_DIR / args.csv_file

# Verify that the input file exists
if not INPUT_FILE.is_file():
    parser.error(f"Input file not found: {INPUT_FILE}")

WINDOW_DAYS = 180
MAX_DAYS = 90

# Number of additional days to display after the last month
EXTRA_DAYS = 0

# --------------------------------------------------
# Read the input file
# --------------------------------------------------

trips = pd.read_csv(
    INPUT_FILE,
    header=None,
    names=["Trip_Start", "Trip_End"],
    skip_blank_lines=True
)

trips["Trip_Start"] = pd.to_datetime(
    trips["Trip_Start"],
    format="%m/%d/%Y"
)

trips["Trip_End"] = pd.to_datetime(
    trips["Trip_End"],
    format="%m/%d/%Y"
)

trips = trips.sort_values("Trip_Start")

if trips.empty:
    raise ValueError("No trips found in the input file.")

if trips[["Trip_Start", "Trip_End"]].isna().any().any():
    raise ValueError("One or more trip dates are missing.")

if (trips["Trip_End"] < trips["Trip_Start"]).any():
    raise ValueError("A trip end date precedes its start date.")

# --------------------------------------------------
# Generate a continuous range of calendar dates
# --------------------------------------------------

# First day of the month containing the earliest trip
start_date = trips["Trip_Start"].min().replace(day=1)

# First day of the month following the latest trip
end_date = (
    trips["Trip_End"].max()
    + pd.offsets.MonthBegin(1)
    + pd.Timedelta(days=EXTRA_DAYS)
)

df = pd.DataFrame(
    index=pd.date_range(start_date, end_date, freq="D")
)

df.index.name = "Date"

# Initially assume every day is outside Schengen
df["In_Schengen"] = 0

# Mark each day spent within Schengen
# Both arrival and departure dates are included
for _, trip in trips.iterrows():

    df.loc[
        trip["Trip_Start"]:trip["Trip_End"],
        "In_Schengen"
    ] = 1

# --------------------------------------------------
# Calculate the rolling 180-day Schengen total
# --------------------------------------------------

df["Rolling_180"] = (
    df["In_Schengen"]
    .rolling(window=WINDOW_DAYS, min_periods=1)
    .sum()
    .astype(int)
)

df["Days_Remaining"] = MAX_DAYS - df["Rolling_180"]

# --------------------------------------------------
# Create the graph
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(16, 7))

# Rolling Schengen total
line, = ax.plot(
    df.index,
    df["Rolling_180"],
    color="blue",
    linewidth=2,
    label="Rolling 180-day Schengen total"
)

# Horizontal 90-day limit
ax.axhline(
    y=MAX_DAYS,
    color="red",
    linestyle="--",
    linewidth=2,
    label="90-day Schengen limit"
)

# Highlight periods exceeding the 90-day limit
ax.fill_between(
    df.index,
    MAX_DAYS,
    df["Rolling_180"].to_numpy(),
    where=(df["Rolling_180"] > MAX_DAYS).to_numpy(),
    color="red",
    alpha=0.25,
    interpolate=True
)

# --------------------------------------------------
# Format the axes
# --------------------------------------------------

ax.set_title(
    "Schengen 90/180-Day Rolling Calculation",
    fontsize=16
)

ax.set_xlabel("Date", fontsize=12)
ax.set_ylabel("Days within Schengen", fontsize=12)

ax.set_xlim(start_date, end_date)

y_max = max(100, int(df["Rolling_180"].max()) + 10)

ax.set_ylim(0, y_max)
ax.set_yticks(range(0, y_max + 1, 10))

# Display one major tick on the first day of each month
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d/%Y"))

# Display minor ticks every Monday
ax.xaxis.set_minor_locator(mdates.WeekdayLocator())

plt.setp(
    ax.get_xticklabels(),
    rotation=45,
    ha="right"
)

# Gridlines
ax.grid(True, which="major", alpha=0.5)
ax.grid(True, which="minor", axis="x", alpha=0.15)

ax.legend(loc="upper left")

plt.tight_layout()

# --------------------------------------------------
# Display summary information
# --------------------------------------------------

print(f"First travel date: {trips['Trip_Start'].min():%m/%d/%Y}")
print(f"Last travel date:  {trips['Trip_End'].max():%m/%d/%Y}")
print(f"First graph date:  {start_date:%m/%d/%Y}")
print(f"Last graph date:   {end_date:%m/%d/%Y}")
print(f"Maximum rolling days: {df['Rolling_180'].max()}")

violations = df[df["Rolling_180"] > MAX_DAYS]

if violations.empty:
    print("The rolling total never exceeds the 90-day limit.")
else:
    print("\nDates with a rolling total exceeding 90 days:")
    print(violations[["In_Schengen", "Rolling_180"]])

# --------------------------------------------------
# Display individual trip summary
# --------------------------------------------------

trip_summary = []

for _, trip in trips.iterrows():

    trip_start = trip["Trip_Start"]
    trip_end = trip["Trip_End"]

    # Total trip days, including arrival and departure
    trip_days = (trip_end - trip_start).days + 1

    # Rolling 180-day total on the day before arrival
    prior_date = trip_start - pd.Timedelta(days=1)

    rolling_prior = int(
        df["Rolling_180"].get(prior_date, 0)
    )

    # Rolling 180-day total on the departure date
    rolling_ending = int(
        df.loc[trip_end, "Rolling_180"]
    )

    trip_summary.append({
        "Trip Start Date": trip_start.strftime("%m/%d/%Y"),
        "Trip End Date": trip_end.strftime("%m/%d/%Y"),
        "Trip Days": trip_days,
        "Rolling 180 Days Prior to Start": rolling_prior,
        "Ending Rolling 180 Days": rolling_ending
    })

# Convert the trip summary into a DataFrame
summary_df = pd.DataFrame(trip_summary)

# Display the formatted table in the terminal
print("\nIndividual Trip Summary")
print("=" * 100)
print(summary_df.to_string(index=False))
print("=" * 100)


# --------------------------------------------------
# Interactive hover information
# --------------------------------------------------

cursor = mplcursors.cursor(
    line,
    hover=mplcursors.HoverMode.Transient
)

@cursor.connect("add")
def on_hover(sel):

    # Identify the nearest calendar day
    idx = int(round(sel.index))
    idx = max(0, min(idx, len(df) - 1))

    date = df.index[idx]

    days_used = int(df["Rolling_180"].iloc[idx])
    days_remaining = MAX_DAYS - days_used

    # Calculate the beginning of the 180-day window
    window_start = date - pd.Timedelta(days=WINDOW_DAYS - 1)

    # Determine whether inside or outside Schengen
    location = (
        "Inside Schengen"
        if df["In_Schengen"].iloc[idx] == 1
        else "Outside Schengen"
    )

    # Anchor the tooltip to the actual daily data point
    sel.annotation.xy = (
        mdates.date2num(date),
        days_used
    )

    # Display the tooltip
    sel.annotation.set_text(
        f"Date: {date:%m/%d/%Y}\n"
        f"180-day window begins: {window_start:%m/%d/%Y}\n"
        f"Days used: {days_used}\n"
        f"Days remaining: {days_remaining}\n"
        f"Location: {location}"
    )

    sel.annotation.set_fontsize(10)

    sel.annotation.get_bbox_patch().set(
        facecolor="lightyellow",
        edgecolor="gray",
        alpha=0.95
    )

# --------------------------------------------------
# Display the graph
# --------------------------------------------------

plt.show()

