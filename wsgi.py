from dotenv import load_dotenv

load_dotenv()

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Local development only. In production, run with gunicorn:
    #   gunicorn -w 4 -b 0.0.0.0:8000 wsgi:app
    app.run(debug=False, host="127.0.0.1", port=5000)
