"""Field knowledge used to UNDERSTAND a CV or a job posting (not to limit what you can search for).

Each field has: keywords (words that show the field in a CV or job text), skills (typical skills),
degrees (degree subjects that belong to it) and roles (typical job titles with hint words and a level).
Anything you type in the search box is searched as written; this file only feeds suggestions and scoring.
Add or edit fields freely. Role line format:  Title | hint words, comma separated | level (entry, any, senior)
"""

FIELDS = {}


def field(fid, name, kw, skills, degrees, roles):
    FIELDS[fid] = {
        "name": name,
        "keywords": [k.strip() for k in kw.split(",") if k.strip()],
        "skills": [s.strip() for s in skills.split(",") if s.strip()],
        "degrees": [d.strip() for d in degrees.split(",") if d.strip()],
        "roles": [],
    }
    for line in roles.strip().splitlines():
        title, hints, level = [x.strip() for x in line.split("|")]
        FIELDS[fid]["roles"].append({"title": title, "hints": [h.strip() for h in hints.split(",") if h.strip()], "level": level})


field("it", "IT & Software",
  "software, programming, developer, web development, computer science, cse, information technology, ict, software engineering, algorithm, data structure, database, networking, cyber security, cloud, devops, mobile app, api, full stack, frontend, backend, technical support, helpdesk, it support, system administration, web application",
  "python, java, javascript, typescript, php, c++, c#, html, css, react, angular, vue, node.js, django, flask, fastapi, laravel, codeigniter, spring boot, sql, mysql, postgresql, mongodb, sqlite, git, github, docker, kubernetes, aws, azure, linux, rest api, wordpress, bootstrap, tailwind, flutter, kotlin, swift, android, ios, react native, selenium, postman, networking, cisco, ccna, .net, asp.net, jquery, firebase, graphql, jenkins, ci/cd",
  "computer science, computer engineering, cse, information technology, ict, software engineering, information and communication technology, computing",
  """Software Engineer | python, java, javascript, c++, c#, software | any
Junior Software Engineer | python, java, javascript, c++, software | entry
Trainee Software Engineer | python, java, javascript, programming | entry
Software Developer | python, java, javascript, c#, php | any
Assistant Programmer | programming, python, java, php, c++ | entry
Web Developer | html, css, javascript, php, wordpress, web | any
Frontend Developer | html, css, javascript, react, vue, angular, tailwind, bootstrap | any
Backend Developer | python, django, flask, node.js, php, laravel, java, sql, api | any
Full Stack Developer | javascript, node.js, react, php, mysql, python, django | any
Python Developer | python, django, flask, fastapi | any
PHP Developer | php, laravel, codeigniter, mysql | any
Java Developer | java, spring boot, spring | any
.NET Developer | .net, asp.net, c# | any
Mobile App Developer | flutter, kotlin, swift, android, ios, react native, dart | any
WordPress Developer | wordpress, php | any
QA Engineer | selenium, testing, postman, qa | any
DevOps Engineer | docker, kubernetes, jenkins, aws, azure, linux, ci/cd | any
Network Engineer | networking, cisco, ccna, router, mikrotik | any
System Administrator | linux, windows server, active directory, server | any
IT Support Engineer | troubleshooting, hardware, helpdesk, networking, windows | entry
IT Officer | it support, networking, hardware, windows, ms office | entry
Technical Support Engineer | troubleshooting, helpdesk, networking, support | entry
Database Administrator | mysql, postgresql, sql, oracle, mongodb | any
Cyber Security Analyst | cyber security, network security, penetration | any""")

