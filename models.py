"""
This module defines enumerations and a data class to manage the configuration and state of a race application.

It provides enumerations for various states, modes, difficulty levels, and confirmation steps within the application.
"""
from enum import Enum, auto
from dataclasses import dataclass

class State(Enum):
    LANGUAGE = auto()
    MODE = auto()
    MANUAL_START = auto()
    MANUAL_END = auto()
    AUTO_DIFFICULTY = auto()
    AUTO_CONFIRM = auto()
    AI_GENERATE = auto()
    FINISH = auto()
    EXIT = auto()

class Mode(Enum):
    AUTOMATIC = "Automatic (AI generated)"
    MANUAL = "Manual (Enter titles)"

class AutoStartRaceConfirmation(Enum):
    YES = "Yes, start race"
    REGENERATE = "Regenerate (same difficulty)"
    DIFFICULTY = "Change Difficulty"
    BACK = "Back to Mode Selection"



class PageDifficulty(Enum):
    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"
    DEMONIC = "Demonic ☠"

@dataclass
class RaceConfig:
    start_page: str
    end_page: str
    lang_code: str
    selected_lang_str: str
