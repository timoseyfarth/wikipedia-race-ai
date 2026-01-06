import questionary
import wikipedia
import sys
from models import State, Mode, RaceConfig, PageDifficulty, AutoStartRaceConfirmation
from ai_service import ai_service

class UiService:
    def __init__(self):
        self.languages = wikipedia.languages()
        self.lang_choices = self._prepare_languages()

    def _prepare_languages(self):
        choices = [f"{k}: {v}" for k, v in self.languages.items()]
        choices.sort()
        suggested_languages = ["en", "da", "de", "el", "es", "fr", "it", "nl", "pl", "tr"]
        for lang in reversed(suggested_languages):
            matching_lang = next((choice for choice in choices if choice.startswith(f"{lang}:")), None)
            if matching_lang:
                choices.insert(0, matching_lang)
        return choices

    def _validate_page_silent(self, title: str) -> str:
        """Validates if page exists and returns the final title (handles disambiguation). Returns None if not found."""
        try:
            p = wikipedia.page(title, auto_suggest=False, redirect=False)
            return p.title
        except wikipedia.exceptions.DisambiguationError as e:
            return e.options[0]
        except wikipedia.exceptions.PageError:
            return None
        except Exception:
            return None

    def run_setup(self) -> RaceConfig:
        state = State.LANGUAGE
        selected_lang_str = None
        lang_code = None
        mode = None
        start_page = None
        end_page = None
        difficulty = None

        ai_retries = 0
        ai_max_retries = 5

        while True:
            if state == State.LANGUAGE:
                selected_lang_str = questionary.select(
                    "Select Wikipedia Language:",
                    choices=self.lang_choices,
                ).ask()

                if selected_lang_str is None:
                    sys.exit(0)

                lang_code = selected_lang_str.split(":")[0]
                wikipedia.set_lang(lang_code)
                state = State.MODE

            elif state == State.MODE:
                mode_str = questionary.select(
                    "Select Mode:",
                    choices=[m.value for m in Mode]
                ).ask()

                if mode_str is None:
                    state = State.LANGUAGE
                    continue

                mode = Mode(mode_str)
                if mode == Mode.MANUAL:
                    state = State.MANUAL_START
                else:
                    state = State.AUTO_DIFFICULTY

            elif state == State.MANUAL_START:
                start_page_input = questionary.text("Enter Start Page Title:").ask()

                if start_page_input is None:
                    state = State.MODE
                    continue

                if not start_page_input.strip():
                    print("Start page cannot be empty.")
                    continue

                valid_title = self._validate_page_silent(start_page_input)
                if not valid_title:
                    print(f"Page '{start_page_input}' not found on Wikipedia. Please try another title.")
                    continue
                
                start_page = valid_title
                state = State.MANUAL_END

            elif state == State.MANUAL_END:
                end_page_input = questionary.text("Enter End Page Title:").ask()

                if end_page_input is None:
                    state = State.MANUAL_START
                    continue

                if not end_page_input.strip():
                    print("End page cannot be empty.")
                    continue

                valid_title = self._validate_page_silent(end_page_input)
                if not valid_title:
                    print(f"Page '{end_page_input}' not found on Wikipedia. Please try another title.")
                    continue
                
                end_page = valid_title
                
                if start_page == end_page:
                    print("Start and end page cannot be the same.")
                    state = State.MANUAL_START
                    continue

                return RaceConfig(start_page, end_page, lang_code, selected_lang_str)

            elif state == State.AUTO_DIFFICULTY:
                difficulty = questionary.select(
                    "Select Difficulty:",
                    choices=[d.value for d in PageDifficulty],
                    default=PageDifficulty.MEDIUM.value
                ).ask()

                if difficulty is None:
                    state = State.MODE
                    continue

                print(f"Generating {difficulty} race pages using AI...")
                state = State.AI_GENERATE
                continue
                # try:
                #     auto_pages = ai_service.get_automatic_pages(difficulty=difficulty, language=selected_lang_str)
                #
                #     # Validate pages
                #     valid_start = self._validate_page_silent(auto_pages.start_page)
                #     valid_end = self._validate_page_silent(auto_pages.end_page)
                #
                #     if not valid_start or not valid_end:
                #         print("AI generated non-existent pages. Retrying...")
                #         ai_retries += 1
                #         if ai_retries > ai_max_retries:
                #             print(f"AI failed to generate valid pages after {ai_max_retries} attempts. Exiting...")
                #             exit(1)
                #         continue
                #
                #     start_page = valid_start
                #     end_page = valid_end
                #     state = State.AUTO_CONFIRM
                #
                # except Exception as e:
                #     print(f"Error generating pages: {e}")
                #     state = State.AUTO_DIFFICULTY
                #     continue

            elif state == State.AI_GENERATE:
                try:
                    auto_pages = ai_service.get_automatic_pages(difficulty=difficulty, language=selected_lang_str)

                    # Validate pages
                    valid_start = self._validate_page_silent(auto_pages.start_page)
                    valid_end = self._validate_page_silent(auto_pages.end_page)

                    if not valid_start or not valid_end:
                        print("AI generated non-existent pages. Retrying...")
                        ai_retries += 1
                        if ai_retries > ai_max_retries:
                            print(f"AI failed to generate valid pages after {ai_max_retries} attempts. Exiting...")
                            exit(1)
                        continue

                    start_page = valid_start
                    end_page = valid_end
                    state = State.AUTO_CONFIRM

                except Exception as e:
                    print(f"Error generating pages: {e}")
                    state = State.AUTO_DIFFICULTY
                    continue


            elif state == State.AUTO_CONFIRM:
                print("\n--- Proposed Wikipedia Race ---")
                print("Fetching summaries...")
                try:
                    start_summary = wikipedia.summary(start_page, sentences=2, auto_suggest=False)
                    end_summary = wikipedia.summary(end_page, sentences=2, auto_suggest=False)
                    
                    print(f"\nSTART: {start_page}")
                    print(f"Summary: {start_summary}")
                    print(f"\nEND: {end_page}")
                    print(f"Summary: {end_summary}")
                    print("\n" + "-"*30)
                except Exception as e:
                    print(f"Error fetching summaries: {e}")

                choice = questionary.select(
                    "Do you like these pages?",
                    choices=[d.value for d in AutoStartRaceConfirmation],
                    default=AutoStartRaceConfirmation.YES.value
                ).ask()

                if choice == AutoStartRaceConfirmation.YES.value:
                    return RaceConfig(start_page, end_page, lang_code, selected_lang_str)
                elif choice == AutoStartRaceConfirmation.REGENERATE.value:
                    print(f"Generating new {difficulty} race pages...")
                    try:
                        auto_pages = ai_service.get_automatic_pages(difficulty=difficulty, language=selected_lang_str)
                        valid_start = self._validate_page_silent(auto_pages.start_page)
                        valid_end = self._validate_page_silent(auto_pages.end_page)
                        if not valid_start or not valid_end:
                            print("AI generated non-existent pages. Retrying from difficulty selection...")
                            state = State.AUTO_DIFFICULTY
                        else:
                            start_page = valid_start
                            end_page = valid_end
                            state = State.AUTO_CONFIRM
                    except Exception as e:
                        print(f"Error generating pages: {e}")
                        state = State.AUTO_DIFFICULTY
                elif choice == AutoStartRaceConfirmation.DIFFICULTY.value:
                    state = State.AUTO_DIFFICULTY
                elif choice is None or choice == AutoStartRaceConfirmation.BACK.value:
                    state = State.MODE

ui_service = UiService()
