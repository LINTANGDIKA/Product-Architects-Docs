# Phase 2 Reference: Design & Anti-AI-Slop Standards

## Step 1: Design Discovery Questions
Before proposing UI/UX, ask concise, practical questions (at most 4-5):
1. **Visual Tone / Personality:** Clean enterprise/corporate, warm editorial,
   minimalist utilitarian, bold modern SaaS, or brand-specific?
2. **Color & Brand Assets:** Existing brand colors/logo, or should the agent
   propose a cohesive palette?
3. **Default Theme:** Light mode default, Dark mode default, or toggleable?
4. **Primary Device & Density:** Desktop data-heavy workspace, mobile-first, or
   balanced responsive?

---

## Step 2: Smart Anti-AI-Slop Skill Routing & Official Sources

This workflow supports two vetted open-source Anti-AI-Slop design skills that
complement each other without clashing when assigned clear roles:

| Skill | Best Surface / Primary Role | Official GitHub Source | Install Command |
| :--- | :--- | :--- | :--- |
| **`impeccable`** | Authenticated Web Apps, Dashboards, Enterprise Portals, Forms, CRUD (`Operate` & `Read` modes) + UI hardening/critique | `https://github.com/pbakaus/impeccable` | `npx impeccable install` (or `npx skills add pbakaus/impeccable -g`) |
| **`hallmark`** | Public Websites, Landing Pages, Marketing Sites, E-Commerce, Showcases (50 Material Themes + `sloplint.mjs` visual audit) | `https://github.com/Nutlope/hallmark` | `npx skills add nutlope/hallmark -g` |

### Detection & Auto-Install Flow (Safe Human-in-the-Loop)
1. **Check Local Skill Availability:** Inspect the active agent's skill
   directories (e.g., `~/.claude/skills/`, `~/.gemini/config/skills/`,
   `.agents/skills/`, `.claude/skills/`, `.cursor/skills/`) for `impeccable`
   and `hallmark`.
2. **If Recommended Skill Is Missing:**
   - Do **NOT** silently run third-party `npx` installers without consent.
   - Present the missing skill's **official GitHub repository URL** and exact
     install command from the table above, and ask the user:
     - **Option 1 (Recommended):** *"Install `<skill>` now from its official GitHub source (`<command>`), then use it for Phase 2."*
     - **Option 2 (Offline / Zero-Install):** *"Skip installation and proceed using the built-in Anti-AI-Slop Rubric below."*
   - If the user approves Option 1, run the install command, verify the skill
     folder exists, and load its `SKILL.md` before designing.
3. **Combination Rules (Prevent Style Clashes):**
   - **Never let both skills compete on the same screen during drafting.**
     Pick ONE primary driver per surface:
     - **App / Dashboard / Internal Tool / Portal** -> Primary: **`impeccable`** (`Operate` mode).
     - **Landing Page / Public Marketing / Showcase** -> Primary: **`hallmark`**.
     - If a project has *both* a public landing page and an authenticated
       dashboard, use `hallmark` for the public marketing surface and
       `impeccable` for the authenticated app surface (keeping shared brand
       palette & typography tokens consistent).
   - **Two-Stage Builder + Auditor (Optional in Phase 6):** If both skills are
     installed, you may use the secondary skill strictly as an independent
     visual auditor (`hallmark audit` / `impeccable detect` / `impeccable audit`)
     during Verification Gate (Phase 6).

---

## Step 3: Built-In Fallback Anti-Slop Rubric (Always Enforce)
Apply these baseline standards even if neither external design skill is installed:
- **Ban generic AI clichés:** No unrequested purple-to-blue neon gradients, no
  gratuitous glassmorphism blur on everything, no generic floating sparkle
  icons, no repetitive 3-column icon-box grids, no mandatory eyebrow labels
  above every heading.
- **Intentional Typography:** Pair a distinctive display/heading font with a
  highly legible UI/body font and clear hierarchy (size, weight, line-height,
  tabular numbers `font-variant-numeric: tabular-nums` for tables & amounts).
- **Restrained Color System:** 1 dominant neutral surface hierarchy, 1 primary
  action accent, and semantic status colors (`success`, `warning`, `danger`,
  `info`) meeting WCAG AA contrast (>= 4.5:1 for body text).
- **Real Product States:** Design and implement real **Loading skeletons**,
  **Empty states** (with clear next action), **Validation states**, and
  **User-friendly Error banners/toasts** (including the Correlation/Error
  Reference ID).
- **Layout Rhythm & Responsiveness:** Consistent spacing scale, generous
  breathing room, tested mobile + desktop breakpoints (no clipped tables or
  hidden primary actions on small screens), and keyboard-accessible focus states.

---

## Step 4: Gate 2 Deliverable
Present a concise **Design Brief** (and optionally a static preview artifact
`docs/design-preview.html`) covering:
- Active anti-slop driver (`impeccable`, `hallmark`, combined routing, or built-in rubric)
- Visual direction & mode (`Operate` / `Persuade` / `Read` / `Experience`)
- Palette tokens (light & dark hex values + usage roles) & typography pairing
- Core navigation & key screen layouts
- Wait for explicit user approval before entering Phase 3.
