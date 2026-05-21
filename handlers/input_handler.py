"""Input Handler - no longer used for create operations (all button-based now)"""
from handlers.helpers import get_creds


async def process_input(waiting_for, text, user_id, context):
    """Legacy fallback - all operations are now button-based"""
    return "❌ Operasi tidak dikenali. Gunakan tombol menu."
