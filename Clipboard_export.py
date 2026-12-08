import pyperclip
from sqlalchemy import text
from database import app, db, sanitize_table_name

def copy_serials_to_clipboard(batch_name):
    table_name = sanitize_table_name(batch_name)

    with app.app_context():
        rows = db.session.execute(text(f'SELECT serial_number FROM "{table_name}"')).fetchall()

    serials = [row[0] for row in rows if row[0]]
    pyperclip.copy(",".join(serials))
    return len(serials)