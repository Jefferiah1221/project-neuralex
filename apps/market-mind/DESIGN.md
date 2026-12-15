---
name: "Market Mind"
description: "A local paper portfolio for practicing orders and comparing strategy costs."
colors:
  bg: "#fff"
  ink: "#121d21"
  text: "#344049"
  muted: "#637078"
  quiet: "#657379"
  line: "#00a86e"
  green: "#007b52"
  button: "#007e54"
  green-hover: "#006443"
  mint: "#e6f8f0"
  soft: "#f5f7f7"
  hover: "#f6faf9"
  stroke: "#e1e7e5"
  grid: "#e6edeb"
  coral: "#ed5267"
  red: "#c82e47"
  red-soft: "#fff0f2"
  gold: "#966200"
  sand: "#fff6db"
  rim: "#c7d3ce"
  panel: "#fff"
  dark-bg: "#101719"
  dark-panel: "#162023"
  dark-soft: "#1b2628"
  dark-hover: "#192b2b"
  dark-ink: "#f6fcfa"
  dark-text: "#d0d9dc"
  dark-muted: "#a6b5ba"
  dark-quiet: "#a4b1b6"
  dark-stroke: "#2b3b3d"
  dark-line: "#2ddd9b"
  dark-mint: "#163d32"
  dark-green: "#68e6b1"
  dark-button: "#037c53"
  dark-green-hover: "#006944"
  dark-grid: "#29383a"
  dark-red: "#ff8290"
  dark-red-soft: "#442730"
  dark-coral: "#ff7182"
  dark-gold: "#ffd375"
  dark-sand: "#392f1b"
  dark-rim: "#49595c"
  on-button: "#fff"
  danger: "#be3048"
  danger-hover: "#a32338"
  focus: "#26a6db"
typography:
  display:
    fontFamily: "\"DM Sans\", system-ui, sans-serif"
    fontSize: "clamp(2.85rem, 4.05vw, 3.42rem)"
    fontWeight: 650
    lineHeight: 1.13
    letterSpacing: "-0.04em"
  headline:
    fontFamily: "\"DM Sans\", system-ui, sans-serif"
    fontSize: "2rem"
    fontWeight: 680
    lineHeight: 1.23
    letterSpacing: "-0.027em"
  title:
    fontFamily: "\"DM Sans\", system-ui, sans-serif"
    fontSize: "1.38rem"
    fontWeight: 680
    lineHeight: 1.23
    letterSpacing: "-0.027em"
  subtitle:
    fontFamily: "\"DM Sans\", system-ui, sans-serif"
    fontSize: "1.23rem"
    fontWeight: 680
    lineHeight: 1.23
    letterSpacing: "-0.027em"
  body:
    fontFamily: "\"DM Sans\", system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.42
  label:
    fontFamily: "\"DM Sans\", system-ui, sans-serif"
    fontSize: "0.9rem"
    fontWeight: 580
    lineHeight: 1.42
  button:
    fontFamily: "\"DM Sans\", system-ui, sans-serif"
    fontSize: "0.95rem"
    fontWeight: 650
    lineHeight: 1.3
  input:
    fontFamily: "\"DM Sans\", system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 510
    lineHeight: 1.42
  detail:
    fontFamily: "\"DM Sans\", system-ui, sans-serif"
    fontSize: "0.82rem"
    fontWeight: 450
    lineHeight: 1.4
  axis:
    fontFamily: "\"DM Sans\", system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 480
rounded:
  segment: "7px"
  period: "9px"
  field: "11px"
  panel-phone: "14px"
  tag: "15px"
  panel: "16px"
  filter: "20px"
  dialog: "22px"
  action: "26px"
  circle: "50%"
  account: "22px"
spacing:
  xs: "4px"
  sm: "8px"
  gap: "12px"
  md: "16px"
  stack: "20px"
  lg: "24px"
  xl: "32px"
