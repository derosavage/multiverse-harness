# TODO - Harness Dashboard Assembly

- [ ] Create `harness_dashboard/` directory structure matching `structure.txt`.
- [ ] Move/port Python modules into `harness_dashboard/services/`:
  - [ ] `channel monitor.py` -> `services/channel_monitor.py`
  - [ ] `session manager.py` -> `services/session_manager.py`
  - [ ] `healthchecker.py` -> `services/health_checker.py`
  - [ ] Add `services/__init__.py`.
- [ ] Create `harness_dashboard/app.py` and `harness_dashboard/config.py` wired to the new package layout.
- [ ] Create `harness_dashboard/templates/` and copy `base.html` + `index.html`.
- [ ] Add minimal missing templates: `chat.html`, `sessions.html`, `channels.html`, `config.html`, `health.html`.
- [ ] Add minimal static assets: `static/css/style.css`, `static/js/dashboard.js`.
- [ ] Create `harness_dashboard/requirements.txt` from `requirements .sty`.
- [ ] Install dependencies and run `python harness_dashboard/app.py`.
- [ ] Fix any remaining runtime import/template errors.

