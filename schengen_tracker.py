import argparse
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import mplcursors

WINDOW_DAYS = 180
MAX_DAYS = 90
EXTRA_DAYS = 0


def calculate(path):
    trips = pd.read_csv(path, header=None, names=['Trip_Start', 'Trip_End'], skip_blank_lines=True)
    for col in trips.columns:
        trips[col] = pd.to_datetime(trips[col], format='%m/%d/%Y')
    if trips.empty or trips.isna().any().any():
        raise ValueError('Missing trip dates.')
    if (trips.Trip_End < trips.Trip_Start).any():
        raise ValueError('A trip end date precedes its start date.')
    start = trips.Trip_Start.min().replace(day=1)
    end = trips.Trip_End.max() + pd.offsets.MonthBegin(1) + pd.Timedelta(days=EXTRA_DAYS)
    df = pd.DataFrame(index=pd.date_range(start, end, freq='D'))
    df.index.name = 'Date'
    df['In_Schengen'] = 0
    for trip in trips.itertuples():
        df.loc[trip.Trip_Start:trip.Trip_End, 'In_Schengen'] = 1
    df['Rolling_180'] = df.In_Schengen.rolling(WINDOW_DAYS, min_periods=1).sum().astype(int)
    df['Days_Remaining'] = MAX_DAYS - df.Rolling_180
    return trips, df


def main():
    parser = argparse.ArgumentParser(description='Schengen 90/180-day rolling calculator')
    parser.add_argument('csv_file', nargs='?', default='schengen_trips.csv', help='CSV path (relative to script directory or absolute)')
    args = parser.parse_args()
    path = Path(__file__).resolve().parent / args.csv_file
    if not path.is_file():
        parser.error(f'Input file not found: {path}')
    try:
        trips, df = calculate(path)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    fig, ax = plt.subplots(figsize=(16, 7))
    line, = ax.plot(df.index, df.Rolling_180, color='blue', linewidth=2, label='Rolling 180-day Schengen total')
    ax.axhline(MAX_DAYS, color='red', linestyle='--', linewidth=2, label='90-day Schengen limit')
    ax.fill_between(df.index, MAX_DAYS, df.Rolling_180.to_numpy(), where=(df.Rolling_180 > MAX_DAYS).to_numpy(), color='red', alpha=0.25, interpolate=True)
    ax.set_title(f'Schengen 90/180-Day Rolling Calculation\n{path.name}', fontsize=16)
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Days within Schengen', fontsize=12)
    ax.set_xlim(df.index[0], df.index[-1])
    y_max = max(100, int(df.Rolling_180.max()) + 10)
    ax.set_ylim(0, y_max)
    ax.set_yticks(range(0, y_max + 1, 10))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d/%Y'))
    ax.xaxis.set_minor_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
    ax.grid(True, which='major', alpha=0.5)
    ax.grid(True, which='minor', axis='x', alpha=0.15)
    ax.legend(loc='upper left')
    plt.tight_layout()
    print(f'First travel date: {trips.Trip_Start.min():%m/%d/%Y}')
    print(f'Last travel date:  {trips.Trip_End.max():%m/%d/%Y}')
    print(f'First graph date:  {df.index[0]:%m/%d/%Y}')
    print(f'Last graph date:   {df.index[-1]:%m/%d/%Y}')
    print(f'Maximum rolling days: {df.Rolling_180.max()}')
    violations = df[df.Rolling_180 > MAX_DAYS]
    if violations.empty:
        print('The rolling total never exceeds the 90-day limit.')
    else:
        print('\nDates with a rolling total exceeding 90 days:')
        print(violations[['In_Schengen', 'Rolling_180']])
    cursor = mplcursors.cursor(line, hover=mplcursors.HoverMode.Transient)

    @cursor.connect('add')
    def on_hover(sel):
        idx = max(0, min(int(round(sel.index)), len(df) - 1))
        date = df.index[idx]
        used = int(df.Rolling_180.iloc[idx])
        window = date - pd.Timedelta(days=WINDOW_DAYS - 1)
        location = 'Inside Schengen' if df.In_Schengen.iloc[idx] else 'Outside Schengen'
        sel.annotation.xy = (mdates.date2num(date), used)
        sel.annotation.set_text(f'Date: {date:%m/%d/%Y}\n180-day window begins: {window:%m/%d/%Y}\nDays used: {used}\nDays remaining: {MAX_DAYS-used}\nLocation: {location}')
        sel.annotation.set_fontsize(10)
        sel.annotation.get_bbox_patch().set(facecolor='lightyellow', edgecolor='gray', alpha=0.95)

    plt.show()


if __name__ == '__main__':
    main()
