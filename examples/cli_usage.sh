#!/bin/bash

# Example script demonstrating how to use the forex-scraper CLI

echo "1. Fetching Forex Factory events for today in JSON format (default):"
forex-scraper --source forex --format json

echo -e "\n2. Fetching Forex Factory events for a specific date (2026-05-20) in table format:"
forex-scraper --source forex --date 2026-05-20 --format table

echo -e "\n3. Fetching Crypto Craft events for a specific date (2026-05-20) in table format:"
forex-scraper --source crypto --date 2026-05-20 --format table

echo -e "\n4. Fetching Energy Exch events for a specific date (2026-05-20) in table format:"
forex-scraper --source energy --date 2026-05-20 --format table

echo -e "\n5. Fetching Metals Mine events for today in table format:"
forex-scraper --source metals --format table

echo -e "\n6. Fetching Forex Factory events with timezone localization (UTC):"
forex-scraper --source forex --timezone UTC --format table

echo -e "\n7. Fetching a historical date range with throttling:"
forex-scraper --source forex --start-date 2026-05-18 --end-date 2026-05-20 --delay 1.0 --timezone America/New_York --format table

echo -e "\n8. Filtering high-impact USD/EUR events:"
forex-scraper --source forex --currency USD,EUR --impact high --format table
