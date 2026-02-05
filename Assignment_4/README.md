#Assignment 4 – Daily Electricity Flow Finland ↔ Norway

##Overview

The goal of this application is to analyze the daily energy transfer between Finland and Norway within a given time interval. The application retrieves its data from the Fingrid Open Data API.

The user can enter a start and end date. Based on this input, the application generates a bar chart illustrating the daily energy transfer. Positive values represent a transfer from Finland to Norway, while negative values represent a transfer from Norway to Finland.

The dataset contains energy values for 15-minute intervals. These values are aggregated per day and visualized in the final chart.


##Setup

1. Clone the repository:
   https://gitlab.tuni.fi/xnc658/sustainable-software-engineering

2. Navigate into the project folder:
   assignment4

3. Optional but recommended: Create and activate a virtual environment:
   python -m venv venv
   source venv/bin/activate

4. Install the required dependencies:
   pip install -r requirements.txt

5. Create an API key on the Fingrid website by following these instructions:
   https://data.fingrid.fi/en/instructions

6. Open the source file and insert your API key at line 9.

7. Run the application:
   python main.py



