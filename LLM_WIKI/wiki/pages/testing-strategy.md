---
title: "Testing Strategy"
created: 2026-08-29
updated: 2026-08-29
tags: [testing, pytest, django, mocks]
---

# Testing Strategy

## When to Use
- Writing new tests
- Running tests
- Debugging test failures
- Setting up test fixtures

## Setup
```bash
# Install test dependencies
pip install pytest pytest-django

# Run tests
python -m pytest tests/ -v

# Run specific file
python -m pytest tests/test_discord_logger.py -v
```

## Test Structure
```
tests/
├── __init__.py
├── conftest.py           # Shared fixtures
├── test_discord_logger.py
└── test_<module>.py
```

## Writing Tests

### Mocking External Services
```python
from unittest.mock import patch, MagicMock

@patch('notifier_app.discord_logger.requests.post')
def test_send_webhook(self, mock_post):
    mock_post.return_value = MagicMock(status_code=200)
    # Test code here
```

### Capturing Payloads
```python
def _capture_post(mock_requests_post):
    captured = [None]
    def _side_effect(url, json=None, **kwargs):
        captured[0] = json
        return MagicMock(status_code=200)
    mock_requests_post.side_effect = _side_effect
    return captured
```

### Testing Error Cases
```python
def test_handles_network_error(self):
    import requests
    mock_post.side_effect = requests.exceptions.ConnectionError("fail")
    result = logger.log("test")
    assert result is False
```

## Fixtures (conftest.py)
```python
@pytest.fixture
def settings_model():
    from notifier_app.models import GlobalSettings
    s, _ = GlobalSettings.objects.get_or_create(pk=1)
    s.discord_webhook_url = 'https://discord.com/api/webhooks/test/123'
    s.save()
    return s
```

## Best Practices
1. **Mock external APIs** — Never call real YouTube/Facebook/Discord
2. **Test edge cases** — Empty URLs, network failures, fallbacks
3. **Use descriptive names** — `test_fallback_to_plain_text_on_embed_failure`
4. **Keep tests independent** — Don't rely on test order
5. **Verify assertions** — Check both positive and negative cases

## Test Coverage
```bash
# With coverage
pip install pytest-cov
python -m pytest tests/ --cov=notifier_app
```
