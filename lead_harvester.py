import requests
import html
import re
import json
import os
from datetime import datetime

PORTFOLIO_URL = "https://mohithardu.github.io"

CASE_STUDIES = {
    "database": {
        "title": "Full-Stack & Database Engineering (PostgreSQL / MySQL / Prisma)",
        "summary": "Designing normalized relational schemas, REST APIs, and full-stack data workflows using PostgreSQL, MySQL, Prisma ORM, and Node.js.",
        "pitch_template": (
            "Hi {company} team,\n\n"
            "Saw your post on HN regarding your backend/database engineering needs ({role_snippet}).\n\n"
            "I build full-stack web and database-backed applications using PostgreSQL, MySQL, Prisma ORM, Express.js, and React, "
            "and I would love to share my portfolio projects and discuss how I can contribute to your engineering team.\n\n"
            "Portfolio: https://mohithardu.github.io\n"
            "GitHub: https://github.com/mohithardu\n\n"
            "Best regards,\n"
            "Mohit Kumar\n"
            "Full-Stack & Software Developer\n"
            "LinkedIn: https://www.linkedin.com/in/mohit-kumar-353b03405/"
        )
    },
    "mobile_sync": {
        "title": "Cross-Platform Web & Android Application Engineering",
        "summary": "Building responsive web dashboards, PWA offline workflows, and Android-ready management applications.",
        "pitch_template": (
            "Hi {company} team,\n\n"
            "Noticed your engineering post on HN ({role_snippet}).\n\n"
            "I develop responsive web applications, PWA dashboards, and client-server workflows with JavaScript, React, Node.js, and Android wrappers.\n\n"
            "Happy to share my recent repositories and walk through my work if you are reviewing developer profiles.\n\n"
            "Portfolio: https://mohithardu.github.io\n"
            "GitHub: https://github.com/mohithardu\n\n"
            "Best regards,\n"
            "Mohit Kumar\n"
            "Full-Stack & Software Developer\n"
            "LinkedIn: https://www.linkedin.com/in/mohit-kumar-353b03405/"
        )
    },
    "architecture_ai": {
        "title": "Full-Stack Web & AI-Assisted Workflow Automation",
        "summary": "Building full-stack TypeScript/React and Node.js applications with AI integrations, Swagger APIs, and automated scheduling.",
        "pitch_template": (
            "Hi {company} team,\n\n"
            "Came across your HN post about {company}'s engineering stack ({role_snippet}).\n\n"
            "I build full-stack TypeScript/React/Node.js applications and AI-assisted productivity and automation pipelines. "
            "I'd appreciate the chance to connect and share my GitHub work.\n\n"
            "Portfolio: https://mohithardu.github.io\n"
            "GitHub: https://github.com/mohithardu\n\n"
            "Best regards,\n"
            "Mohit Kumar\n"
            "Full-Stack & Software Developer\n"
            "LinkedIn: https://www.linkedin.com/in/mohit-kumar-353b03405/"
        )
    }
}

def clean_html(raw_html):
    if not raw_html:
        return ""
    text = html.unescape(raw_html)
    text = re.sub(r'<p>', '\n\n', text)
    text = re.sub(r'<[^>]+>', ' ', text)
    return text.strip()

def parse_header(line):
    # Standard HN hiring format: Company | Role | Location | Remote? | Compensation / URL
    parts = [p.strip() for p in line.split('|')]
    company = parts[0] if len(parts) > 0 else "Unknown"
    role = parts[1] if len(parts) > 1 else ""
    location = parts[2] if len(parts) > 2 else ""
    remote_info = " | ".join(parts[3:]) if len(parts) > 3 else ""
    
    # Clean company name
    company = re.sub(r'https?://[^\s]+', '', company).strip()
    company = re.sub(r'\([^\)]+\)', '', company).strip() # remove parentheticals like (YC W24)
    
    # If the first token looks like a location or status rather than company name
    lower_c = company.lower()
    if lower_c.startswith(('location:', 'remote:', 'hiring:', 'part-time', 'contract', 'freelance')) or len(company) < 2:
        for p in parts[1:]:
            p_clean = re.sub(r'https?://[^\s]+', '', p).strip()
            p_clean = re.sub(r'\([^\)]+\)', '', p_clean).strip()
            if p_clean and not p_clean.lower().startswith(('location:', 'remote:', 'hiring:', 'part-time', 'contract', 'full-time', 'senior', 'lead', 'engineer')):
                company = p_clean
                break
                
    return company.strip(' -|,:'), role.strip(' -|,:'), location.strip(' -|,:'), remote_info.strip(' -|,:')