field("data", "Data & AI",
  "machine learning, deep learning, data science, data analysis, data analytics, statistics, artificial intelligence, ai, nlp, computer vision, big data, business intelligence, data visualization, data mining, predictive",
  "pandas, numpy, scikit-learn, tensorflow, pytorch, keras, matplotlib, seaborn, power bi, tableau, excel, sql, spark, hadoop, jupyter, nlp, opencv, ai, machine learning, deep learning, statistics, data cleaning, data visualization, etl",
  "data science, statistics, applied statistics, mathematics, artificial intelligence, machine learning",
  """Data Analyst | excel, sql, power bi, tableau, pandas, data analysis | any
Junior Data Analyst | excel, sql, pandas, power bi, data analysis | entry
Business Intelligence Analyst | power bi, tableau, sql, dashboard, reporting | any
Data Scientist | machine learning, python, pandas, scikit-learn, statistics | any
Machine Learning Engineer | machine learning, tensorflow, pytorch, scikit-learn, deep learning | any
AI Engineer | ai, deep learning, tensorflow, pytorch, nlp, computer vision | any
AI/ML Intern | machine learning, python, ai, deep learning | entry
Data Engineer | sql, etl, spark, hadoop, python, pipeline | any
Research Assistant | research, statistics, data analysis, python, r | entry""")

field("business", "Business & Management",
  "business administration, bba, mba, management, business development, strategy, operations, entrepreneurship, organizational behavior, project management, leadership, planning, negotiation, stakeholder, business analysis, consulting, general management, business communication, commerce",
  "microsoft excel, powerpoint, communication, leadership, negotiation, project management, business planning, market research, presentation, teamwork, ms office, strategic planning, report writing, time management, problem solving, decision making",
  "business administration, bba, mba, management, general management, business studies, commerce, entrepreneurship, human resource management, management studies",
  """Management Trainee | management, leadership, communication, business | entry
Business Development Executive | business development, sales, communication, negotiation, client | entry
Business Analyst | business analysis, excel, reporting, requirements, process | any
Operations Executive | operations, coordination, planning, excel, process | entry
Operations Manager | operations, management, planning, leadership, process | senior
Project Coordinator | project management, coordination, planning, ms office | entry
Executive Assistant | communication, ms office, scheduling, administration | entry
Strategy Analyst | strategy, analysis, market research, excel, planning | any
Management Consultant | consulting, strategy, analysis, presentation | senior
Account Manager | client, relationship, sales, communication, account | senior""")

field("marketing", "Marketing & Sales",
  "marketing, sales, brand, digital marketing, social media, seo, advertising, market research, customer relationship, content marketing, campaign, promotion, e-commerce, retail, key account, distribution, lead generation, client acquisition",
  "seo, google ads, facebook ads, social media marketing, content creation, email marketing, canva, google analytics, copywriting, crm, lead generation, negotiation, market research, presentation, communication, brand management, sales",
  "marketing, business marketing, mass communication, advertising, sales, fashion marketing",
  """Marketing Executive | marketing, campaign, brand, social media, market research | entry
Digital Marketing Executive | seo, social media, google ads, facebook ads, content, email marketing | entry
Sales Executive | sales, negotiation, communication, target, client | entry
Business Development Executive | business development, sales, lead generation, client, negotiation | entry
Brand Executive | brand, marketing, campaign, advertising | entry
Social Media Executive | social media, content, canva, facebook, instagram | entry
SEO Specialist | seo, google analytics, keyword, content | any
Content Marketing Executive | content, copywriting, blog, seo, social media | entry
Territory Sales Officer | sales, distribution, retail, target, territory | entry
Key Account Manager | key account, client, sales, negotiation | senior
E-commerce Executive | e-commerce, online, marketplace, product listing | entry
Customer Relationship Officer | customer relationship, communication, crm, client | entry
Marketing Manager | marketing, strategy, brand, campaign, team | senior""")

