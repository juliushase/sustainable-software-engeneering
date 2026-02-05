import requests
import matplotlib.pyplot as plt
from datetime import datetime
from collections import defaultdict
import sys
import matplotlib.ticker as mtick


API_KEY = "YOUR_API_KEY"
BASE_URL = "https://data.fingrid.fi/api/datasets/191/data"

HEADERS = {
    "x-api-key": API_KEY
}

def fetch_data(start_time: str, end_time: str):

    all_data = []
    page = 1
    page_size = 20000  

    while True:
        params = {
            "startTime": start_time,
            "endTime": end_time,
            "format": "json",
            "page": page,
            "pageSize": page_size
        }

        try:
            response = requests.get(BASE_URL, headers=HEADERS, params=params)
            response.raise_for_status()
            data_json = response.json()
        except requests.exceptions.RequestException as e:
            print("Error while fetching data:", e)
            sys.exit(1)

        all_data.extend(data_json.get("data", []))
        pagination = data_json.get("pagination", {})
        if page >= pagination.get("lastPage", 1):
            break
        page += 1

    return all_data


def aggregate_daily_energy(data):

    daily_sum = defaultdict(float)

    for entry in data:
        val = entry.get("value")
        if val is None:
            continue

        dt = datetime.fromisoformat(entry["startTime"].replace("Z", "+00:00"))
        date = dt.date()
        daily_sum[date] += float(val)

    return dict(sorted(daily_sum.items()))


def plot_bar_chart(daily_energy):
    dates = [d.strftime("%d.%m.%Y") for d in daily_energy.keys()]
    values = list(daily_energy.values())

    plt.figure(figsize=(12, 6))
    plt.bar(dates, values, color=['blue' if v >=0 else 'red' for v in values])
    plt.axhline(0, color='black', linewidth=0.8)
    plt.xlabel("Date")
    plt.ylabel("Total energy transmission (MWh)")
    plt.title("Daily electricity flow Finland ↔ Norway")
    plt.xticks(rotation=45)
    
    ax = plt.gca()
    ax.yaxis.set_major_formatter(mtick.ScalarFormatter())
    ax.ticklabel_format(useOffset=False, style='plain', axis='y')

    plt.tight_layout()
    plt.show()


def main():

    start_input = input("Start date  (YYYY-MM-DD): ").strip()
    end_input   = input("End date (YYYY-MM-DD): ").strip()


    start_time = start_input + "T00:00:00Z"
    end_time   = end_input + "T23:59:59Z"

    raw_data = fetch_data(start_time, end_time)
    if not raw_data:
        print("No data available.")
        sys.exit(0)


    daily_energy = aggregate_daily_energy(raw_data)
    plot_bar_chart(daily_energy)

if __name__ == "__main__":
    main()
