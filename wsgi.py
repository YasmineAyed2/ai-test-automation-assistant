"""Entry point.

Production:   gunicorn --workers 1 --timeout 600 wsgi:app
Development:  python wsgi.py
"""

import os

from spec_generator import create_app

app = create_app(warm_up=True)

if __name__ == "__main__":
    # use_reloader=False: the reloader would start a second MCP subprocess.
    app.run(
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "0") == "1",
        use_reloader=False,
    )