field("hr", "HR & Administration",
  "human resource, hr, recruitment, talent acquisition, payroll, employee relations, training and development, administration, office management, labor law, hr policy, onboarding, performance management, personnel",
  "recruitment, payroll, onboarding, hr policy, employee relations, ms office, communication, documentation, office management, interviewing, performance appraisal, training coordination, labor law",
  "human resource management, hrm, human resources, personnel management",
  """HR Executive | hr, recruitment, payroll, employee relations, onboarding | entry
HR Officer | hr, recruitment, payroll, employee relations, policy | any
Recruitment Officer | recruitment, interviewing, talent acquisition, sourcing | entry
Talent Acquisition Executive | talent acquisition, recruitment, linkedin, sourcing | entry
Admin Executive | administration, office management, documentation, ms office | entry
Administrative Officer | administration, office management, documentation, coordination | entry
Payroll Executive | payroll, salary, attendance, excel | entry
Training Coordinator | training, coordination, development, communication | entry
HR Manager | hr, policy, recruitment, team, labor law | senior""")

field("finance", "Accounting & Finance",
  "accounting, accountancy, finance, banking, audit, auditing, taxation, tax, vat, budgeting, financial reporting, bookkeeping, treasury, investment, ifrs, cost accounting, credit, loan, insurance, economics, bank, financial statement, cfa, acca, ca",
  "tally, quickbooks, excel, financial analysis, financial reporting, bookkeeping, vat, income tax, auditing, budgeting, accounts payable, accounts receivable, reconciliation, ifrs, sap, erp, banking operations, costing, financial modeling",
  "accounting, finance, banking, accounting and information systems, finance and banking, management accounting, economics, commerce, bcom, banking and insurance",
  """Accountant | accounting, tally, bookkeeping, reconciliation, financial statement | any
Junior Accountant | accounting, tally, bookkeeping, excel, vat | entry
Accounts Officer | accounting, accounts payable, accounts receivable, tally, excel | entry
Accounts Executive | accounting, tally, vat, excel, reconciliation | entry
Financial Analyst | financial analysis, financial modeling, excel, budgeting, reporting | any
Auditor | audit, auditing, ifrs, internal control | any
Audit Associate | audit, auditing, ifrs, excel | entry
Tax Consultant | tax, vat, income tax, taxation, compliance | any
Banking Officer | banking, customer service, loan, credit, bank | entry
Credit Officer | credit, loan, banking, risk, analysis | any
Finance Executive | finance, budgeting, reporting, excel, treasury | entry
Cost Accountant | costing, cost accounting, inventory, excel | any
Finance Manager | finance, budgeting, reporting, treasury, team | senior""")

field("garments", "Garments & Textile",
  "garments, apparel, textile, merchandising, merchandiser, knitting, weaving, dyeing, fabric, spinning, sewing, cutting, finishing, washing, buyer, buying house, export, rmg, quality control, aql, compliance, bsci, industrial engineering, line balancing, sampling, lab dip, tna, production management, textile engineering",
  "merchandising, tna, costing, buyer communication, garment production, line balancing, aql, quality inspection, pattern making, cad, lectra, gerber, erp, textile testing, dyeing, knitting, spinning, time and motion study, sampling, shipping documentation, compliance audit, bsci, sedex, lc, production planning, fabric inspection, four point system",
  "textile engineering, apparel manufacturing, apparel engineering, garments, fashion design, wet process engineering, yarn engineering, fabric engineering, textile technology, fashion and apparel",
  """Assistant Merchandiser | merchandising, buyer, tna, sampling, costing | entry
Merchandiser | merchandising, buyer, tna, costing, order | any
Senior Merchandiser | merchandising, buyer, costing, order, team | senior
Textile Engineer | textile, dyeing, knitting, spinning, fabric, production | any
Production Officer | production, sewing, line balancing, garments, efficiency | entry
Quality Control Officer | quality control, aql, inspection, garments, fabric | entry
Quality Assurance Officer | quality assurance, aql, audit, inspection, garments | entry
Industrial Engineer | industrial engineering, line balancing, time and motion study, efficiency, sewing | any
Compliance Officer | compliance, bsci, sedex, audit, labor law, wrap | any
Supply Chain Executive | supply chain, sourcing, procurement, shipping, lc | entry
Sourcing Executive | sourcing, fabric, accessories, vendor, buyer | entry
Pattern Maker | pattern making, cad, lectra, gerber, garments | any
Planning Executive | production planning, tna, capacity, order | entry
Dyeing Officer | dyeing, wet process, lab dip, color | entry""")