def classify_lead(text):
    text_lower = text.lower()
    
    # Match keywords
    db_keywords = ['postgres', 'postgresql', 'sql', 'mysql', 'database', 'datastore', 'etl', 'query', 'indexing', 'warehouse', 'snowflake', 'bigquery', 'timescale', 'redis', 'cassandra']
    mobile_keywords = ['mobile', 'sync', 'offline', 'flutter', 'react native', 'android', 'ios', 'field', 'realtime', 'websocket', 'socket', 'client-server']
    arch_keywords = ['backend', 'distributed', 'scale', 'microservice', 'cloud', 'aws', 'gcp', 'docker', 'kubernetes', 'k8s', 'automation', 'pipeline', 'workflow', 'devops', 'infrastructure', 'agent', 'architecture']
    
    db_score = sum(1 for kw in db_keywords if kw in text_lower)
    mobile_score = sum(1 for kw in mobile_keywords if kw in text_lower)
    arch_score = sum(1 for kw in arch_keywords if kw in text_lower)
    
    if db_score >= mobile_score and db_score >= arch_score and db_score > 0:
        return "database", db_score
    elif mobile_score >= arch_score and mobile_score > 0:
        return "mobile_sync", mobile_score
    elif arch_score > 0:
        return "architecture_ai", arch_score
    else:
        return "architecture_ai", 1

def harvest_hiring_threads(limit_threads=2):
    search_url = "https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&query=Ask%20HN:%20Who%20is%20hiring"
    headers = {"User-Agent": "MohitLeadHarvester/1.0"}
    
    print("[*] Fetching latest hiring threads...")
    res = requests.get(search_url, headers=headers, timeout=15)
    hits = res.json().get("hits", [])
    
    leads = []
    seen_companies = set()
    
    for hit in hits[:limit_threads]:
        story_id = hit["objectID"]
        story_title = hit["title"]
        print(f"[*] Processing thread {story_id}: {story_title}...")
        
        item_url = f"https://hn.algolia.com/api/v1/items/{story_id}"
        item_res = requests.get(item_url, headers=headers, timeout=20)
        children = item_res.json().get("children", [])
        print(f"    Found {len(children)} company comments.")
        
        for c in children:
            raw_text = c.get("text") or ""
            text = clean_html(raw_text)
            if not text or len(text) < 60:
                continue
                
            lines = [l.strip() for l in text.split('\n') if l.strip()]
            header_line = lines[0] if lines else ""
            
            company, role, location, extra = parse_header(header_line)
            if not company or company.lower() in ["hi", "hello", "we are", "unknown"] or len(company) > 50:
                # fallback extraction
                first_word = header_line.split()[0] if header_line else "Tech Startup"
                company = first_word.strip(' |,:()')
            
            comp_key = company.lower()
            if comp_key in seen_companies or len(comp_key) < 2:
                continue
            
            # Extract emails
            raw_emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', text)
            valid_emails = []
            for e in raw_emails:
                e_clean = e.rstrip('.,;:')
                if not e_clean.endswith(('.png', '.jpg', '.jpeg', '.gif', '.svg')) and '@' in e_clean:
                    valid_emails.append(e_clean)
            
            # Extract links
            urls = re.findall(r'https?://[^\s<>"]+', text)
            # Remove HN comment links or markdown links
            filtered_urls = [u for u in urls if "news.ycombinator.com" not in u and not u.endswith(('.png', '.jpg'))]
            
            # Classify problem category
            category, score = classify_lead(text)
            case_study = CASE_STUDIES[category]
            
            # Check remote status
            is_remote = bool(re.search(r'\b(remote|anywhere|global|worldwide|wfh|telecommute|distributed)\b', text, re.I))
            is_contract = bool(re.search(r'\b(contract|consultant|consulting|part-time|freelance|advisory|hourly)\b', text, re.I))
            
            # Formulate role snippet for pitch
            role_snippet = role if role else (lines[1][:60] if len(lines) > 1 else "engineering architecture")
            role_snippet = re.sub(r'[\r\n\t]', ' ', role_snippet).strip()
            
            # Generate custom pitch
            custom_pitch = case_study["pitch_template"].format(
                company=company,
                role_snippet=role_snippet
            )
            
            lead_entry = {
                "id": f"lead_{len(leads)+1}",
                "company": company,
                "role": role if role else "Engineering / Architecture Role",
                "location": location if location else "Remote",
                "is_remote": is_remote,
                "is_contract_friendly": is_contract,
                "emails": valid_emails,
                "primary_email": valid_emails[0] if valid_emails else None,
                "urls": filtered_urls[:3],
                "primary_url": filtered_urls[0] if filtered_urls else None,
                "category": category,
                "category_title": case_study["title"],
                "relevance_score": score,
                "pitch_subject": f"Quick question on {company}'s backend & architecture roadmap",
                "pitch_body": custom_pitch,
                "raw_snippet": text[:350] + ("..." if len(text) > 350 else ""),
                "status": "Not Contacted",
                "discovered_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "source": story_title
            }
            
            seen_companies.add(comp_key)
            leads.append(lead_entry)
            
    # Sort leads: direct email first, then contract friendly, then score
    leads.sort(key=lambda x: (
        1 if x["primary_email"] else 0,
        1 if x["is_contract_friendly"] else 0,
        1 if x["is_remote"] else 0,
        x["relevance_score"]
    ), reverse=True)
    
    return leads

