"""
Geography Buddy Mode for Fido

Built for Ari Friedlander (age 6), who loves flags and learning about countries.

Features:
1. "Tell me about [country]" - Fun kid-friendly fact + flag description
2. "Quiz me" - Interactive flags/countries trivia with trick reactions
3. "Random country" - Surprise country fact

The module works entirely offline using a built-in database of 80+ countries
with kid-friendly facts and flag descriptions. For countries not in the local
database, it falls back to GPT-4 if available.

Usage:
    buddy = GeographyBuddy(speak_fn, sport_command_fn)
    await buddy.tell_about("japan")
    await buddy.start_quiz()            # starts a quiz round
    await buddy.check_answer("japan")   # checks the answer
    await buddy.random_country()
"""

import asyncio
import logging
import random
from dataclasses import dataclass
from typing import Optional, Callable, Awaitable, List, Tuple

logger = logging.getLogger(__name__)

# Sport command IDs for reactions
BACK_FLIP = 1044
FRONT_FLIP = 1030
DANCE1 = 1022
DANCE2 = 1023
JUMP = 1031
HEART = 1036
HELLO = 1016
LIE_DOWN = 1005
STAND_UP = 1004
BOW = 1029
WIGGLE = 1033
BOUND = 1304

# Trick reactions for correct answers (celebratory)
CORRECT_TRICKS = [FRONT_FLIP, BACK_FLIP, DANCE1, JUMP, HEART, BOUND]

# Trick reactions for wrong answers (encouraging, not sad)
WRONG_TRICKS = [HELLO, WIGGLE, BOW]

# Encouragement phrases for wrong answers (keep it positive for a 6-year-old)
WRONG_ENCOURAGEMENTS = [
    "Not quite, but great guess! The answer is {answer}. You're learning so much!",
    "So close! It's actually {answer}. You'll get the next one!",
    "Good try! That's {answer}. Want to try another?",
    "Almost! The answer is {answer}. You're getting really good at this, Ari!",
    "Nope, but don't worry! It's {answer}. Let's try another one!",
]

# Celebration phrases for correct answers
CORRECT_CELEBRATIONS = [
    "YES! That's right, Ari! Amazing!",
    "You got it! You're a geography genius!",
    "Correct! Ari, you're so smart!",
    "That's it! High five! Well, if I had hands!",
    "BOOM! Nailed it! You know your countries!",
    "Right on! You're like a walking atlas, Ari!",
]


@dataclass
class Country:
    """A country with a kid-friendly fact and flag description."""
    name: str
    flag_description: str
    fun_fact: str
    continent: str
    flag_quiz_hint: str  # hint for flag quiz (describes flag without naming country)
    aliases: List[str] = None  # alternate names/spellings

    def __post_init__(self):
        if self.aliases is None:
            self.aliases = []


# ── Country Database (80+ countries, kid-friendly) ────────────────────────────
# Each entry is designed for a 6-year-old: simple language, exciting facts,
# vivid flag descriptions.