field("civil", "Civil & Construction",
  "civil engineering, construction, structural, site, autocad, estimation, quantity surveying, building, architecture, road, bridge, geotechnical, surveying, rcc, boq, revit, etabs, staad, project site, infrastructure, urban planning",
  "autocad, revit, staad pro, etabs, ms project, primavera, estimation, quantity surveying, boq, site supervision, structural design, surveying, sketchup, 3ds max, civil 3d, project planning",
  "civil engineering, architecture, construction engineering, urban and regional planning, building engineering",
  """Civil Engineer | civil, construction, autocad, site, structural, estimation | any
Assistant Engineer | site, construction, autocad, civil, supervision | entry
Site Engineer | site, construction, supervision, boq, civil | any
Project Engineer | project, construction, planning, civil, site | any
Structural Engineer | structural, etabs, staad, rcc, design | any
Quantity Surveyor | quantity surveying, boq, estimation, billing | any
Estimation Engineer | estimation, boq, costing, autocad | any
Planning Engineer | planning, ms project, primavera, schedule | any
Architect | architecture, revit, autocad, sketchup, design | any
Draftsman | autocad, drawing, drafting, civil | entry
Project Manager | project, construction, planning, budget, team | senior""")

field("electrical", "Electrical & Electronics",
  "electrical engineering, eee, electronics, power systems, plc, scada, automation, substation, circuit, embedded, telecommunication, transformer, maintenance, control systems, renewable, solar, electrical installation, power plant, instrumentation",
  "plc, scada, autocad electrical, matlab, embedded systems, arduino, circuit design, power systems, electrical maintenance, substation, proteus, pcb design, microcontroller, simulink, hmi, vfd",
  "electrical and electronic engineering, eee, electrical engineering, electronics, telecommunication engineering, ete, power engineering, mechatronics",
  """Electrical Engineer | electrical, power systems, maintenance, autocad, installation | any
Assistant Engineer | electrical, maintenance, installation, substation | entry
Maintenance Engineer | maintenance, electrical, plc, machine, troubleshooting | any
Project Engineer | project, electrical, installation, commissioning | any
Electronics Engineer | electronics, circuit, pcb, embedded, microcontroller | any
Telecom Engineer | telecommunication, network, rf, transmission | any
Automation Engineer | plc, scada, automation, hmi, control systems | any
Embedded Systems Engineer | embedded, microcontroller, arduino, c, firmware | any
Service Engineer | service, maintenance, electrical, customer, troubleshooting | entry
Commissioning Engineer | commissioning, plc, electrical, testing | any""")

field("mechanical", "Mechanical & Industrial",
  "mechanical engineering, industrial and production engineering, ipe, manufacturing, maintenance, hvac, thermodynamics, machine design, cad, solidworks, production planning, lean, six sigma, plant, boiler, utility, safety, ehs, automotive, fabrication",
  "solidworks, autocad, catia, ansys, lean manufacturing, six sigma, 5s, maintenance planning, hvac design, production planning, cnc, welding, plc, preventive maintenance, quality control, kaizen",
  "mechanical engineering, industrial and production engineering, ipe, industrial engineering, manufacturing engineering, automobile engineering",
  """Mechanical Engineer | mechanical, solidworks, autocad, maintenance, machine | any
Maintenance Engineer | maintenance, preventive maintenance, machine, troubleshooting | any
Production Engineer | production, manufacturing, lean, planning, efficiency | any
Industrial Engineer | industrial engineering, lean, six sigma, efficiency, process | any
Project Engineer | project, mechanical, installation, planning | any
Utility Engineer | utility, boiler, hvac, maintenance, plant | any
HVAC Engineer | hvac, design, installation, thermodynamics | any
Design Engineer | design, solidworks, catia, autocad, ansys | any
Quality Engineer | quality, six sigma, inspection, lean | any
Safety Officer | safety, ehs, risk, inspection, compliance | entry
Assistant Engineer | mechanical, maintenance, production, supervision | entry""")

