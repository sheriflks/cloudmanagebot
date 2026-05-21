"""Shared helpers for handlers"""
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from database import CredentialStore

B = lambda t, d: Btn(t, callback_data=d)
G = lambda btns, c=2: InlineKeyboardMarkup([btns[i:i+c] for i in range(0, len(btns), c)])
HOME = InlineKeyboardMarkup([[Btn("← Menu", callback_data="home")]])


def get_creds(user_id: int, provider: str) -> dict:
    creds = CredentialStore.get_credentials(user_id, provider)
    if not creds:
        raise NoCreds(provider)
    return creds


class NoCreds(Exception):
    def __init__(self, provider):
        self.provider = provider
        super().__init__(f"No API key configured for *{provider.upper()}*.")