components:
  button-primary:
    backgroundColor: "{colors.button}"
    textColor: "{colors.on-button}"
    rounded: "{rounded.action}"
    padding: "11px 22px"
    typography: "{typography.button}"
  button-primary-hover:
    backgroundColor: "{colors.green-hover}"
  button-secondary:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.action}"
    padding: "11px 22px"
    typography: "{typography.button}"
  button-secondary-hover:
    backgroundColor: "{colors.soft}"
  button-danger:
    backgroundColor: "{colors.danger}"
    textColor: "{colors.on-button}"
    rounded: "{rounded.action}"
    padding: "11px 22px"
    typography: "{typography.button}"
  button-danger-hover:
    backgroundColor: "{colors.danger-hover}"
  button-text:
    textColor: "{colors.green}"
    rounded: "{rounded.action}"
    padding: "5px 0"
  button-icon:
    textColor: "{colors.text}"
    rounded: "{rounded.circle}"
    size: "36px"
  button-icon-hover:
    backgroundColor: "{colors.soft}"
    textColor: "{colors.green}"
  input:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.field}"
    padding: "0 13px"
    typography: "{typography.input}"
  nav:
    textColor: "{colors.muted}"
  nav-current:
    textColor: "{colors.green}"
  account:
    backgroundColor: "{colors.mint}"
    textColor: "{colors.green}"
    rounded: "{rounded.account}"
    padding: "10px 13px"
  watchlist:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
  period:
    textColor: "{colors.text}"
    rounded: "{rounded.period}"
    height: "34px"
  period-selected:
    backgroundColor: "{colors.mint}"
    textColor: "{colors.green}"
  filter:
    textColor: "{colors.muted}"
    rounded: "{rounded.filter}"
    padding: "8px 15px"
  filter-selected:
    backgroundColor: "{colors.mint}"
    textColor: "{colors.green}"
  tag:
    backgroundColor: "{colors.soft}"
    textColor: "{colors.text}"
    rounded: "{rounded.tag}"
    padding: "4px 10px"
  tag-filled:
    backgroundColor: "{colors.mint}"
    textColor: "{colors.green}"
  tag-pending:
    backgroundColor: "{colors.sand}"
    textColor: "{colors.gold}"
  dialog:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.dialog}"
    padding: "0"
---

# Design System: Market Mind

## Overview

**Creative North Star: "The Paper Portfolio"**

Market Mind puts the balance in large, steady numerals. A signed change and a time period explain what moved. The price source stays in view so a sample account, simulated market and CSV replay are easy to tell apart.

The three green bars in the wordmark echo the chart. Company marks help the eye move between a watchlist and a position. A quiet background and fine dividers leave room to follow a single curve or compare a column of amounts.

**Key Characteristics:**

- One prominent value with its unit, change and time frame.
- Tabular figures in dense rows, with company names aligned left and quotes aligned right.
- Green controls, signed changes and explicit paper account labels.
- A flat chart and table beside a lightly outlined panel.

## Colors

Deep green carries text and actions. Brighter lines keep the chart distinct from the numbers around it.

### Primary

- **Emerald ink** marks links, positive changes and selected labels. **Mint** sits behind the paper account control, active filters and filled orders.
- **Button emerald** holds white action text and deepens on hover. **Chart emerald** draws rising series, the current navigation underline and cost bars.

### Secondary

- **Chart coral** draws a falling series. **Carmine** marks negative numbers, a selected Sell control and error text. **Rose** backs error notices. Destructive actions use a separate, darker pair of solid reds.

### Tertiary

- **Amber on sand** identifies pending orders and warnings. The status stays legible as a word.

### Neutral

- **Paper** and **Panel** share white in the light theme. In dark mode the panel is slightly lighter than the page. Use the corresponding `dark-` token for each themed role. Solid button text, focus blue and destructive fills remain fixed.
- **Ink** carries balances and headings. **Slate** and **Muted slate** distinguish controls and supporting text. **Axis gray** labels the chart and placeholders.
- **Cloud** backs grouped controls. **Row mist** marks a hovered row. Use **Divider gray** for rows, **Field rim** for controls and **Chart grid** for dashed guides.

**The Signed Change Rule.** Pair positive and negative colors with a signed value. Give zero change the muted treatment.

## Typography

DM Sans is bundled locally, with system UI and sans-serif fallbacks. The same family sets the balance, headings, labels and axes. Weight and spacing change with the job.

### Hierarchy

- **Display** sets the balance in tightly spaced, medium-bold numerals. On phones it scales with viewport width. The longest amounts step down again to leave the Trade control clear.
- **Headline** identifies a destination. **Title** starts a section. A smaller panel heading leaves room for the price source and edit button.
- **Body** sets the interface rhythm. Paragraphs have more leading (1.56) and page subtitles stop at a comfortable measure (65ch).
- **Label** names the field above its value. **Detail** sets secondary names and descriptions. **Axis** is the compact chart scale.