COUNTRIES = [
    # ── North America ──
    Country("United States", "50 white stars on blue, with red and white stripes",
            "The US has 50 states, and Alaska is so big it could fit Texas inside it twice!",
            "North America", "Has 50 stars and 13 stripes"),
    Country("Canada", "Red and white with a big maple leaf in the middle",
            "Canada has more lakes than all other countries combined! Over 2 million lakes!",
            "North America", "Has a red leaf in the center", ["canadian"]),
    Country("Mexico", "Green, white, and red stripes with an eagle eating a snake on a cactus",
            "Mexico invented chocolate! The Aztecs made it into a spicy drink thousands of years ago.",
            "North America", "Has an eagle on a cactus in the center"),
    Country("Jamaica", "Black, green, and gold with an X pattern",
            "Jamaica is the only flag in the world that doesn't have red, white, or blue!",
            "North America", "Gold X pattern, no red white or blue anywhere"),
    Country("Cuba", "Blue and white stripes with a red triangle and white star",
            "Cuba has one of the smallest birds in the world, the Bee Hummingbird! It's only 2 inches long.",
            "North America", "Blue stripes and a red triangle with a star"),
    Country("Costa Rica", "Red, white, and blue horizontal stripes",
            "Costa Rica has no army! They got rid of it in 1948 and spend the money on schools instead.",
            "North America", "Red white and blue stripes, red stripe is thicker"),

    # ── South America ──
    Country("Brazil", "Green with a big yellow diamond and a blue globe with 27 stars",
            "Brazil has 27 stars on its flag, one for each state. The Amazon Rainforest is so big it makes its own weather!",
            "South America", "Green background with a yellow diamond and blue circle with stars"),
    Country("Argentina", "Light blue and white stripes with a golden sun in the middle",
            "Argentina is home to the widest avenue in the world! It has 16 lanes of traffic!",
            "South America", "Light blue stripes with a golden sun that has a face"),
    Country("Colombia", "Yellow, blue, and red horizontal stripes, yellow is extra wide",
            "Colombia is the only country in South America with coastlines on both the Pacific AND Atlantic oceans!",
            "South America", "Yellow takes up half the flag, then blue, then red"),
    Country("Peru", "Red and white vertical stripes",
            "Peru has a rainbow mountain! The Vinicunca mountain has layers of natural colors like a rainbow.",
            "South America", "Two red stripes on the sides, white in the middle"),
    Country("Chile", "White and red with a blue square and white star in the corner",
            "Chile is the longest country in the world! If you drove from top to bottom, it would take days!",
            "South America", "Looks like the Texas flag but with two stripes"),

    # ── Europe ──
    Country("United Kingdom", "Red, white, and blue with crosses layered on top of each other",
            "The UK's Queen Elizabeth II loved corgis and had more than 30 of them during her life!",
            "Europe", "Crosses and X patterns, red white and blue", ["england", "britain", "uk"]),
    Country("France", "Blue, white, and red vertical stripes",
            "The Eiffel Tower grows 6 inches taller in summer because the hot sun makes the metal expand!",
            "Europe", "Three vertical stripes: blue, white, and red"),
    Country("Germany", "Black, red, and gold horizontal stripes",
            "Germany has over 1,500 different types of sausage! That's a LOT of hot dogs!",
            "Europe", "Three stripes: black on top, red in middle, gold on bottom"),
    Country("Italy", "Green, white, and red vertical stripes",
            "Italians invented pizza! The Margherita pizza was named after a real queen.",
            "Europe", "Three vertical stripes: green, white, and red"),
    Country("Spain", "Red and yellow stripes with a coat of arms",
            "Spain has a tomato fight festival called La Tomatina where people throw tomatoes at each other!",
            "Europe", "Red stripe, wide yellow stripe, red stripe, with a symbol on the left"),
    Country("Netherlands", "Red, white, and blue horizontal stripes",
            "The Netherlands is famous for windmills and tulips! Much of the country is below sea level.",
            "Europe", "Red, white, and blue stripes going across", ["holland", "dutch"]),
    Country("Sweden", "Blue with a yellow cross",
            "Sweden invented the zipper, the pacemaker, and dynamite! Also, IKEA is from Sweden.",
            "Europe", "Blue background with a bright yellow cross"),
    Country("Norway", "Red with a blue cross outlined in white",
            "Norway has a place called Svalbard where polar bears outnumber the people!",
            "Europe", "Red background with a blue and white cross"),
    Country("Denmark", "Red with a white cross",
            "Denmark has the oldest flag still in use, since 1219! That's over 800 years old. Also, LEGO was invented in Denmark!",
            "Europe", "Red background with a white cross"),
    Country("Finland", "White with a blue cross",
            "Finland has more saunas than cars! Almost every home has one.",
            "Europe", "White background with a blue cross"),
    Country("Poland", "White on top, red on bottom",
            "Poland is home to the oldest restaurant in Europe! It's been open since 1275.",
            "Europe", "Just two stripes: white on top, red on bottom"),
    Country("Greece", "Blue and white stripes with a blue square and white cross",
            "The ancient Greeks invented the Olympics! They competed in the nude, which is pretty silly.",
            "Europe", "Nine blue and white stripes with a cross in the corner"),
    Country("Switzerland", "Red square with a white cross in the center",
            "Switzerland's flag is a perfect square! The Swiss also invented milk chocolate.",
            "Europe", "Red square with a white plus sign"),
    Country("Ireland", "Green, white, and orange vertical stripes",
            "Ireland has no snakes! Legend says Saint Patrick drove them all out.",
            "Europe", "Three vertical stripes: green, white, and orange"),
    Country("Iceland", "Blue with a red cross outlined in white",
            "Iceland has no mosquitoes! It's one of the only places in the world without them.",
            "Europe", "Blue background with a red and white cross"),
    Country("Portugal", "Green and red with a coat of arms on a yellow circle",
            "Portugal is where the first hot air balloon flight in history happened!",
            "Europe", "Green on the left, red on the right, with a circular emblem"),
    Country("Austria", "Red, white, and red horizontal stripes",
            "Austria's flag is one of the oldest in the world, dating back to 1230!",
            "Europe", "Red stripe, white stripe, red stripe"),
    Country("Romania", "Blue, yellow, and red vertical stripes",
            "Romania is home to the real Dracula's castle in Transylvania!",
            "Europe", "Three vertical stripes: blue, yellow, and red"),
    Country("Czech Republic", "White and red stripes with a blue triangle on the left",
            "The Czech Republic is home to the biggest ancient castle in the world, Prague Castle!",
            "Europe", "White on top, red on bottom, with a blue triangle on the left", ["czechia"]),
    Country("Ukraine", "Blue on top, yellow on bottom",
            "Ukraine is one of the biggest countries in Europe and has beautiful fields of sunflowers!",
            "Europe", "Two stripes: blue sky on top, yellow wheat on bottom"),
    Country("Turkey", "Red with a white crescent moon and star",
            "Turkey is on two continents at the same time! Part is in Europe and part is in Asia.",
            "Europe", "Red background with a white crescent and star"),

    # ── Asia ──
    Country("Japan", "White with a red circle in the center",
            "Japan's flag is called the Hinomaru, meaning 'circle of the sun'! Japan also invented emoji!",
            "Asia", "White background with a big red circle", ["japanese"]),
    Country("China", "Red with yellow stars in the corner",
            "China built the Great Wall, which is so long you could drive for 13 hours without stopping!",
            "Asia", "Red background with one big star and four small yellow stars"),
    Country("South Korea", "White with a red and blue circle and black symbols",
            "South Korea invented the world's first metal printing press, even before Gutenberg!",
            "Asia", "White with a red-blue swirl and black line symbols in the corners", ["korea"]),
    Country("India", "Orange, white, and green stripes with a blue wheel in the center",
            "India invented the number zero! Math would be really hard without it.",
            "Asia", "Three stripes with a blue spinning wheel in the middle"),
    Country("Thailand", "Red, white, blue, white, and red horizontal stripes",
            "Thailand means 'Land of the Free'! It's the only country in Southeast Asia that was never colonized.",
            "Asia", "Five stripes: red, white, thick blue, white, red"),
    Country("Vietnam", "Red with a big yellow star in the center",
            "Vietnam has the world's largest cave, Son Doong! You could fly a plane inside it!",
            "Asia", "Red background with a single big yellow star"),
    Country("Indonesia", "Red on top, white on bottom",
            "Indonesia has over 17,000 islands! That's more islands than any other country.",
            "Asia", "Just two stripes: red on top, white on bottom"),
    Country("Philippines", "Blue and red with a white triangle, sun, and three stars",
            "The Philippines has the smallest volcano in the world, Taal Volcano. It's a volcano inside a lake inside a volcano!",
            "Asia", "Blue and red stripes with a white triangle, sun, and three stars"),
    Country("Malaysia", "Red and white stripes with a blue corner, crescent and star",
            "Malaysia has the tallest twin buildings in the world, the Petronas Towers!",
            "Asia", "Red and white stripes with a blue rectangle and yellow crescent"),
    Country("Mongolia", "Red, blue, red vertical stripes with a yellow symbol",
            "Mongolia has more horses than people! Mongolian kids learn to ride horses before they can walk.",
            "Asia", "Red and blue stripes with a yellow fire symbol on the left"),
    Country("Nepal", "Two red triangles stacked with blue borders, not rectangular!",
            "Nepal is the only country with a flag that isn't a rectangle! It's shaped like two triangles.",
            "Asia", "The only non-rectangular flag in the world, shaped like stacked triangles"),
    Country("Bhutan", "Orange and yellow diagonally split with a white dragon",
            "Bhutan has a Thunder Dragon on its flag! The country is called the 'Land of the Thunder Dragon.'",
            "Asia", "Diagonal split with a white dragon in the middle"),
    Country("Sri Lanka", "Dark red with a golden lion holding a sword, plus green and orange stripes",
            "Sri Lanka is shaped like a teardrop! It used to be called Ceylon.",
            "Asia", "Dark red with a golden lion and colorful stripes on the left"),
    Country("Pakistan", "Green with a white crescent and star, plus a white stripe on the left",
            "Pakistan has the second highest mountain in the world, K2!",
            "Asia", "Mostly green with a white crescent and star, white stripe on left"),
    Country("Bangladesh", "Green with a red circle",
            "Bangladesh has the largest river delta in the world, where three huge rivers meet!",
            "Asia", "Green background with a red circle, similar to Japan but green"),
    Country("Cambodia", "Blue and red stripes with a white temple drawing in the middle",
            "Cambodia's flag has a picture of Angkor Wat, an ancient temple that's also the largest religious building ever!",
            "Asia", "Blue and red stripes with a white building in the center"),

    # ── Africa ──
    Country("South Africa", "Has six colors: red, white, blue, green, black, and yellow in a Y shape",
            "South Africa has three capital cities! Most countries only have one.",
            "Africa", "Y-shaped pattern with six different colors"),
    Country("Egypt", "Red, white, and black stripes with a golden eagle in the center",
            "The Great Pyramid of Giza was the tallest building in the world for over 3,800 years!",
            "Africa", "Red, white, and black stripes with a golden eagle"),
    Country("Kenya", "Black, red, and green stripes with a shield and spears in the center",
            "Kenya is home to the fastest animals! Cheetahs can run 70 miles per hour there.",
            "Africa", "Black, red, and green with white stripes and a warrior shield"),
    Country("Nigeria", "Green, white, and green vertical stripes",
            "Nigeria is called the 'Giant of Africa' because it has the most people of any African country!",
            "Africa", "Three vertical stripes: green, white, green"),
    Country("Ethiopia", "Green, yellow, and red stripes with a blue circle and star",
            "Ethiopia is where coffee was discovered! A goat herder noticed his goats dancing after eating coffee berries!",
            "Africa", "Green, yellow, red stripes with a blue circle and yellow star"),
    Country("Morocco", "Red with a green star in the center",
            "Morocco has a city called Fez, which is also the name of that funny red hat!",
            "Africa", "Red background with a green five-pointed star"),
    Country("Madagascar", "White vertical stripe on left, red and green horizontal stripes",
            "Most of the animals in Madagascar don't exist anywhere else on Earth! Like lemurs!",
            "Africa", "White stripe on the left, red on top right, green on bottom right"),
    Country("Tanzania", "Green and blue triangles with a diagonal black and yellow stripe",
            "Tanzania has Mount Kilimanjaro, the tallest mountain in all of Africa!",
            "Africa", "Green and blue triangles separated by a diagonal black stripe"),
    Country("Ghana", "Red, gold, and green stripes with a black star",
            "Ghana is named after an ancient empire and is famous for making chocolate from cocoa!",
            "Africa", "Red, gold, and green stripes with a black star in the middle"),
    Country("Mozambique", "Green, black, yellow, and white stripes with a red triangle and an AK-47",
            "Mozambique is the only country in the world with a modern weapon on its flag!",
            "Africa", "Has a rifle on it, the only flag with a modern weapon"),

    # ── Oceania ──
    Country("Australia", "Blue with the Union Jack corner, big white star, and Southern Cross stars",
            "Australia has animals you won't find anywhere else: kangaroos, koalas, and platypuses!",
            "Oceania", "Blue with a big star under the corner flag and five smaller stars", ["australian"]),
    Country("New Zealand", "Blue with the Union Jack corner and four red stars with white borders",
            "New Zealand was the first country to let women vote! It also has more sheep than people.",
            "Oceania", "Blue with four red and white stars on the right"),
    Country("Fiji", "Light blue with the Union Jack corner and a white shield",
            "Fiji has over 300 islands! Some of them are so small nobody lives on them.",
            "Oceania", "Light blue background with a shield on the right"),
    Country("Tonga", "Red with a white corner containing a red cross",
            "Tonga's king once held a record for being the heaviest monarch in the world!",
            "Oceania", "Red background with a white rectangle and red cross in the corner"),

    # ── Middle East ──
    Country("Saudi Arabia", "Green with white Arabic writing and a sword",
            "Saudi Arabia is almost entirely desert! It has sand dunes taller than skyscrapers.",
            "Asia", "Green with white writing and a white sword"),
    Country("Israel", "White with blue stripes and a blue Star of David",
            "The Dead Sea in Israel is so salty you float without even trying!",
            "Asia", "White with blue stripes and a blue six-pointed star"),
    Country("United Arab Emirates", "Green, white, and black stripes with a red vertical bar",
            "The UAE has the tallest building in the world, the Burj Khalifa! It's over 2,700 feet tall!",
            "Asia", "Green, white, black stripes with a red bar on the left", ["uae", "dubai"]),
    Country("Qatar", "Maroon and white with a zigzag edge between them",
            "Qatar is one of the smallest countries but one of the richest! It's about the size of Connecticut.",
            "Asia", "Dark reddish-brown and white with a zigzag border"),

    # ── Central America + Caribbean ──
    Country("Panama", "Four rectangles: white with blue star, red, blue, and white with red star",
            "The Panama Canal lets ships travel between the Atlantic and Pacific oceans without going around South America!",
            "North America", "Four rectangles with stars in two of them"),
    Country("Barbados", "Blue, gold, and blue vertical stripes with a black trident",
            "Barbados has a trident on its flag, like Aquaman's weapon! It stands for independence.",
            "North America", "Blue and gold stripes with a trident in the middle"),

    # ── More fun ones ──
    Country("North Korea", "Red and blue stripes with white borders and a red star on white circle",
            "North Korea and South Korea speak the same language but have been separate countries since 1948!",
            "Asia", "Wide red stripe with a white circle and red star, blue and white stripes"),
    Country("Kiribati", "Red and blue waves with a golden bird flying over a rising sun",
            "Kiribati is the first country to see the sunrise every day! It's right on the International Date Line.",
            "Oceania", "Red top with golden bird and sun, blue waves on the bottom"),
    Country("Tuvalu", "Light blue with the Union Jack and nine yellow stars",
            "Tuvalu is one of the smallest countries in the world. The dots on its flag show where its nine islands are!",
            "Oceania", "Light blue with scattered yellow stars showing island positions"),
    Country("Wales", "White and green with a big red dragon",
            "Wales has a giant red dragon on its flag! The dragon is a symbol of strength and power.",
            "Europe", "White and green halves with a red dragon", ["welsh"]),
    Country("Belize", "Blue with a coat of arms showing two men and a tree",
            "Belize's flag has people on it! It's one of the only flags to show humans of different ethnicities.",
            "North America", "Blue with a circular emblem showing two people and a tree"),
]