field("design", "Design, Media & Content",
  "graphic design, ui/ux, branding, illustration, animation, video editing, photography, creative, content writing, copywriting, journalism, editing, motion graphics, visual design, typography, storytelling, media, mass communication, reporter",
  "photoshop, illustrator, figma, adobe xd, after effects, premiere pro, canva, coreldraw, indesign, blender, wireframing, prototyping, copywriting, seo writing, storytelling, video editing, photography, lightroom, 3d modeling, content writing",
  "graphic design, fine arts, visual communication, mass communication and journalism, journalism, media studies, multimedia, animation",
  """Graphic Designer | photoshop, illustrator, coreldraw, branding, canva | any
Junior Graphic Designer | photoshop, illustrator, canva, branding | entry
UI/UX Designer | figma, adobe xd, wireframing, prototyping, ui/ux | any
Content Writer | content writing, copywriting, seo writing, blog, writing | entry
Copywriter | copywriting, content, advertising, brand | any
Video Editor | video editing, premiere pro, after effects, motion | any
Motion Graphics Designer | after effects, animation, motion, illustrator | any
Social Media Content Creator | content creation, canva, video, social media | entry
Illustrator | illustrator, illustration, drawing, creative | any
Photographer | photography, lightroom, photoshop, camera | any
Journalist | journalism, reporting, writing, news, editing | entry
Sub Editor | editing, writing, proofreading, news | any
3D Artist | blender, 3d modeling, animation, 3ds max | any""")

field("education", "Education & Training",
  "teaching, teacher, lecturer, curriculum, b.ed, m.ed, tutoring, classroom, pedagogy, english literature, mathematics, physics, chemistry, biology, bangla, lesson, lecture, tuition, coaching",
  "lesson planning, classroom management, curriculum development, public speaking, communication, research, assessment, e-learning, ms office, english language teaching, spoken english, tutoring, mentoring, presentation",
  "education, english, english literature, bangla, mathematics, physics, chemistry, biology, history, economics, islamic studies, b.ed, m.ed, linguistics, sociology, political science",
  """Teacher | teaching, lesson planning, classroom management, curriculum | entry
English Teacher | english, teaching, spoken english, literature, grammar | entry
Science Teacher | physics, chemistry, biology, teaching, science | entry
Math Teacher | mathematics, teaching, algebra, geometry | entry
Lecturer | teaching, research, academic, lecture, tutorial | any
Teaching Assistant | teaching, assistant, research, classroom | entry
Instructor | training, instruction, teaching, workshop | any
Tutor | tutoring, teaching, mentoring, student | entry
Academic Coordinator | coordination, academic, curriculum, administration | any
Training Officer | training, workshop, coordination, facilitation | entry
Research Assistant | research, survey, report writing, data | entry""")

field("health", "Healthcare & Medical",
  "medical, mbbs, nursing, patient care, clinical, hospital, public health, health, diagnostics, medical technology, laboratory, physiotherapy, dental, midwifery, epidemiology, nutrition, community health, healthcare",
  "patient care, clinical skills, first aid, medical records, phlebotomy, laboratory testing, nursing care, health education, vital signs, emr, public health research, cpr, patient counseling",
  "mbbs, bds, nursing, public health, medical technology, physiotherapy, nutrition and food science, health economics, community medicine, midwifery, dmlt",
  """Medical Officer | mbbs, patient care, clinical, hospital, diagnosis | any
Nurse | nursing, patient care, vital signs, hospital, first aid | entry
Medical Technologist | laboratory, diagnostics, medical technology, testing | entry
Physiotherapist | physiotherapy, rehabilitation, patient care, exercise | any
Public Health Officer | public health, epidemiology, community health, survey | any
Health Program Officer | public health, program, community health, report | any
Nutritionist | nutrition, diet, counseling, health education | any
Healthcare Assistant | patient care, hospital, first aid, assistance | entry
Medical Assistant | medical records, patient care, clinic, administration | entry""")

