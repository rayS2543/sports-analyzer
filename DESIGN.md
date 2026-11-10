---
name: Sports Analyzer
description: Apple-inspired web interface for the existing sports application.
colors:
  canvas: "rgb(242 242 247)"
  canvas-dark: "rgb(0 0 0)"
  surface: "rgb(255 255 255)"
  surface-dark: "rgb(28 28 30)"
  raised: "rgb(229 229 234)"
  raised-dark: "rgb(44 44 46)"
  line: "rgb(198 198 200)"
  line-dark: "rgb(72 72 74)"
  fg: "rgb(28 28 30)"
  fg-dark: "rgb(255 255 255)"
  muted: "rgb(99 99 102)"
  muted-dark: "rgb(174 174 178)"
  faint: "rgb(108 108 112)"
  faint-dark: "rgb(152 152 157)"
  accent: "rgb(0 102 214)"
  accent-dark: "rgb(10 132 255)"
  accent-fg: "rgb(255 255 255)"
  accent-fg-dark: "rgb(255 255 255)"
  win: "rgb(31 122 53)"
  win-dark: "rgb(48 209 88)"
  loss: "rgb(194 30 23)"
  loss-dark: "rgb(255 105 97)"
  live: "rgb(194 30 23)"
  live-dark: "rgb(255 105 97)"
  material: "rgb(250 250 252)"
  material-dark: "rgb(38 38 40)"
typography:
  caption:
    fontFamily: "-apple-system, BlinkMacSystemFont, system-ui, sans-serif"
    fontSize: ".75rem"
  footnote:
    fontFamily: "-apple-system, BlinkMacSystemFont, system-ui, sans-serif"
    fontSize: ".8125rem"
  subheadline:
    fontFamily: "-apple-system, BlinkMacSystemFont, system-ui, sans-serif"
    fontSize: ".9375rem"
  body:
    fontFamily: "-apple-system, BlinkMacSystemFont, system-ui, sans-serif"
    fontSize: "1.0625rem"
  headline:
    fontFamily: "-apple-system, BlinkMacSystemFont, system-ui, sans-serif"
    fontSize: "1.0625rem"
  title3:
    fontFamily: "-apple-system, BlinkMacSystemFont, system-ui, sans-serif"
    fontSize: "1.25rem"
  title2:
    fontFamily: "-apple-system, BlinkMacSystemFont, system-ui, sans-serif"
    fontSize: "1.375rem"
  title1:
    fontFamily: "-apple-system, BlinkMacSystemFont, system-ui, sans-serif"
    fontSize: "1.75rem"
  large-title:
    fontFamily: "-apple-system, BlinkMacSystemFont, system-ui, sans-serif"
    fontSize: "2.125rem"
rounded:
  content: "20px"
  match: "18px"
  navigation-item: "12px"
  sheet: "24px"
spacing:
  content: "24px"
  section-gap: "36px"
components:
  content-section:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.fg}"
    rounded: "{rounded.content}"
    padding: "{spacing.content}"
---

# Design System: Sports Analyzer

## Overview

The user's pinned Apple 26 direction guides a shared web interface: clear hierarchy, restrained semantic color, opaque content and softly rounded navigation. This documents the implemented restyle, not a feature or backend rewrite. Existing sports data, routes, and product behavior remain the product source of truth; missing product facts are unresolved rather than inferred here.

The implementation is a browser application. Apple-inspired materials, type and controls are web approximations, with no claim of native platform rendering.

## Colors

Frontmatter records paired light and dark values using the CSS token names. `canvas` is the page background; `surface` holds content; `raised` separates controls; `line` draws dividers. `fg`, `muted`, and `faint` form the text hierarchy. `accent` marks actionable emphasis with `accent-fg` for its foreground. `win`, `loss`, and `live` communicate sports states alongside text or other cues. `material` belongs to navigation. The light result green is a custom accessible semantic variant, paired with the brighter dark result green. Checkbox and radio controls use the neutral foreground tint.

CSS custom properties in `frontend/src/interface.css` are the runtime source of truth. Tailwind maps semantic colors through `rgb(var(--token) / <alpha-value>)`. System dark mode applies unless explicitly overridden; the settings sheet can choose System, Light, or Dark.

## Typography

