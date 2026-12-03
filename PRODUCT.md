# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Astro (user's choice), static output. Motion with GSAP + Lenis. Content kept as Markdown/JSON so services, providers and FAQs are editable without touching layout code. Deploy target not decided yet.

## Users

- **Prospective new patients in Midtown Manhattan** choosing a dentist: people who work or live near East 56th St (Midtown East, near MoMA and Bloomingdale's), individuals and families. Job: decide this practice is trustworthy and book a first visit, by phone or online request.
- **Patients considering a high-value treatment**: implants, Invisalign, veneers and smile makeovers, full-mouth reconstruction, periodontics, sleep apnea. Longer consideration; they compare dentists, look at before/afters, specialists' credentials and costs.
- **Emergency patients**: in pain now, often on a phone, looking for a same-day dentist nearby. Job: confirm they'll be seen today and call.
- **Existing patients**: forms, payment, office policies, hours, directions.

## Product Purpose

The website for 209 NYC Dental, a multi-specialty dental practice at 209 East 56th Street, 1st Floor, New York, NY 10022. It replaces the current WordPress site (www.209nycdental.com). The person building it works for/with the practice; the practice approves and launches it.

Success, in priority order when goals compete:
1. **New-patient bookings** (calls to 212-355-2290 and online appointment requests). Booking is always the first action.
2. **High-value treatment enquiries** (implants, Invisalign, cosmetic).
3. **Emergency patients** reaching the practice same day.
4. **Brand and trust**: the 1887 heritage and reputation read as premium. This supports booking; it never displaces it.

## Positioning

The oldest continuing dental practice in New York State, founded 1887, with a documented lineage of dentists to the present team. Paired with a modern multi-specialty team under one roof (general, periodontics, implants, Invisalign, cosmetic, sleep apnea), open 7 days a week in Midtown East. No neighbouring practice can truthfully claim the 1887 lineage.

Practice motto, used on the site: "Treating people, not just teeth."

## Operating Context

- **Booking:** phone 212-355-2290 (primary); text 332-877-9299; online requests via iDentalCloud (`https://nyc.identalcloud.com/209NYCDental/Patient/_practice/1/Appointment`). Online submissions are requests, confirmed by staff, not instant bookings.
- **One booking route (decided 2026-12-03):** every Book action on the site leads to a single on-brand booking page that explains what happens next (request → staff confirm), with Call as the equal alternative, then hands off to the iDentalCloud *Appointment* form. Marketing CTAs never link to the iDentalCloud *Registration* flow (new-patient paperwork belongs after booking).
- **No after-hours line (decided 2026-12-03):** the site must never promise "24/7". Emergency content states the real same-day hours, the next opening, the $125 flat emergency exam fee (confirm current), and what to do after hours (ER guidance). Emergency hours on the old site (Mon–Thu to 5:30, Fri to 4:00, Sat/Sun to 2:30) conflict with office hours; confirm with the practice.
- **Hours:** Mon–Thu 7:30 AM–6:30 PM; Fri 7:30 AM–5:00 PM; Sat 7:30 AM–3:00 PM; Sun 9:00 AM–3:00 PM.
- **Location:** 209 East 56th St, 1st Floor (3rd Ave & 56th St). Subway: 4, 5, 6, N, R, W (Lexington Av/59th St) or E, F (Lexington Av/53rd St).
- **Contact:** info@209nycdental.com; fax 646-430-8177.
- **Payments:** most PPO insurance; major credit cards; CareCredit; FSA/HSA; some medical insurance (injury or underlying condition); several Medicare plans; interest-free payment plans on extended treatment. Does **not** accept personal checks, Medicaid, or HMO/DMO plans.
- **Patient tasks on the site:** new patient forms, online payment, office and appointment policies, CareCredit info.
- **Specials (time-sensitive, verify before publishing):** free consultation for cosmetic and sleep apnea (periodontal and implant evaluations carry a fee credited to treatment; implant/perio evaluation $200); complimentary whitening with treatment of $5,500+; whitening special currently marked not valid (regular price $575).
- **Sister practice:** 172 NYC Dental, 172 Madison Ave (opened 2021), with its own site (172nycdental.com).

## Capabilities and Constraints

- **Services:** 53 service pages across diagnostic and preventive, implants, Invisalign, cosmetic, periodontics, emergency, dentures, oral surgery, sleep apnea and more (`content/services/`).
- **Team:** 9 provider entries (`content/providers/`): Hyun Woo DMD (periodontist); Sang (Ben) Ahn DDS (Invisalign, Blue Diamond provider); Ben Ifraimov DDS (cosmetic, full-mouth rehabilitation); Jin Wang DDS (board-certified periodontist, implants); Stella Park DDS (general and family); Dmitry Nikitayev DDS (general, sleep apnea, Invisalign); Yasmika Reddy DDS (general and pediatric); Ji Yoo Lee DDS (general); Hygiene Department.
- **Languages:** the site lists English, Spanish, Russian, Korean, Punjabi, Polish, Ukrainian, Romanian, Serbo-Croatian, Slovak and Mandarin on one page, and a shorter list (English, Spanish, Russian, Korean, Mandarin) elsewhere. Confirm which is current.
- **Existing URLs:** ~172 pages; redirects from every old URL are required at launch to protect search rankings.
- **Open decisions:**
  - Blog (89 posts): migrate all, keep the best, or drop. Decide later; build the main site first.
  - Whether 172 NYC Dental appears on this site beyond a mention.
  - Deploy/hosting target.
  - Which review and stat figures to use (see Evidence).

## Brand Commitments

- Name: **209 NYC Dental**. Existing logo (`old-site/images/logo-209nyc.png`; an SVG version is needed from the practice).
- The 1887 founding and "oldest continuing dental practice in New York State" claim are central and must stay.
- Motto: "Treating people, not just teeth."
- The old site's colours and template are not commitments; the visual world will be replaced.

## Evidence on Hand

All captured from the live site on 2026-12-03 (`content/`, `old-site/`).

- **History timeline** (`content/pages/our-history.md`):
  - 1887: founded by Dr. Joseph Kuhn.
  - 1905: Dr. Relkin joins; three Manhattan locations; patients included Ethel Merman and Van Johnson.
  - 1974: consolidated at 1097 Second Ave.
  - 1975–2013: Drs. Kafko and Kaminsky era.
  - 1995: moved to 209 East 56th St; the office design won third place for health care facilities from the American Institute of Architects New York State.
  - 2005 and 2013: specialists join.
  - 2021: 172 NYC Dental opens.
- **Reviews:** real Google reviews with first names or initials (`content/pages/patient-testimonials-reviews.md`, homepage). Aggregate shown on the site: 4.9 from 2,266 verified reviews (Google 4.9 / 1,791; Yelp 4.54 / 358; Zocdoc 4.95 / 65; EzLocal 5 / 20).
- **Stats used on the old site** (inconsistent; confirm with the practice before use): "2,000+" and "2,200+" five-star reviews; "1,700+ Google reviews"; "235 years of experience (combined)"; "130+ years"; "18,100+ smiles transformed".
- **Before/after photos:** Invisalign, veneers, whitening, full-mouth reconstruction, smile makeovers (`content/pages/before-afters.md`, `old-site/images/photo-ba-*`).
- **Photography:** provider portraits, office interiors, treatment photos (`old-site/images/`, 878 files; often several sizes of one photo).
- **Partners:** Invisalign, iTero, Straumann, Hiossen, Vatech, Midmark, SomnoMed logos.
- **Not on hand, do not fabricate:** archival photos or documents from before 1995, an SVG logo, current insurance carrier list, press coverage. Any new claim, statistic or testimonial needs the practice's confirmation.

## Product Principles

1. **Booking is one tap away everywhere.** Call and Book are reachable on every screen and every device; nothing (motion, story, imagery) delays them.
2. **Heritage earns trust; it doesn't decorate.** The 1887 lineage is real evidence and is told with real facts, names and dates, never vague "legacy" language.
3. **Real proof only.** Reviews, stats, before/afters and credentials come from the practice and are verifiable. One consistent set of figures across the site.
4. **Answer the anxious patient's questions plainly:** cost and insurance, what happens at a first visit, emergencies, dental anxiety. Short, specific copy instead of SEO repetition.
5. **Specialists under one roof** is the practical promise: show who does what, so a patient can find the right dentist for their problem.

## Accessibility & Inclusion

- Target WCAG 2.2 AA in the markup itself. No accessibility overlay widget, unlike the current site.
- Patients include anxious, older and in-pain users on phones: large tap targets, readable type, and full use without motion (`prefers-reduced-motion`) or JavaScript for core content.
- Multilingual staff is a real asset to state. Translated pages are not in scope unless the practice decides otherwise.
