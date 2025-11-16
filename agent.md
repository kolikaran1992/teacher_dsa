# Project Overview

This project is an auto-initialized Python template managed by Poetry. It
provides a clean structure for configuration management using Dynaconf, along
with support libraries like Jinja2 and pytz.

## 📁 Project Structure

```
project_root/
│
├── pyproject.toml
├── README.md
│
├── teacher_dsa/                      # Main Python package
│   ├── __init__.py
│   ├── omniconf.py                   # Dynaconf config loader
│   │
│   ├── settings_file/
│   │   └── settings.toml             # Dynaconf settings
│   │
│   ├── dsa_mcp_server.py             # <-- MCP server for DSA Bible
│   │
│   └── database/
│       ├── __init__.py
│       ├── config.py                 # get_engine(), get_session(), Base
│       ├── models.py                 # DSA tables: Pattern, Kata, Attempt, Mistake
│       ├── manager.py                # DBManager (generic DB ops)
│       └── dsa_repository.py         # All DSA helper functions
│
└── tests/                            # Unit tests
```

## ✅ What Each File Does

### `teacher_dsa/omniconf.py`
- Central config loader for the entire project
- Loads `settings.toml`
- Injects useful Jinja variables (`now`, timezone helpers)
- Sets base paths and timestamp values
- ✅ Initializes a global logger available across the project

To log messages:

```python
from teacher_dsa.omniconf import logger
logger.info("This is a log message")
```

### `teacher_dsa/settings_file/settings.toml`
- Contains default configuration values
- Uses Jinja2 templating inside Dynaconf
- Includes `logger_name` which is set to the project root name

Example:
```
[default]
now_iso = "@jinja {{this._get_now_iso(this.tz)}}"
start_ts = "@jinja {{this._get_start_ts(this.tz)}}"
tz = "Asia/Kolkata"
logger_name = "teacher_dsa"
base_data_path = "@jinja {{this.home_dir}}/Data/TEACHER_DSA"
```

If an AI agent needs to modify configuration behavior, it should edit:
- `teacher_dsa/omniconf.py` for logic or environment variable handling
- `teacher_dsa/settings_file/settings.toml` for changing configuration defaults

## 🔧 Extending the Project
- Add new settings in `teacher_dsa/settings_file/settings.toml`
- Add new Python modules inside `teacher_dsa/`
- Add tests inside `tests/`
