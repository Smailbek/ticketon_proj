# airflow_dag.py

from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

from src.scraper import scrape_ticketon
from src.cleaner import clean_ticketon_data
from src.loader import load_clean_data_to_db


default_args = {
    "owner": "ticketon_team",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}


with DAG(
    dag_id="ticketon_etl_almaty",
    description="Daily ETL pipeline: scrape Ticketon Almaty -> clean -> load into SQLite",
    default_args=default_args,
    start_date=datetime(2025, 12, 1),
    schedule_interval=timedelta(days=1),  # не чаще раза в сутки
    catchup=False,
    tags=["ticketon", "etl", "sqlite"],
) as dag:

    scrape_task = PythonOperator(
        task_id="scrape_ticketon",
        python_callable=scrape_ticketon,
        op_kwargs={
            "headless": True,
            "base_url": "https://ticketon.kz/almaty",
        },
    )

    clean_task = PythonOperator(
        task_id="clean_ticketon_data",
        python_callable=clean_ticketon_data,
    )

    load_task = PythonOperator(
        task_id="load_to_sqlite",
        python_callable=load_clean_data_to_db,
    )

    # порядок выполнения: сначала скрейпим, потом чистим, потом грузим в SQLite
    scrape_task >> clean_task >> load_task
