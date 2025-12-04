Ticketon Events ETL Pipeline

Course: Data Collection & Preparation

Overview

This project implements a complete ETL pipeline for collecting, cleaning, and loading event data from the Ticketon website.
The workflow uses Selenium for scraping, Python for data processing, SQLite for storage, and Apache Airflow for automation.

The scraper collects events from four cities: Almaty, Astana, Shymkent, and Aktobe.

Project Structure
ticketon_proj/
│
├── src/
│   ├── scraper.py       # Scrapes Ticketon events from 4 cities
│   ├── cleaner.py       # Cleans and preprocesses the scraped data
│   ├── loader.py        # Loads cleaned data into SQLite
│
├── airflow_dag.py       # Airflow DAG for automating the ETL pipeline
│
├── data/
│   ├── raw_events.csv   # Raw scraped data
│   ├── clean_events.csv # Cleaned data
│   ├── output.db        # SQLite database
│
└── README.md

ETL Pipeline Description
1. Scraping (scraper.py)

Selenium is used to automatically collect data from Ticketon pages. The scraper includes:

forced navigation between cities (fixes redirect issues on Ticketon),

automatic closing of pop-up windows,

infinite scrolling to load all event cards,

scrolling to each card to ensure that additional information is rendered (date, time, venue, price),

extraction of all relevant event fields.

Collected data is saved to data/raw_events.csv.

2. Cleaning (cleaner.py)

The cleaning step performs:

removal of rows without required fields,

removal of duplicate events,

normalization of text columns,

parsing date and time from raw strings,

extracting numeric price values,

assigning cities based on the URL,

preparing the dataset for loading.

Final cleaned data is stored in data/clean_events.csv.

3. Loading (loader.py)

This script:

creates a SQLite database (if it does not exist),

defines the ticketon_events table,

loads cleaned data using pandas.to_sql().

The resulting database file is located at data/output.db.

4. Automation (airflow_dag.py)

The Airflow DAG automates the entire ETL pipeline:

Scrape data from Ticketon

Clean the dataset

Load the cleaned data into SQLite

The DAG runs once per day and organizes the stages as separate tasks.

Example Output Columns
event_id
title
category
venue
event_date_raw
event_time_raw
min_price_raw
img_url
button_text
city
url

How to Run the Pipeline
Run Scraper
python src/scraper.py

Run Cleaner
python src/cleaner.py

Run Loader
python src/loader.py

Run Airflow
airflow webserver
airflow scheduler

Completed Requirements

Scraping dynamic content from a real website

Multi-city data collection

Correct rendering and extraction of event card details

Full cleaning and preprocessing workflow

Loading structured data into SQLite

Automation with Airflow

Clear and complete project documentation