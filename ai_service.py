"""
A module designed for generating responses to progress through a Wikipedia Race
and for automatically selecting suitable start and end pages for the race.

The module uses AI-driven functionality to navigate on Wikipedia pages during a race.
To ensure the desired outcomes, it validates inputs and outputs against specific Pydantic models.
The system also supports automatic page pair generation based on predefined difficulty levels.
"""
from google import genai
from google.genai.errors import ServerError
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from models import PageDifficulty

load_dotenv()

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash-lite"

class WikipediaRaceResponse(BaseModel):
    next_page_title: str = Field(description="The title of the next Wikipedia page to visit. "
                                             "You are only allowed to choose a page from the provided list of links.")
    reasoning: str = Field(description="Really Short and concise reasoning behind "
                                       "choosing this next page. Maximum 35 words")

class AutomaticPagesResponse(BaseModel):
    start_page: str = Field(description="A Wikipedia page title to start the race.")
    end_page: str = Field(description="A Wikipedia page title to end the race.")

class AiService:
    def __init__(self):
        self.client = genai.Client()
        self.model_name = DEFAULT_GEMINI_MODEL

    @retry(
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(ServerError),
        before_sleep=lambda retry_state: print(f"Model overloaded, "
                                               f"retrying in {retry_state.next_action.sleep} seconds...")
    )
    def ask_ai_next_step(self, end_page_title: str, current_page_title: str, cur_links: list[str], history: list[str]) -> WikipediaRaceResponse:
        too_often_visited = []
        for page in history:
            if history.count(page) > 3:
                too_often_visited.append(page)

        prompt = f"""
        You are participating in a Wikipedia Race. You have to find in the quickest way possible the path from a start Wikipedia page to another end Wikipedia page.
        You can only traverse through Hyperlinks on the Wikipedia page.
        The Wikipedia page you are trying to reach is {end_page_title}.
        The current page is {current_page_title}.
        Here are all possible links you can choose from on the current page. You are only allowed to choose one of these links and ONLY these links. Especially are you NOT allowed to choose the end page directly unless it is in this list.
        {cur_links}
        
        Here are all visited pages.
        {history}
        """

        if len(too_often_visited) > 0:
            prompt += f"\n\nYou are not allowed to visit any of these pages again:\n {too_often_visited}"

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=[prompt],
            config=genai.types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=WikipediaRaceResponse.model_json_schema()
            )
        )

        return WikipediaRaceResponse.model_validate_json(response.text)

    @retry(
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(ServerError)
    )
    def get_automatic_pages(self, difficulty: str, language: str) -> AutomaticPagesResponse:
        prompt = f"""
        Generate two Wikipedia page titles for a Wikipedia Race.
        The difficulty level is: {difficulty}.
        The language is: {language}.
        - {PageDifficulty.EASY.value}: Pages should be closely related (e.g., topics within the same category or field).
        - {PageDifficulty.MEDIUM.value}: Pages should require strategic navigation across multiple domains (e.g., requiring 2-4 well-planned jumps through abstract concepts).
        - {PageDifficulty.HARD.value}: Pages should be from vastly different domains with minimal obvious connections (e.g., requiring creative lateral thinking across 5-7 jumps).
        - {PageDifficulty.DEMONIC.value}: Pages should be extremely obscure and challenging to connect (e.g., niche topics with limited common ground, requiring 8+ jumps across diverse fields).
        
        Return a start_page and an end_page.
        """

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=[prompt],
            config=genai.types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AutomaticPagesResponse.model_json_schema()
            )
        )

        return AutomaticPagesResponse.model_validate_json(response.text)

ai_service = AiService()
