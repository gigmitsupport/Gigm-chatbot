# GIGM India Chatbot

A website chatbot for GIGM India Garment Machines Pvt Ltd (https://www.gigmindia.com).

## Features
- Logo in the header and as the bot avatar
- Tap-to-choose buttons, typing indicator, restart button, mobile and dark-mode friendly
- Product enquiry for G-Relax Pro, G-Loader Adv, G-Spreader Auto, G-Relax Standard
- Step-by-step quotation request, saved in SQLite
- Service request flow (machine, issue, phone), saved in SQLite
- Free-text understanding (keyword matching with typo tolerance)
- Admin dashboard at /admin with CSV export

## Project structure
```
gigm-chatbot/
  app.py                 Flask backend (routes, intent matching, database)
  requirements.txt
  data/knowledge.json    Products, FAQs, contact details (edit this to change answers)
  templates/index.html   Chat page
  templates/admin.html   Admin dashboard
  static/css/style.css
  static/js/chat.js      Chat logic
  static/img/logo.svg    Placeholder logo
```

## How to run (VS Code)
1. Install Python 3.9 or newer.
2. Open the folder in VS Code and open a terminal.
3. Create and activate a virtual environment:
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
   - Mac/Linux: `python3 -m venv venv` then `source venv/bin/activate`
4. Install Flask: `pip install -r requirements.txt`
5. Start the app: `python app.py`
6. Open http://127.0.0.1:5000 for the chatbot.
7. Open http://127.0.0.1:5000/admin for the dashboard.
   Default login: admin / gigm123. Change it by setting ADMIN_USER and ADMIN_PASS environment variables.

## Add the real GIGM logo
1. Save the logo as `static/img/logo.png`.
2. In `templates/index.html`, change the header image and favicon paths from `logo.svg` to `logo.png`.

## Add or edit answers
Edit `data/knowledge.json`:
- `products`: machine names, descriptions and page links
- `intents`: keywords and the reply for each topic
- `issues`: service problem choices

## Embed in the company website
Add this to any page of the site, replacing the address with where the app is hosted:
```html
<iframe src="https://YOUR-HOST/" style="position:fixed;bottom:16px;right:16px;width:380px;height:600px;border:0;border-radius:12px;box-shadow:0 4px 24px rgba(0,0,0,.3)"></iframe>
```

## Ideas for next steps
- Email or WhatsApp notification for new quotation requests
- Hindi and Kannada replies
- Replace keyword matching with an LLM or TF-IDF model
- Deploy on a host such as PythonAnywhere or Render
