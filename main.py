"""
Main module for executing the Wikipedia Race program.

This script serves as the entry point for the Wikipedia Race AI application.
It coordinates the setup process via a user interface service, validates the
configuration, and initiates the Wikipedia race process based on user-defined
start and end pages. The results of the race are printed upon completion.
"""
import sys
from wikipedia_race import WikipediaRace
from ui_service import ui_service

# TODO check AI answer for validity (only choose from link list)

def main():
    print("Welcome to Wikipedia Race AI!")

    config = ui_service.run_setup()

    if not config.start_page or not config.end_page:
        print("Invalid start or end page. Exiting.")
        sys.exit(1)

    # Validation is now handled in UiService
    wikipedia_race = WikipediaRace(config.start_page, config.end_page, language=config.lang_code)

    print("\n=== Starting Wikipedia Race ===")
    print(f"Start page: {wikipedia_race.start_page_title}")
    print(f"End page: {wikipedia_race.end_page_title}")

    wikipedia_race.execute_race()
    wikipedia_race.print_report()


if __name__ == "__main__":
    main()