field("pharma", "Pharmacy & Life Sciences",
  "pharmacy, b.pharm, pharmaceutical, drug, formulation, gmp, medical representative, regulatory affairs, clinical research, biotechnology, microbiology, biochemistry, chemistry, hplc, r&d, quality assurance, pharmacology, genetic engineering",
  "hplc, gmp, formulation, regulatory affairs, qc testing, uv spectroscopy, dissolution, sterile, medical promotion, pharmacovigilance, microbiology techniques, pcr, analytical method, stability testing",
  "pharmacy, pharmaceutical technology, biotechnology, microbiology, biochemistry, chemistry, genetic engineering, applied chemistry, clinical pharmacy",
  """Medical Representative | medical promotion, sales, doctors, pharmaceutical | entry
Production Pharmacist | production, gmp, formulation, pharmaceutical | entry
QA Officer | quality assurance, gmp, documentation, audit | entry
QC Chemist | qc testing, hplc, analytical method, uv spectroscopy | entry
R&D Officer | formulation, r&d, development, research | any
Regulatory Affairs Officer | regulatory affairs, dossier, documentation, compliance | any
Hospital Pharmacist | pharmacy, dispensing, hospital, patient | any
Pharmacovigilance Officer | pharmacovigilance, safety, reporting | any
Lab Analyst | laboratory, testing, analysis, chemistry | entry
Microbiologist | microbiology, pcr, laboratory, culture | any""")

field("support", "Customer Service & Operations",
  "customer service, customer support, call center, bpo, helpline, client service, complaint handling, telecalling, front desk, receptionist, back office, data entry, order processing, ticket, hospitality, hotel, guest",
  "communication, active listening, crm, typing speed, ms office, problem solving, email support, live chat, data entry, telephony, complaint handling, ticketing, zendesk, english, bangla, patience",
  "hospitality management, tourism",
  """Customer Support Executive | customer service, communication, crm, complaint handling, support | entry
Customer Service Representative | customer service, communication, phone, complaint | entry
Call Center Agent | call center, telephony, communication, customer | entry
Customer Relationship Officer | customer, relationship, communication, crm | entry
Front Desk Executive | front desk, reception, communication, ms office | entry
Receptionist | reception, front desk, phone, communication | entry
Data Entry Operator | data entry, typing speed, ms office, excel | entry
Back Office Executive | back office, data entry, documentation, ms office | entry
Technical Support Executive | support, troubleshooting, ticket, customer | entry
Client Servicing Executive | client, servicing, coordination, communication | entry
Hotel Front Office Executive | hotel, guest, front office, hospitality | entry""")

field("supply", "Supply Chain & Logistics",
  "supply chain, logistics, procurement, purchasing, inventory, warehouse, shipping, freight, import, export, customs, c&f, distribution, sourcing, vendor, demand planning, fleet, stock, commercial",
  "procurement, inventory management, vendor management, erp, sap, logistics planning, import export documentation, lc, customs clearance, warehouse management, demand forecasting, negotiation, excel, purchase order, supplier evaluation",
  "supply chain management, logistics, supply chain",
  """Supply Chain Executive | supply chain, planning, logistics, vendor, inventory | entry
Procurement Officer | procurement, purchase order, vendor, negotiation, sourcing | any
Purchase Executive | purchase, procurement, vendor, negotiation | entry
Logistics Executive | logistics, shipping, delivery, coordination, documentation | entry
Store Officer | inventory, store, stock, warehouse | entry
Warehouse Supervisor | warehouse, inventory, team, dispatch | any
Import Export Executive | import, export, lc, customs, documentation | entry
Shipping Executive | shipping, freight, documentation, customs | entry
Commercial Officer | commercial, lc, import, export, negotiation | any
Supply Chain Manager | supply chain, procurement, logistics, planning, team | senior""")

