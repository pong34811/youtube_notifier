---
title: "Django Development"
created: 2026-08-29
updated: 2026-08-29
tags: [django, development, patterns]
---

# Django Development

## When to Use
- Adding new views or models
- Modifying admin interface
- Creating templates
- Working with Django ORM

## Project Structure
```
youtube_notifier/
├── notifier_app/          # Main app
│   ├── models.py          # Data models
│   ├── views.py           # View functions
│   ├── admin.py           # Admin configuration
│   ├── discord_logger.py  # Discord integration
│   ├── facebook_poster.py # Facebook integration
│   ├── monitor.py         # Background monitoring
│   └── templates/         # HTML templates
├── youtube_api/           # YouTube API app
└── youtube_notifier/      # Project settings
```

## Key Patterns

### Singleton Settings
```python
class GlobalSettings(models.Model):
    def save(self, *args, **kwargs):
        if not self.pk and GlobalSettings.objects.exists():
            existing = GlobalSettings.objects.first()
            self.pk = existing.pk
        super().save(*args, **kwargs)

    @classmethod
    def get_settings(cls):
        settings, _ = cls.objects.get_or_create(pk=1)
        return settings
```

### Admin Customization
```python
@admin.register(GlobalSettings)
class GlobalSettingsAdmin(admin.ModelAdmin):
    change_form_template = 'admin/custom_change_form.html'

    def get_urls(self):
        custom_urls = [
            path('custom-action/', self.admin_view(self.custom_view)),
        ]
        return custom_urls + super().get_urls()
```

### Background Threads
```python
import threading

class YouTubeMonitor:
    def __init__(self):
        self._stop_event = threading.Event()
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)
```

## Running Development Server
```bash
python manage.py runserver 0.0.0.0:8888
```

## Common Commands
```bash
# Create superuser
python manage.py createsuperuser

# Shell
python manage.py shell

# Check for issues
python manage.py check
```
