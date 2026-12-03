# Homepage brief: 209 NYC Dental

Confirmed 2026-12-03 via `/impeccable shape homepage`. Covers structure, content and behaviour only; the visual world is Hallmark's call. Product facts live in `PRODUCT.md`; the old-site critique is in `.impeccable/critique/`.

## 1. Job and audience (Persuade mode)
- **Arrives:** mostly a Midtown new patient comparing dentists on a phone; also implant, Invisalign or cosmetic shoppers, and people in pain right now.
- **The page's job:** in one scroll, convince them this practice is trustworthy and *specific*, then get a booking or a call.

## 2. Outcome and proof
- **Primary action:** Book. One route: the on-brand booking page, then the iDentalCloud *Appointment* form (never *Registration*). Call (212-355-2290) is the equal alternative.
- **Proof, all real:**
  - The 1887 lineage
  - 4.9 rating and review count (one confirmed figure)
  - 9 named dentists and their specialties
  - Real Google review quotes
  - Before/after cases
  - The 1995 AIA award for the office
  - The motto "Treating people, not just teeth"
- **What only this practice can say:** the oldest continuing dental practice in New York State, with named dentists carrying it from 1887 to today's specialists.

## 3. Structure, top to bottom
1. **Header:** logo and at most 5 nav items (Services, Emergency, Our Dentists, Patients, Our History), with Call and Book always visible. On mobile, a bottom bar with Call and Book in the thumb zone replaces a tall sticky top header.
2. **Emergency strip** (always visible, slim): live status in New York time, for example "In pain? Same-day emergency exams until 5:30 today · $125 · Call". When closed: "Closed now · next opening Sat 7:30 AM", plus a link to after-hours guidance. Never "24/7".
3. **Hero:** heritage-framed headline, one sentence, Book plus Call, and the rating. All visible without scrolling at 1280×800 and at 375×812.
4. **Proof line:** one consistent set of figures (since 1887 · 4.9 from N reviews · 9 dentists · open 7 days). No "235 combined years" or "18,100+ smiles" unless the practice confirms them.
5. **Find the right care:** 5–6 entry points instead of 24 links (new patient and checkups, implants, Invisalign, cosmetic, gums/periodontics, emergency). Each names who treats it and links to its service page.
6. **Heritage timeline (the signature moment):**
   - 1887: Dr. Joseph Kuhn founds the practice.
   - 1905: Dr. Relkin joins; three Manhattan offices; Broadway patients (Ethel Merman, Van Johnson).
   - 1974: consolidation at 1097 Second Ave.
   - 1975–2013: the Kafko & Kaminsky era.
   - 1995: move to 209 East 56th St; AIA New York State award for the office design.
   - Today: the current team.

   It ends on the motto and a Book button. Horizontal pinned scroll on desktop; a vertical list on mobile and with reduced motion. Source: `content/pages/our-history.md`.
7. **Our dentists:** 9 portraits with name and specialty, each linking to their profile (`content/providers/`).
8. **Reviews:** 3 short real quotes with first name or initials and source, plus a link to all reviews. No auto-advancing carousel.
9. **Before/after:** 2–3 cases with a drag-to-compare slider that also works by keyboard, each credited to its dentist (`content/pages/before-afters.md`, `old-site/images/photo-ba-*`).
10. **First visit and cost** (for the anxious patient):
    - What happens at a first visit
    - Insurance: most PPO yes; HMO/DMO, Medicaid and personal checks no
    - Payment plans and CareCredit, FSA/HSA
    - The 4–5 most-asked FAQs (`content/pages/faqs.md`, homepage FAQ)
11. **Visit us:** address (209 East 56th St, 1st Floor), subway lines (4/5/6/N/R/W at Lexington Av/59th; E/F at Lexington Av/53rd), the week's hours with today highlighted, a map, and Book plus Call.
12. **Footer:** contact (phone, text, email), hours, policies, the sister practice 172 NYC Dental (a mention only), and the medical disclaimer (kept small).

## 4. Scope and boundaries
- **In scope:** a production-ready homepage in Astro.
- **Out of scope here:** the booking page, service pages, history page and blog. They are separate surfaces, though the homepage links to them.
- **Anti-goals:**
  - Generic dental-template look or stock smile photos
  - "Best dentist" claims, "24/7" or invented numbers
  - Fake sepia "vintage" images
  - An accessibility overlay widget
  - Auto-advancing carousels
  - SEO-stuffed copy

## 5. States and ranges
- **Open/closed status (New York time):** open, closing within an hour, closed (show the next opening), Sunday hours. Holiday hours: open decision.
- **JavaScript off:** a static hours table, and the full page readable.
- **Reduced motion:** no pinned or horizontal scroll; the timeline becomes a plain list.
- **Content ranges:** 9 dentists (the grid must take 8–12), 3 reviews, 2–3 before/after cases, 5–6 care entry points, about 7 timeline milestones.

## 6. Interaction and layout
- One primary action per screen (Book), with Call next to it.
- Motion only on the timeline, the reveals and the before/after slider, never on anything needed to book.
- Fully usable at 375px; tap targets of at least 44px.

## 7. Constraints and open decisions
- **Constraints:**
  - Astro, GSAP and Lenis
  - WCAG 2.2 AA built into the markup
  - Content from `content/` and photos from `old-site/images/` (use the largest version of each)
- **The builder must not invent (confirm with the practice):**
  - The review figure
  - Emergency hours (the 5:30 close) and the $125 fee
  - Holiday hours
  - Archival images. There are none, so the timeline uses typography, dates and present-day photos.
  - The SVG logo
