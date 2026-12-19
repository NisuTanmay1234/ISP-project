"""One Sarvam chat completion call, to check the key and SDK work.

Run: python3 scripts/sarvam_hello.py   (needs SARVAM_API_KEY in .env)
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agents.voice import load_dotenv  # the project's own .env reader

from sarvamai import SarvamAI

load_dotenv()
client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])
reply = client.chat.completions(
    model="sarvam-105b",
    messages=[{"role": "user", "content": "Say hello in Hindi and English, in one short line."}],
)
print(reply.choices[0].message.content)
