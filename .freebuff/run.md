# Run Doc — YouTube Notifier Django Dev Server

## How to reproduce uncommitted artifacts

1. Install Python dependencies:
   ```
   pip install -r requirements.txt
   ```

2. Run Django migrations (may need makemigrations first if models changed):
   ```
   python manage.py makemigrations
   python manage.py migrate
   ```

3. Load initial fixture data (optional, for pre-configured channels):
   ```
   python manage.py loaddata notifier_app/fixtures/initial_data.json
   ```

## How to run the server

Start the Django development server on a free port (default 8888):

```
python manage.py runserver 0.0.0.0:8888
```

The server will be available at `http://127.0.0.1:8888/`.

- Home page: `/`
- Django admin: `/admin/` (login required)
- Default admin credentials from fixture: `admin` / `admin` (if loaded)
