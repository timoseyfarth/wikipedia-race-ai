"""
A module for navigating Wikipedia pages in a simulated "race" from a start page to an end page.

This module provides a class `WikipediaRace` to navigate between Wikipedia pages by
leveraging AI for decision-making while maintaining a record of visited pages and the
reasoning for navigating to each page. It allows validating pages, querying page content,
and using AI-assisted suggestions to simulate a path from the start to the end page.
"""
import sys
import time
import wikipedia
from ai_service import ai_service

class WikipediaRace:
    def __init__(self, start_page_title: str, end_page_title: str, language: str = "en"):
        self.start_page_title = start_page_title
        self.end_page_title = end_page_title
        self.language = language
        wikipedia.set_lang(self.language)

        self.next_page_title = None

        self.cur_page = None
        self.cur_links = []

        self.page_history: list[dict] = []
        self.start_time = None

    def start_check(self):
        try:
            self.start_page_title = self.validate_page_exists(self.start_page_title, "Start")
            self.end_page_title = self.validate_page_exists(self.end_page_title, "End")
        except Exception as e:
            print(f"Invalid page title! Exiting... ({e})")
            sys.exit(1)


        print("Checking validity...")
        if self.start_page_title == self.end_page_title:
            print("Start and end page are the same! Exiting...")
            sys.exit(1)

    @staticmethod
    def validate_page_exists(title: str, label: str) -> str:
        print(f"Checking {label.lower()} page...")
        try:
            wikipedia.page(title, auto_suggest=False, redirect=False)
            return title
        except wikipedia.exceptions.DisambiguationError as e:
            new_title = e.options[0]
            print(f"Disambiguation: Picking {new_title} instead.")
            return new_title
        except wikipedia.exceptions.PageError as e:
            print(e)
            print(f"Error: {label} page '{title}' does not exist!")
            raise Exception("Invalid page title!") from e

    def execute_race(self):
        self.start_time = time.time()
        self.store_page(self.start_page_title, reasoning="Start page")
        self.next_page_title = self.start_page_title

        self.fetch_page_content()

        while not self.check_end():
            if self.quick_check_end():
                self.next_page_title = self.end_page_title
                self.store_page(self.next_page_title, reasoning="End page found in links!")
                break

            ai_response = self.ask_ai()
            self.next_page_title = ai_response.next_page_title

            self.store_page(self.next_page_title, reasoning=ai_response.reasoning, is_ai=True)

            self.fetch_page_content()

    def fetch_page_content(self):
        print(f"Querying: >{self.next_page_title}<")

        try:
            self.cur_page = wikipedia.page(self.next_page_title, auto_suggest=False)
        except wikipedia.exceptions.DisambiguationError as e:
            self.next_page_title = e.options[0]
            print(f"Disambiguation: Picking {self.next_page_title} instead.")
            self.store_page(self.next_page_title, reasoning="Disambiguation page found!")
            self.cur_page = wikipedia.page(self.next_page_title, auto_suggest=False)

        self.cur_links = self.cur_page.links

        print(f"Pages found on current page: {len(self.cur_links)}")

    def store_page(self, page_title: str, reasoning: str, is_ai: bool = False):
        prefix = "[AI]" if is_ai else "[DET]"
        self.page_history.append({
            "page": page_title,
            "reasoning": f"{prefix} {reasoning}",
            "is_ai": is_ai
        })

    def ask_ai(self):
        print("Asking AI...")
        race_response = ai_service.ask_ai_next_step(
            self.end_page_title,
            self.next_page_title,
            self.cur_links,
            [h['page'] for h in self.page_history]
        )
        print(f"Next best option: {race_response.next_page_title}")
        return race_response

    def next_page(self):
        self.next_page_title = self.cur_links[0]

    def quick_check_end(self):
        return any(self.end_page_title.lower() == link.lower() for link in self.cur_links)

    def check_end(self):
        return self.next_page_title.lower() == self.end_page_title.lower()

    def print_report(self):
        duration = time.time() - self.start_time
        print("\n" + "="*50)
        print("WIKIPEDIA RACE REPORT")
        print("="*50)
        print(f"Start Page:  {self.start_page_title}")
        print(f"End Page:    {self.end_page_title}")
        print(f"Duration:    {duration:.2f} seconds")
        print(f"Pages Visited: {len(self.page_history)}")
        print("\nPath Taken:")
        for i, entry in enumerate(self.page_history):
            print(f"{i+1}. {entry['page']}")
            print(f"   -> Reasoning: {entry['reasoning']}")
        print("="*50 + "\n")