field("research", "Research & Development Sector",
  "ngo, development, research, monitoring and evaluation, m&e, community, advocacy, social work, sociology, anthropology, economics, public administration, development studies, survey, data collection, field, program, donor, proposal writing, policy",
  "research, survey design, data collection, spss, stata, report writing, proposal writing, monitoring and evaluation, nvivo, qualitative research, quantitative research, field work, kobo toolbox, stakeholder engagement, policy analysis",
  "development studies, economics, sociology, anthropology, social work, public administration, political science, international relations, statistics, geography",
  """Research Assistant | research, survey, data collection, report writing, spss | entry
Research Associate | research, analysis, report writing, stata, spss | any
Program Officer | program, ngo, donor, coordination, report | any
Project Officer | project, ngo, coordination, community, report | any
Monitoring and Evaluation Officer | monitoring and evaluation, m&e, survey, data collection, report | any
Field Officer | field, community, survey, data collection, coordination | entry
Community Mobilizer | community, advocacy, field, mobilization | entry
Policy Analyst | policy, analysis, research, economics | any
Program Coordinator | program, coordination, ngo, planning | any""")

field("law", "Law & Compliance",
  "llb, law, legal, advocate, litigation, contract, compliance, regulatory, legal drafting, company law, arbitration, intellectual property, jurisprudence",
  "legal research, drafting, litigation, contract review, negotiation, compliance, legal writing, case analysis, due diligence",
  "law, llb, llm, jurisprudence, legal studies",
  """Legal Officer | legal, drafting, contract, litigation, compliance | entry
Legal Associate | legal research, drafting, litigation, case | entry
Advocate | litigation, court, legal, drafting | any
Compliance Officer | compliance, regulatory, audit, policy | any
Company Secretary | company law, compliance, board, documentation | senior
Paralegal | legal research, documentation, drafting | entry
Legal Counsel | legal, contract, negotiation, compliance | senior""")

field("agri", "Agriculture & Food",
  "agriculture, agronomy, crop, horticulture, fisheries, livestock, veterinary, food technology, food science, nutrition, poultry, aquaculture, soil, farm, agribusiness, food safety",
  "crop management, farm management, food safety, haccp, soil testing, pest management, aquaculture, livestock management, quality control, field supervision, gis",
  "agriculture, agronomy, fisheries, veterinary science, food technology, food engineering, animal husbandry, horticulture, agribusiness, soil science",
  """Agriculture Officer | agriculture, crop, farm, field, soil | any
Field Officer | field, farm, crop, community, supervision | entry
Food Technologist | food technology, haccp, food safety, quality | entry
QA Officer (Food) | food safety, haccp, quality assurance, audit | entry
Veterinary Officer | veterinary, livestock, poultry, animal | any
Fisheries Officer | fisheries, aquaculture, pond, fish | any
Farm Manager | farm management, crop, livestock, team | senior
Production Officer (Food) | production, food, haccp, quality | entry""")

# words that describe seniority or the kind of role, not the field
SOFT_SKILLS = ["communication", "leadership", "teamwork", "problem solving", "time management", "negotiation",
               "presentation", "critical thinking", "creativity", "adaptability", "decision making", "report writing",
               "customer service", "ms office", "microsoft office", "microsoft excel", "powerpoint", "ms word"]

# degree words -> a readable level, highest last
DEGREE_LEVELS = [("ssc", "SSC"), ("hsc", "HSC"), ("diploma", "Diploma"), ("bachelor", "Bachelor"), ("master", "Master"), ("phd", "PhD")]


def all_titles():
    """Every role title in the knowledge base (used by the title search box)."""
    seen, out = set(), []
    for f in FIELDS.values():
        for r in f["roles"]:
            if r["title"].lower() not in seen:
                seen.add(r["title"].lower()); out.append((r["title"], f["name"]))
    return out