def generate_html_dashboard(leads, output_path):
    leads_json = json.dumps(leads, indent=2)
    
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Mohit Kumar | Tech Lead Discovery Engine</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
  <style>
    body {{
      background: radial-gradient(circle at 15% 15%, #0f172a 0%, #030712 100%);
      color: #f3f4f6;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }}
    .glass-card {{
      background: rgba(17, 24, 39, 0.7);
      backdrop-filter: blur(16px);
      -webkit-backdrop-filter: blur(16px);
      border: 1px solid rgba(255, 255, 255, 0.08);
      box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5);
    }}
    .badge-email {{
      background: rgba(16, 185, 129, 0.15);
      border: 1px solid rgba(16, 185, 129, 0.4);
      color: #34d399;
    }}
    .badge-remote {{
      background: rgba(59, 130, 246, 0.15);
      border: 1px solid rgba(59, 130, 246, 0.4);
      color: #60a5fa;
    }}
    .badge-category {{
      background: rgba(168, 85, 247, 0.15);
      border: 1px solid rgba(168, 85, 247, 0.4);
      color: #c084fc;
    }}
  </style>
</head>
<body class="min-h-screen p-6 md:p-10">

  <!-- Header Section -->
  <header class="max-w-7xl mx-auto mb-8 flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-gray-800 pb-6">
    <div>
      <div class="flex items-center gap-3">
        <span class="h-3 w-3 rounded-full bg-emerald-500 animate-ping"></span>
        <span class="text-xs uppercase tracking-widest text-emerald-400 font-bold">Autonomous Client Pipeline Active</span>
      </div>
      <h1 class="text-3xl font-extrabold tracking-tight mt-1 text-white">Stealth Client Acquisition Engine</h1>
      <p class="text-sm text-gray-400 mt-1">Direct Founder/CTO Leads from Global Startups with Pre-Engineered Value Pitches</p>
    </div>

    <!-- Quick Stats -->
    <div class="flex items-center gap-4">
      <div class="glass-card px-4 py-2 rounded-xl text-center">
        <div class="text-xs text-gray-400">Total Leads</div>
        <div class="text-xl font-bold text-white" id="stat-total">{len(leads)}</div>
      </div>
      <div class="glass-card px-4 py-2 rounded-xl text-center">
        <div class="text-xs text-emerald-400">Direct Emails</div>
        <div class="text-xl font-bold text-emerald-300" id="stat-emails">{sum(1 for l in leads if l['primary_email'])}</div>
      </div>
      <div class="glass-card px-4 py-2 rounded-xl text-center">
        <div class="text-xs text-blue-400">Remote Worldwide</div>
        <div class="text-xl font-bold text-blue-300" id="stat-remote">{sum(1 for l in leads if l['is_remote'])}</div>
      </div>
    </div>
  </header>

  <!-- Filter & Controls Toolbar -->
  <div class="max-w-7xl mx-auto mb-8 grid grid-cols-1 md:grid-cols-12 gap-4">
    <!-- Search Box -->
    <div class="md:col-span-5 relative">
      <i class="fa-solid fa-search absolute left-4 top-3.5 text-gray-400"></i>
      <input type="text" id="searchInput" placeholder="Search company, tech keyword (postgres, python, sync)..." 
             class="w-full pl-11 pr-4 py-2.5 rounded-xl bg-gray-900 border border-gray-800 text-sm text-white focus:outline-none focus:border-indigo-500 transition-all">
    </div>

    <!-- Filter Tabs -->
    <div class="md:col-span-7 flex flex-wrap items-center gap-2">
      <button onclick="setFilter('all')" id="btn-all" class="px-3.5 py-2 rounded-lg text-xs font-semibold bg-indigo-600 text-white">All Leads</button>
      <button onclick="setFilter('has_email')" id="btn-has_email" class="px-3.5 py-2 rounded-lg text-xs font-semibold bg-gray-900 border border-gray-800 text-gray-300 hover:bg-gray-800">✉️ Direct Email</button>
      <button onclick="setFilter('database')" id="btn-database" class="px-3.5 py-2 rounded-lg text-xs font-semibold bg-gray-900 border border-gray-800 text-gray-300 hover:bg-gray-800">🗄️ Database & SQL</button>
      <button onclick="setFilter('mobile_sync')" id="btn-mobile_sync" class="px-3.5 py-2 rounded-lg text-xs font-semibold bg-gray-900 border border-gray-800 text-gray-300 hover:bg-gray-800">📱 Mobile & Sync</button>
      <button onclick="setFilter('architecture_ai')" id="btn-architecture_ai" class="px-3.5 py-2 rounded-lg text-xs font-semibold bg-gray-900 border border-gray-800 text-gray-300 hover:bg-gray-800">☁️ Cloud & AI</button>
      <button onclick="exportCSV()" class="ml-auto px-3.5 py-2 rounded-lg text-xs font-semibold bg-gray-800 hover:bg-gray-700 text-white flex items-center gap-1.5"><i class="fa-solid fa-download"></i> Export CSV</button>
    </div>
  </div>

  <!-- Leads Grid -->
  <main class="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-6" id="leadsGrid">
    <!-- Injected by JavaScript -->
  </main>

  <!-- Pitch Modal -->
  <div id="pitchModal" class="fixed inset-0 bg-black/80 backdrop-blur-md hidden z-50 flex items-center justify-center p-4">
    <div class="glass-card max-w-2xl w-full rounded-2xl p-6 relative border border-gray-700">
      <button onclick="closeModal()" class="absolute top-4 right-4 text-gray-400 hover:text-white text-xl">&times;</button>
      <div class="flex items-center gap-2 mb-2">
        <span class="text-xs uppercase tracking-wider text-indigo-400 font-bold" id="modalCategory">Pitch Template</span>
      </div>
      <h3 class="text-xl font-bold text-white mb-1" id="modalCompany">Company Pitch</h3>
      <p class="text-xs text-gray-400 mb-4" id="modalSubject">Subject: </p>

      <textarea id="modalBody" rows="12" class="w-full p-4 rounded-xl bg-gray-950 border border-gray-800 text-gray-200 text-sm font-mono focus:outline-none focus:border-indigo-500"></textarea>

      <div class="mt-4 flex items-center justify-between">
        <span id="copyStatus" class="text-xs text-emerald-400 opacity-0 transition-opacity">Copied to clipboard!</span>
        <div class="flex items-center gap-3">
          <button onclick="copyModalPitch()" class="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold flex items-center gap-2">
            <i class="fa-regular fa-copy"></i> Copy Pitch
          </button>
          <a id="modalGmail" href="#" target="_blank" class="px-4 py-2 rounded-xl bg-gradient-to-r from-red-600 to-amber-600 hover:from-red-500 hover:to-amber-500 text-white text-sm font-bold flex items-center gap-2">
            <i class="fa-solid fa-bolt"></i> Send via Gmail
          </a>
        </div>
      </div>
    </div>
  </div>

  <script>
    const LEADS_DATA = {leads_json};
    let currentFilter = 'all';
    let searchQuery = '';
    
    // Status tracker in localStorage
    const savedStatuses = JSON.parse(localStorage.getItem('mohit_lead_statuses') || '{{}}');

    function updateLeadStatus(leadId, newStatus) {{
      savedStatuses[leadId] = newStatus;
      localStorage.setItem('mohit_lead_statuses', JSON.stringify(savedStatuses));
      renderLeads();
    }}

    function setFilter(filter) {{
      currentFilter = filter;
      document.querySelectorAll('[id^="btn-"]').forEach(btn => {{
        btn.className = "px-3.5 py-2 rounded-lg text-xs font-semibold bg-gray-900 border border-gray-800 text-gray-300 hover:bg-gray-800";
      }});
      document.getElementById('btn-' + filter).className = "px-3.5 py-2 rounded-lg text-xs font-semibold bg-indigo-600 text-white";
      renderLeads();
    }}

    document.getElementById('searchInput').addEventListener('input', (e) => {{
      searchQuery = e.target.value.toLowerCase();
      renderLeads();
    }});

    function renderLeads() {{
      const grid = document.getElementById('leadsGrid');
      grid.innerHTML = '';

      const filtered = LEADS_DATA.filter(l => {{
        const matchesSearch = !searchQuery || 
          l.company.toLowerCase().includes(searchQuery) ||
          l.raw_snippet.toLowerCase().includes(searchQuery) ||
          l.role.toLowerCase().includes(searchQuery) ||
          l.location.toLowerCase().includes(searchQuery);

        if (!matchesSearch) return false;

        if (currentFilter === 'all') return true;
        if (currentFilter === 'has_email') return !!l.primary_email;
        if (currentFilter === l.category) return true;
        return true;
      }});

      if (filtered.length === 0) {{
        grid.innerHTML = '<div class="col-span-2 text-center py-16 text-gray-500">No leads found matching your criteria.</div>';
        return;
      }}

      filtered.forEach(l => {{
        const status = savedStatuses[l.id] || l.status;
        const statusColors = {{
          'Not Contacted': 'bg-gray-800 text-gray-400 border-gray-700',
          'Contacted': 'bg-amber-900/40 text-amber-300 border-amber-600/40',
          'In Conversation': 'bg-blue-900/40 text-blue-300 border-blue-600/40',
          'Deal Won': 'bg-emerald-900/40 text-emerald-300 border-emerald-600/40'
        }};

        const card = document.createElement('div');
        card.className = "glass-card rounded-2xl p-6 flex flex-col justify-between hover:border-gray-600 transition-all";
        card.innerHTML = `
          <div>
            <!-- Top Badges -->
            <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
              <div class="flex flex-wrap items-center gap-2">
                ${{l.primary_email ? '<span class="px-2.5 py-0.5 rounded-full text-xs font-medium badge-email"><i class="fa-solid fa-envelope mr-1"></i> ' + l.primary_email + '</span>' : ''}}
                ${{l.is_remote ? '<span class="px-2.5 py-0.5 rounded-full text-xs font-medium badge-remote"><i class="fa-solid fa-globe mr-1"></i> Remote</span>' : ''}}
                <span class="px-2.5 py-0.5 rounded-full text-xs font-medium badge-category">${{l.category_title.split('(')[0]}}</span>
              </div>
              <!-- Status Dropdown -->
              <select onchange="updateLeadStatus('${{l.id}}', this.value)" class="text-xs font-semibold px-2.5 py-1 rounded-lg border ${{statusColors[status] || statusColors['Not Contacted']}} bg-transparent focus:outline-none">
                <option value="Not Contacted" ${{status === 'Not Contacted' ? 'selected' : ''}} class="bg-gray-900 text-white">⚪ Not Contacted</option>
                <option value="Contacted" ${{status === 'Contacted' ? 'selected' : ''}} class="bg-gray-900 text-white">🟡 Contacted</option>
                <option value="In Conversation" ${{status === 'In Conversation' ? 'selected' : ''}} class="bg-gray-900 text-white">🟢 In Conversation</option>
                <option value="Deal Won" ${{status === 'Deal Won' ? 'selected' : ''}} class="bg-gray-900 text-white">🏆 Deal Won</option>
              </select>
            </div>

            <!-- Company & Role -->
            <div class="flex items-start justify-between gap-4">
              <div>
                <h3 class="text-xl font-bold text-white flex items-center gap-2">
                  ${{l.company}}
                  ${{l.primary_url ? '<a href="' + l.primary_url + '" target="_blank" class="text-gray-400 hover:text-indigo-400 text-sm"><i class="fa-solid fa-arrow-up-right-from-square"></i></a>' : ''}}
                </h3>
                <p class="text-xs text-gray-400 mt-0.5">${{l.role}} · <span class="text-gray-500">${{l.location}}</span></p>
              </div>
            </div>

            <!-- Context Snippet -->
            <div class="mt-4 p-3 rounded-xl bg-gray-950/60 border border-gray-800/80 text-xs text-gray-300 leading-relaxed font-mono line-clamp-3">
              ${{l.raw_snippet}}
            </div>
          </div>

          <!-- Bottom Actions -->
          <div class="mt-5 pt-4 border-t border-gray-800/80 flex items-center justify-between gap-3">
            <div class="text-xs text-gray-500">Source: ${{l.source.split('(')[1]?.replace(')', '') || 'Hacker News'}}</div>
            <div class="flex items-center gap-2">
              <button onclick="openPitchModal('${{l.id}}')" class="px-3 py-1.5 rounded-xl bg-gray-800 hover:bg-gray-700 text-gray-200 text-xs font-semibold flex items-center gap-1.5 transition-all">
                <i class="fa-regular fa-eye"></i> Pitch
              </button>
              ${{l.primary_email ? `
                <a href="https://mail.google.com/mail/?view=cm&fs=1&to=${{encodeURIComponent(l.primary_email)}}&su=${{encodeURIComponent(l.pitch_subject)}}&body=${{encodeURIComponent(l.pitch_body)}}" 
                   target="_blank"
                   onclick="updateLeadStatus('${{l.id}}', 'Contacted')"
                   class="px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-red-600 to-amber-600 hover:from-red-500 hover:to-amber-500 text-white text-xs font-bold flex items-center gap-1.5 shadow-lg transition-all" title="Open Pre-filled in Gmail">
                  <i class="fa-solid fa-bolt"></i> Send via Gmail
                </a>
              ` : ''}}
            </div>
          </div>
        `;
        grid.appendChild(card);
      }});
    }}

    function openPitchModal(leadId) {{
      const lead = LEADS_DATA.find(l => l.id === leadId);
      if (!lead) return;

      document.getElementById('modalCompany').textContent = lead.company + ' — ' + lead.role;
      document.getElementById('modalCategory').textContent = lead.category_title;
      document.getElementById('modalSubject').textContent = 'Subject: ' + lead.pitch_subject;
      document.getElementById('modalBody').value = lead.pitch_body;

      const gmailLink = document.getElementById('modalGmail');
      if (lead.primary_email) {{
        gmailLink.href = `https://mail.google.com/mail/?view=cm&fs=1&to=${{encodeURIComponent(lead.primary_email)}}&su=${{encodeURIComponent(lead.pitch_subject)}}&body=${{encodeURIComponent(lead.pitch_body)}}`;
        gmailLink.style.display = 'inline-flex';
      }} else {{
        gmailLink.style.display = 'none';
      }}

      document.getElementById('pitchModal').classList.remove('hidden');
    }}

    function closeModal() {{
      document.getElementById('pitchModal').classList.add('hidden');
    }}

    function copyModalPitch() {{
      const text = document.getElementById('modalBody').value;
      navigator.clipboard.writeText(text).then(() => {{
        const status = document.getElementById('copyStatus');
        status.style.opacity = '1';
        setTimeout(() => {{ status.style.opacity = '0'; }}, 2000);
      }});
    }}

    function exportCSV() {{
      let csv = 'ID,Company,Role,Location,Is Remote,Email,URL,Category,Status\\n';
      LEADS_DATA.forEach(l => {{
        const status = savedStatuses[l.id] || l.status;
        csv += `"${{l.id}}","${{l.company}}","${{l.role.replace(/"/g, '""')}}","${{l.location}}","${{l.is_remote}}","${{l.primary_email || ''}}","${{l.primary_url || ''}}","${{l.category}}","${{status}}"\\n`;
      }});
      const blob = new Blob([csv], {{ type: 'text/csv' }});
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.setAttribute('href', url);
      a.setAttribute('download', 'Mohit_Tech_Leads.csv');
      a.click();
    }}

    // Initial render
    renderLeads();
  </script>
</body>
</html>
"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"[+] HTML Dashboard generated at: {output_path}")

def main():
    print("=" * 60)
    print(" MOHIT KUMAR - TECH LEAD DISCOVERY & OUTREACH ENGINE")
    print("=" * 60)
    
    leads = harvest_hiring_threads(limit_threads=2)
    print(f"\n[+] Total unique enterprise leads harvested: {len(leads)}")
    
    # Save JSON data
    output_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(output_dir, "leads_data.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(leads, f, indent=2, ensure_ascii=False)
    print(f"[+] Lead database saved to: {json_path}")
    
    # Generate interactive HTML dashboard and index.html for GitHub Pages
    html_path = os.path.join(output_dir, "leads_dashboard.html")
    index_path = os.path.join(output_dir, "index.html")
    generate_html_dashboard(leads, html_path)
    generate_html_dashboard(leads, index_path)
    
    # Generate high-priority summary report
    md_path = os.path.join(output_dir, "TOP_HOT_LEADS.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# 🔥 TOP TECH LEADS FOR MOHIT KUMAR\n\n")
        f.write(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"Total Qualified Leads: **{len(leads)}** | Direct Founder/CTO Emails: **{sum(1 for l in leads if l['primary_email'])}**\n\n")
        f.write("Below are the highest priority leads with direct contact emails and customized pitches ready for dispatch:\n\n")
        
        email_leads = [l for l in leads if l["primary_email"]][:10]
        for idx, l in enumerate(email_leads, 1):
            f.write(f"### {idx}. {l['company']} ({l['role']})\n")
            f.write(f"- **Direct Email**: `{l['primary_email']}`\n")
            f.write(f"- **Website**: {l['primary_url'] or 'N/A'}\n")
            f.write(f"- **Category**: {l['category_title']}\n")
            f.write(f"- **Remote**: {'Yes (Worldwide/US)' if l['is_remote'] else 'Hybrid'}\n")
            f.write(f"- **Subject Line**: `{l['pitch_subject']}`\n\n")
            f.write("**Ready-to-Send Pitch**:\n")
            f.write("```text\n")
            f.write(l["pitch_body"] + "\n")
            f.write("```\n\n---\n\n")
            
    print(f"[+] Top Hot Leads markdown summary written to: {md_path}")
    print("\n[SUCCESS] Autonomous Lead Engine execution complete!")

if __name__ == "__main__":
    main()
