"""
Guru Knowledge Base Module for Fido.
Searches the company's Guru knowledge base and returns answers
in the dog's personality.

Uses Guru's REST API:
  - Search cards for relevant content
  - Pass content through GPT to generate a natural answer in Fido's voice
  - Include source links so people can read the full card
"""

import requests
from requests.auth import HTTPBasicAuth
from openai import OpenAI

import config

# Guru API setup
GURU_BASE_URL = "https://api.getguru.com/api/v1"
guru_auth = None
openai_client = None


def _get_auth():
    """Get Guru API auth (lazy init so missing creds don't crash the bot)."""
    global guru_auth
    if guru_auth is None:
        if config.GURU_USER_EMAIL and config.GURU_API_TOKEN:
            guru_auth = HTTPBasicAuth(config.GURU_USER_EMAIL, config.GURU_API_TOKEN)
        else:
            return None
    return guru_auth


def _get_openai():
    """Get OpenAI client (lazy init)."""
    global openai_client
    if openai_client is None:
        openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
    return openai_client


def search_cards(query, max_results=3):
    """
    Search Guru for cards matching a query.

    Returns a list of dicts with: title, content (snippet), url
    """
    auth = _get_auth()
    if not auth:
        return []

    try:
        response = requests.post(
            f"{GURU_BASE_URL}/search/query",
            json={"searchTerms": query},
            auth=auth,
            timeout=10,
        )
        response.raise_for_status()
        results = response.json()

        cards = []
        for item in results[:max_results]:
            card = {
                "title": item.get("preferredPhrase", item.get("title", "Untitled")),
                "content": item.get("content", ""),
                "url": f"https://app.getguru.com/card/{item.get('slug', '')}",
            }
            # Trim content to a reasonable size for GPT context
            if len(card["content"]) > 2000:
                card["content"] = card["content"][:2000] + "..."
            cards.append(card)

        return cards

    except requests.exceptions.RequestException as e:
        print(f"[Guru] Search error: {e}")
        return []


def get_answer(question, user_name="someone"):
    """
    Search Guru for the question, then use GPT to generate a natural
    answer in Fido's voice based on what the cards say.

    Returns a formatted string ready to post in Slack.
    """
    cards = search_cards(question)

    if not cards:
        # No Guru results: fall back to GPT general knowledge
        # (but be honest that we couldn't find it in the knowledge base)
        return _gpt_fallback(question, user_name)

    # Build context from the card content
    context_parts = []
    sources = []
    for card in cards:
        context_parts.append(f"**{card['title']}**\n{card['content']}")
        sources.append(f"<{card['url']}|{card['title']}>")

    context = "\n\n---\n\n".join(context_parts)

    # Ask GPT to answer the question using the Guru content, in Fido's voice
    client = _get_openai()
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": (
                        f"You are {config.DOG_NAME}, a robot dog office companion at "
                        "All American Entertainment in Raleigh, NC. You're answering a "
                        "coworker's question using real company documentation from Guru.\n\n"
                        "Rules:\n"
                        "- Answer based ONLY on the provided documentation. Do not make things up.\n"
                        "- Keep your tone friendly, concise, and slightly witty (you're a robot dog).\n"
                        "- If the docs partially answer the question, say what you found and note what's missing.\n"
                        "- Keep it to 2-4 sentences unless the question needs more detail.\n"
                        "- Don't repeat the entire document; summarize the key points.\n"
                        "- End with a brief note about where they can read more (the source link)."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"[Question from {user_name}]: {question}\n\n"
                        f"Here is what I found in the Guru knowledge base:\n\n{context}"
                    ),
                },
            ],
            max_tokens=400,
            temperature=0.7,
        )
        answer = response.choices[0].message.content

        # Append source links
        source_line = " | ".join(sources)
        return f"{answer}\n\n:book: *Sources:* {source_line}"

    except Exception as e:
        print(f"[Guru] GPT error: {e}")
        return _format_raw_results(cards)


def _gpt_fallback(question, user_name):
    """
    No Guru results found. Use GPT to answer but be transparent about it.
    """
    client = _get_openai()
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": (
                        f"You are {config.DOG_NAME}, a robot dog office companion at "
                        "All American Entertainment. Someone asked a question and you "
                        "searched the company knowledge base but didn't find a matching document.\n\n"
                        "Give your best general answer, but let them know you couldn't find "
                        "an official company doc on this. Suggest they check Guru directly or "
                        "ask their manager if it's a policy question. Keep it brief and helpful."
                    ),
                },
                {
                    "role": "user",
                    "content": f"[Question from {user_name}]: {question}",
                },
            ],
            max_tokens=300,
            temperature=0.7,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"My knowledge circuits hit a snag. Try searching Guru directly, or ask me again in a sec. (Error: {e})"


def _format_raw_results(cards):
    """
    Fallback: if GPT fails, just show the raw card titles and links.
    """
    if not cards:
        return "I searched Guru but came up empty. Try rephrasing, or search Guru directly."

    lines = ["Here's what I found in Guru:\n"]
    for card in cards:
        lines.append(f"• <{card['url']}|{card['title']}>")

    return "\n".join(lines)


def is_knowledge_question(text_lower):
    """
    Check if a message looks like a company knowledge/policy question
    that should be routed through Guru instead of general GPT.
    """
    knowledge_keywords = [
        "policy", "pto", "vacation", "time off", "sick day", "sick leave",
        "expense", "reimbursement", "reimburse",
        "benefits", "health insurance", "dental", "vision", "401k",
        "handbook", "employee handbook",
        "onboarding", "new hire", "first day",
        "travel", "travel policy",
        "dress code", "what to wear",
        "parking", "office hours", "office address",
        "work from home", "wfh", "remote", "hybrid",
        "performance review", "review cycle",
        "payroll", "pay day", "direct deposit",
        "wellness", "gym", "fitness",
        "how do i", "how to submit", "where do i find",
        "what is our", "what's our", "whats our",
        "do we have", "does aae", "company policy",
        "goco", "guru",
    ]
    return any(kw in text_lower for kw in knowledge_keywords)