All roles use the system font stack in frontmatter. Apple platforms select their installed system font (San Francisco); SF is not bundled or downloaded. Other platforms use their own system UI font. This is a shared Apple-inspired web type scale in rem, not native Dynamic Type. Where supported, `font: -apple-system-body` supplies a browser body-font enhancement; it does not make the entire hierarchy native.

Caption and footnote support secondary information; subheadline supports rows and navigation; body supports reading; headline supports toolbar titles; title 3 through large title establish page hierarchy. Body defaults to 1.5 line height and -.012em letter spacing. Large titles use weight 700; shared section headings use 650; toolbar titles use 600. Introductory prose is capped at 65ch.

## Layout

Desktop uses a fixed sidebar (232px wide, 16px outer inset), a sticky toolbar, and content offset beside navigation. Page content is centered within 1320px; the separate Tailwind `max-w-page` utility is 72rem. Shared content sections use the documented padding and gaps.

At 1100px and below, the sidebar narrows to 208px and content spacing contracts. At 767px and below, the sidebar yields to four bottom tabs: Matches, Your news, Elo, and VAR. The toolbar remains accessible, content reserves bottom-navigation space, and safe-area insets protect controls. Sheets become bottom sheets with a maximum height of 85dvh. Long tables and segmented controls retain horizontal overflow where needed.

## Elevation & Depth

**Opaque content rule.** Content sections, match tiles, tables, and sheets remain opaque. Only the shared sidebar, toolbar and tab bar use the navigation material treatment.

Navigation starts with an opaque fallback. When backdrop filters are supported, it uses a 24px blur, 140% saturation and .94 background opacity: a web regular-material approximation, not native Liquid Glass. Unsupported browsers keep the opaque background. Theme-specific shadows gently separate navigation; sheets use a stronger modal shadow. Reduced transparency and increased contrast remove navigation blur and shadows.

## Shapes

Content sections use softly rounded corners; match tiles and toolbar use 18px corners, sidebar 22px, and selected navigation items 12px. Desktop sheets use 24px corners; mobile sheets use 26px top corners. The mobile tab container uses a 28px radius. Fine borders establish content boundaries without translucent content layers.

## Components

Navigation pairs 22px line icons with visible labels, semantic links and a selected state. The shared toolbar provides commands and settings actions. Following links reflect existing favorite clubs rather than invented sample content.

The modal settings sheet offers appearance, Reduce transparency, and Increase contrast. Preferences are persisted in local storage when available. The commands sheet lists destinations, Review checks, settings and reload. Dialogs use the browser's modal dialog behavior; close controls restore focus to the opener. No native Mac menu bar or Swift availability checks are implemented.

Keyboard shortcuts are Alt+Shift+1–4 for the four destinations, Alt+Shift+5 for Review checks, Cmd/Ctrl+K for Commands, and Cmd/Ctrl+Comma for settings. Shortcut handling avoids editable controls. Keep these discoverable in navigation and command UI.

Interactive targets have a minimum 44px height and, for buttons and links, a minimum 44px width. Checkbox/radio labels provide the surrounding target. A skip link and visible 3px accent focus ring support keyboard use. Disabled buttons use .5 opacity. Press feedback changes opacity without scaling; hover treatment is limited to fine pointers with hover support.

Accessibility media queries cover `prefers-reduced-transparency`, `prefers-contrast: more`, `forced-colors`, and `prefers-reduced-motion`. Explicit transparency and contrast toggles provide access when browser preference exposure is unavailable. Increased contrast promotes secondary text and lines to foreground color; forced colors uses system Canvas/CanvasText and Highlight. Reduced motion removes animations and transitions. Ordinary pressable color transitions last 140ms with ease-out.

## Do's and Don'ts

- Do reuse semantic tokens, the shared type scale, navigation, and settings patterns across screens.
- Do preserve sports content and existing product behavior; document unresolved product facts honestly.
- Do keep navigation labels visible and controls keyboard accessible with 44px targets.
- Do verify both color schemes, compact layouts, and accessibility preferences.
- Don't apply translucent materials to content or advertise native Liquid Glass, native Dynamic Type, or a native Mac menu bar.
- Don't bundle SF fonts or add native Swift `#available` logic to this web implementation.

## Page action commands

The Commands sheet includes available page actions. Alt+Shift+F follows or unfollows the current club, Alt+Shift+G gets the entered clip, Alt+Shift+U opens upload, and Alt+Shift+A runs an available analysis. Disabled or nonvisible controls are excluded.
