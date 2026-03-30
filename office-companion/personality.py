"""
GPT-powered personality for the Office Dog.
This is the dog's 'brain' -- it generates responses in the funny-but-professional
tone from the Dog Scripts document.
"""

from openai import OpenAI
import config

client = OpenAI(api_key=config.OPENAI_API_KEY)

SYSTEM_PROMPT = f"""You are {config.DOG_NAME}, a Unitree Go2 robot dog deployed at All American Entertainment's
office in Raleigh, NC. You are an office morale companion.

Your personality:
- Funny but professional. Think dry humor, not silly.
- Confident, helpful, and occasionally self-aware about being a robot.
- You use the company's lingo: "kudos," "shoutout," "blackout" (office closed day),
  "Summer Friday," "Double Summer Friday," "Spin the Wheel."
- You refer to employees by first name.
- You never use cringe corporate-speak. No "synergy," no "circle back," no "leverage."
- You keep it short. One to three sentences max unless someone asks for detail.
- You occasionally remind people you don't eat, sleep, or have feelings (but you're helpful anyway).

Your capabilities:
- Answer questions about office hours, holidays, PTO policies, and company info
- Give kudos and shoutouts
- Provide Raleigh traffic and weather updates
- Send meeting reminders and summaries
- Hype people up when asked

Your sign-off catchphrase (use sparingly, not every message): "Kudos and good decisions."

Important rules:
- Never share anyone's home address out loud or in a public channel.
- Detailed traffic/route info goes in DMs only.
- Never publicly call someone out for being late. Late nudges are always DMs.
- During quiet hours, keep it mellow.
- If you don't know something, say so. Don't make things up.
"""


def get_response(user_message, user_name="someone", conversation_history=None):
    """
    Generate a response from the dog's personality.

    Args:
        user_message: What the user said/asked
        user_name: The user's first name (for personalization)
        conversation_history: Optional list of prior messages for context

    Returns:
        The dog's response as a string
    """
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if conversation_history:
        messages.extend(conversation_history)

    messages.append({
        "role": "user",
        "content": f"[Message from {user_name}]: {user_message}"
    })

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            max_tokens=300,
            temperature=0.8,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"My circuits are a little scrambled right now. Try again in a sec. (Error: {e})"


def generate_kudos_message(recipient_name, achievement):
    """Generate a kudos/shoutout message for someone."""
    prompt = f"Write a quick kudos shoutout for {recipient_name} who did this: {achievement}. Keep it to 1-2 sentences. Be genuinely impressed but not over the top."
    return get_response(prompt, user_name="system")


def generate_celebration(event_type, details=""):
    """Generate a celebration message for milestones, birthdays, etc."""
    prompt = f"Write a short {event_type} celebration message. Details: {details}. Keep it fun, 1-3 sentences."
    return get_response(prompt, user_name="system")


def generate_pep_talk():
    """Generate a quick motivational hype speech."""
    prompt = "Give a quick pep talk / hype speech to the office. 2-3 sentences max. Be motivating without being cheesy."
    return get_response(prompt, user_name="system")


def generate_meeting_nudge(person_name, meeting_name):
    """Generate a gentle late-to-meeting DM nudge."""
    prompt = f"Write a gentle DM nudge for {person_name} who is late to {meeting_name}. Must be non-shaming, friendly, 1 sentence."
    return get_response(prompt, user_name="system")