**The Stable Columns Rule.** Use tabular numerals for balances, changes, prices and chart labels. Align comparable amounts to the right.

## Layout

The centered desktop frame uses 90.5% of the viewport up to 1224px. A flexible main column sits beside a watchlist or order ticket (330–378px), with a fluid gutter (44–76px). Related controls sit close together (8–12px). Panels in the side column have a larger gap (20px).

- At 1210px and below the frame takes 92% of the viewport. Search collapses to an icon at 1260px. From 821px through 1100px, the portfolio side column narrows to 312px, then 304px at 945px.
- At 820px and below the columns stack. The watchlist follows the holdings. A fixed bottom bar keeps five destinations available, with room for the device safe area. The stock ticket opens in a dialog.
- At 520px and below the side margins are 20px each, shrinking to 15px at 390px. The holdings table keeps Asset, Today and Value. Share count moves below the ticker and large values use compact notation.
- The chart starts at 280px high. Large displays can expand it to 310px. Short desktop windows reduce it to 230px or 205px. The single column uses 260px, then 219px on phones.

## Elevation & Depth

A thin rule separates rows. A continuous border groups the watchlist and ticket. Small shadows distinguish selected segments from their tracks. Dialogs sit over a dimmed, blurred backdrop (3px). A temporary message floats above the bottom edge.

**The Flat Panel Rule.** Keep resting tables and panels flat. Reserve shadows for selected segments, dialogs and temporary messages.

## Shapes

Company marks and icon controls are circular. Fields use softly rounded corners. The period selector has tighter corners than a filter pill. Primary actions have fully rounded ends. Panel corners soften less on phones, while the dialog keeps a larger radius than the panels behind it.

## Components

### Buttons

A solid action moves the order forward. A bordered action returns to editing or opens another view. An underlined hover identifies a text action. Destructive confirmations use the red fill. Disabled buttons fade to 48% opacity. Keyboard focus has a blue outline (3px) with an equal offset.

### Account, filters and status

Keep the paper account name visible beside the account switcher. A selected filter gains a mint background. Status tags use text to distinguish pending, filled and canceled orders. The time period control uses a heavier selected weight, and the chart unit switch lifts the selected segment.

### Watchlist and holdings

Each watchlist row has a company mark, ticker, short price trace and right-aligned quote. The quote sits above the signed percentage. The source sits beside the panel title. A single row hover spans all columns. Holdings use sortable headers with a visible direction arrow.

### Fields and order tickets

A visible label sits above a bordered field. Currency and share units sit inside the rim. Focus turns the rim green and adds a green outline (2px) offset by 1px. Inline errors stay near the estimate. The ticket names paper trading below the review action.

### Navigation

The current desktop destination uses stronger type, green ink and a short underline (3px). Mobile pairs each label with a stroke icon. Trading bot shortens to Bot and Strategy Lab to Lab. Stock detail keeps Markets selected.

### Trading bot

The setup ticket shares the visual language of the order ticket. On small screens the source, strategy, limits and Start bot come first. The current run names the price source, asset and strategy. The chart compares the solid paper balance with a dashed hold line and a dotted moving-average line. The price view includes entry and exit markers. The trade log names each side in words and places the cash movement on the right. The after-cost comparison stays separate from the balance so a subscription estimate can never look like a fill.

### Performance chart

The main line uses rounded joins (2.6px), a translucent wash and a ring at the last observation. Watchlist traces use a thinner line (1.7px) without the wash. Horizontal dashes guide the eye to the scale on the right. Fewer time labels appear as space narrows.

Pointer movement or arrow keys move a vertical guide and update the balance, signed change and date together. Home and End select the first and last observations. Escape restores the latest reading. Reduced motion removes transitions and animations.

## Do's and Don'ts

### Do

- **Do** label the paper account and show whether prices are samples, simulated or imported.
- **Do** keep a signed change beside its time frame and preserve the units on every scale.
- **Do** keep a visible focus treatment on controls and support keyboard exploration of the chart.

### Don't

- **Don't** present a replay as a live quote or a paper order as a brokerage transaction.
- **Don't** depend on green and red alone to explain direction or order status.
- **Don't** hide the symbol or position value to make room for extra columns.
