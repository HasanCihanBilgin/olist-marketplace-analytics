.PHONY: all data warehouse test analysis dashboard

all: data warehouse test analysis dashboard

data:        ## download the 9 Olist CSV files
	python src/download_data.py

warehouse:   ## raw -> staging -> marts in DuckDB
	python src/run_pipeline.py

test:        ## data quality tests
	pytest -q

analysis:    ## statistics, tables and charts
	python src/analysis.py

dashboard:   ## build dashboard/index.html
	python src/build_dashboard.py
