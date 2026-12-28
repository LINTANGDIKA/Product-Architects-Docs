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

## Step 2: Activate Anti-AI-Slop Craft
- **Primary Path:** If the `impeccable` skill is available in the environment,
  read and follow its workflow (`init`/`shape`/`new-work` + `craft-floor.md`)
  so the resulting UI has genuine craft and intentional design direction.
- **Fallback Anti-Slop Rubric (Always Enforce):**
  - **Ban generic AI clichés:** No unrequested purple-to-blue neon gradients,
    no gratuitous glassmorphism blur on everything, no generic floating sparkle
    icons, no repetitive 3-column icon-box grids for every section.
  - **Intentional Typography:** Pair a distinctive display/heading font with a
    highly legible UI/body font and clear hierarchy (size, weight, line-height,
    tabular numbers for tables/metrics).
  - **Restrained Color System:** 1 dominant neutral surface hierarchy, 1 primary
    action accent, and semantic status colors (`success`, `warning`, `danger`,
    `info`) meeting WCAG AA contrast (>= 4.5:1 for body text).
  - **Real Product States:** Design and implement real **Loading skeletons**,
    **Empty states** (with clear next action), **Validation states**, and
    **User-friendly Error banners/toasts** (including the Correlation/Error
    Reference ID).
  - **Layout Rhythm:** Consistent spacing scale, generous breathing room,
    responsive breakpoints, and keyboard-accessible focus states.

## Step 3: Gate 2 Deliverable
Present a concise **Design Brief** covering:
- Visual direction & mode (Operate / Persuade / Read / Experience)
- Palette tokens (hex values + usage roles) & typography pairing
- Core navigation & key screen layouts
- Wait for explicit user approval before entering Phase 3.
