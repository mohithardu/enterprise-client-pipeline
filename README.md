# 🚀 Tech Lead Discovery & Outreach Pipeline

An automated Python & HTML dashboard pipeline that parses public tech hiring feeds (Hacker News Who is Hiring), classifies engineering roles by stack (`Database & SQL`, `Mobile & Sync`, `Full-Stack & Cloud`), and organizes outreach drafts in a dark-glass local dashboard.

## ✨ Features
- **Automated Feed Parsing**: Fetches public Hacker News hiring threads via the Algolia HN API and extracts role, location, remote status, and contact info.
- **Stack Classification**: Categorizes leads across Database/SQL, Mobile/Sync, and Full-Stack/Cloud tracks.
- **Interactive Dashboard**: Searchable, filterable dashboard (`index.html` / `leads_dashboard.html`) with CSV export and editable pitch modal.
- **Local Status Tracking**: Tracks lead outreach statuses (`Not Contacted`, `Contacted`, `In Conversation`, `Deal Won`) in browser `localStorage`.

## 🌐 Live Web App
👉 **[https://mohithardu.github.io/enterprise-client-pipeline/](https://mohithardu.github.io/enterprise-client-pipeline/)**

## ⚙️ Local Usage
```bash
pip install -r requirements.txt
python lead_harvester.py
```
Configure `mail_config.json` with your own SMTP/IMAP credentials before running `auto_mail_agent.py` or `autonomous_worker.py`.