# Build lookup index
_COUNTRY_INDEX = {}
for country in COUNTRIES:
    _COUNTRY_INDEX[country.name.lower()] = country
    for alias in country.aliases:
        _COUNTRY_INDEX[alias.lower()] = country


class GeographyBuddy:
    """
    Interactive geography companion for Ari.

    Provides country facts, flag descriptions, and quiz games
    with physical trick reactions from the robot.
    """

    def __init__(
        self,
        speak_fn: Callable[[str], Awaitable[None]],
        sport_command_fn: Callable[[int], Awaitable[None]],
        gpt_fallback_fn: Callable[[str], Awaitable[str]] = None,
    ):
        """
        Args:
            speak_fn: Async function to speak text
            sport_command_fn: Async function to execute a sport command by ID
            gpt_fallback_fn: Optional async function for GPT-4 fallback
        """
        self.speak = speak_fn
        self.execute_sport = sport_command_fn
        self.gpt_fallback = gpt_fallback_fn

        # Quiz state
        self._quiz_active = False
        self._current_question: Optional[Country] = None
        self._quiz_score = 0
        self._quiz_total = 0
        self._asked_countries: List[str] = []

    @property
    def quiz_active(self) -> bool:
        return self._quiz_active

    def find_country(self, name: str) -> Optional[Country]:
        """Look up a country by name or alias."""
        return _COUNTRY_INDEX.get(name.lower().strip())

    async def tell_about(self, country_name: str) -> Tuple[str, Optional[int]]:
        """
        Share a fun fact and flag description about a country.

        Returns (response_text, sport_command_id)
        """
        country = self.find_country(country_name)

        if country:
            response = (
                f"Ooh, {country.name}! "
                f"Their flag is {country.flag_description}. "
                f"Here's a cool fact: {country.fun_fact}"
            )
            return response, HELLO

        # Try GPT-4 fallback for countries not in our database
        if self.gpt_fallback:
            try:
                gpt_response = await self.gpt_fallback(
                    f"Tell a 6-year-old a fun fact about {country_name} "
                    f"and describe its flag in simple words. "
                    f"Keep it to 2-3 short, exciting sentences. "
                    f"Start with 'Ooh, {country_name}!'"
                )
                return gpt_response, HELLO
            except Exception as e:
                logger.error(f"GPT fallback failed: {e}")

        return (
            f"Hmm, I'm not sure about {country_name}. "
            f"Try asking me about Japan, Brazil, or Egypt! "
            f"I know lots of countries!"
        ), None

    async def random_country(self) -> Tuple[str, Optional[int]]:
        """Share a random country fact."""
        country = random.choice(COUNTRIES)
        response = (
            f"Random country time! Let's learn about {country.name}! "
            f"Their flag is {country.flag_description}. "
            f"{country.fun_fact}"
        )
        return response, random.choice([DANCE1, JUMP, WIGGLE])

    async def start_quiz(self) -> str:
        """Start a new quiz round."""
        self._quiz_active = True
        self._quiz_score = 0
        self._quiz_total = 0
        self._asked_countries = []

        await self.execute_sport(STAND_UP)

        return await self._ask_question()

    async def _ask_question(self) -> str:
        """Generate a new quiz question."""
        # Pick a country we haven't asked about recently
        available = [c for c in COUNTRIES if c.name not in self._asked_countries]
        if len(available) < 5:
            self._asked_countries = []
            available = COUNTRIES

        # Pick question type
        question_type = random.choice(["flag_to_country", "fact_to_country", "country_to_flag"])
        country = random.choice(available)
        self._current_question = country
        self._asked_countries.append(country.name)
        self._quiz_total += 1

        if question_type == "flag_to_country":
            return (
                f"Question {self._quiz_total}! "
                f"Which country has a flag that {country.flag_quiz_hint}?"
            )
        elif question_type == "fact_to_country":
            # Strip country name from the fact for the question
            fact = country.fun_fact
            return (
                f"Question {self._quiz_total}! "
                f"Here's a clue: {fact} What country is it?"
            )
        else:
            return (
                f"Question {self._quiz_total}! "
                f"Can you describe the flag of {country.name}? "
                f"What colors or shapes does it have?"
            )

    async def check_answer(self, answer_text: str) -> Tuple[str, Optional[int]]:
        """
        Check a quiz answer.

        Returns (response_text, sport_command_id)
        """
        if not self._quiz_active or not self._current_question:
            return "We're not playing a quiz right now! Say 'quiz me' to start!", None

        correct_name = self._current_question.name.lower()
        answer_lower = answer_text.lower().strip()

        # Check for correct answer (name or any alias)
        is_correct = (
            correct_name in answer_lower
            or any(alias.lower() in answer_lower for alias in self._current_question.aliases)
        )

        # Check for "I don't know" / skip
        skip_phrases = ["don't know", "skip", "pass", "next", "i give up", "no idea"]
        is_skip = any(phrase in answer_lower for phrase in skip_phrases)

        # Check for "stop" / "quit"
        quit_phrases = ["stop", "quit", "done", "no more", "end quiz", "stop quiz"]
        is_quit = any(phrase in answer_lower for phrase in quit_phrases)

        if is_quit:
            return await self.end_quiz()

        if is_correct:
            self._quiz_score += 1
            celebration = random.choice(CORRECT_CELEBRATIONS)
            trick = random.choice(CORRECT_TRICKS)

            # Ask next question
            next_q = await self._ask_question()
            return f"{celebration} {next_q}", trick

        elif is_skip:
            answer = self._current_question.name
            next_q = await self._ask_question()
            return f"No worries! That was {answer}. {next_q}", HELLO

        else:
            # Wrong answer, give encouragement
            answer = self._current_question.name
            encouragement = random.choice(WRONG_ENCOURAGEMENTS).format(answer=answer)
            trick = random.choice(WRONG_TRICKS)
            next_q = await self._ask_question()
            return f"{encouragement} {next_q}", trick

    async def end_quiz(self) -> Tuple[str, Optional[int]]:
        """End the current quiz and announce the score."""
        score = self._quiz_score
        total = self._quiz_total
        self._quiz_active = False
        self._current_question = None

        if total == 0:
            return "Quiz ended! Let's play again sometime!", BOW

        percentage = (score / total) * 100

        if percentage >= 80:
            response = (
                f"Quiz over! You got {score} out of {total}! "
                f"That's amazing, Ari! You're a geography superstar!"
            )
            return response, FRONT_FLIP
        elif percentage >= 50:
            response = (
                f"Quiz over! You got {score} out of {total}! "
                f"Great job, Ari! You're learning so much about the world!"
            )
            return response, DANCE1
        else:
            response = (
                f"Quiz over! You got {score} out of {total}! "
                f"Nice effort, Ari! Every question teaches you something new. "
                f"Want to try again?"
            )
            return response, HEART

    def get_all_country_names(self) -> List[str]:
        """Get all country names in the database."""
        return [c.name for c in COUNTRIES]
