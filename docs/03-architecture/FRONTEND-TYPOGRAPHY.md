# Frontend typography

## Audit of baseline revision `ea3c033`

| Surface | Verified observation | Source in the baseline |
| --- | --- | --- |
| Font loading and fallback | Next.js 16.5.3 loaded Geist Sans and Geist Mono once in the root layout through `next/font/google`. Tailwind CSS 4.3.3 applied Geist Sans to the document. Display and body tokens both resolved to Geist Sans. | `apps/web/package.json:30`, `apps/web/package.json:65`, `apps/web/src/app/layout.tsx:2`, `apps/web/src/app/globals.css:11`, `apps/web/src/app/globals.css:233` |
| Public display | The hero and section titles shared weight 600, line height 1.02, and tracking of −0.04em. Section titles reached 70px. | `apps/web/src/features/landing/landing.css:168`, `apps/web/src/features/landing/landing.css:189` |
| Page hierarchy | Login, Dashboard, Copilot, Orchestrator, Settings, and Job details used a card title for the primary heading. Jobs used a separate H1 style. The protected route group had no mounted sidebar. | `apps/web/src/app/(auth)/login/page.tsx:26`, `apps/web/src/features/dashboard/components/dashboard-page.tsx:46`, `apps/web/src/features/jobs/components/job-list.tsx:20` |
| Shared components | Card, dialog, alert dialog, and sheet titles opted into the display token. Buttons, inputs, form labels, regular table cells, tooltips, and navigation inherited the document font. The chart tooltip forced monospace for numeric values. | `apps/web/src/components/ui/card.tsx:40`, `apps/web/src/components/ui/dialog.tsx:133`, `apps/web/src/components/ui/alert-dialog.tsx:126`, `apps/web/src/components/ui/sheet.tsx:117`, `apps/web/src/components/ui/chart.tsx:255` |
| Numeric and technical text | Dashboard KPIs and date columns lacked tabular numerals. The landing demo applied monospace to the ordinary “Local preview” label. Markdown code blocks already used Geist Mono. | `apps/web/src/features/dashboard/components/dashboard-page.tsx:55`, `apps/web/src/features/dashboard/components/dashboard-page.tsx:173`, `apps/web/src/features/landing/components/workflow-showcase.tsx:132`, `apps/web/src/components/shared/markdown-content.tsx:38` |
| Motion and font metrics | The landing controller already refreshed geometry on font load and observed its anchors for resize. The baseline animation tests sampled after two frames even though the document enabled smooth scrolling for programmatic scrolls. | `apps/web/src/features/landing/components/landing-motion.tsx:99`, `apps/web/src/app/globals.css:235`, `apps/web/e2e/landing.spec.ts:13` |

The source scan found a single loader for each existing family. It found no parallel CSS font downloads or separate font packages. The motion baseline reproduced three failures caused by sampling during smooth scrolling. The baseline code alone did not establish whether revised font metrics would affect the logo path.

## Font ownership

- Space Grotesk is loaded as one variable face in the root layout. The hero uses weight 700, marketing titles use 600, and protected and authentication page headings use the `type-page-heading` utility. That utility puts the same line height, weight, and tracking on each page H1 while allowing titles to wrap.
- Geist Sans remains the document default. Shared UI title components specify this role explicitly because `font-heading` can now resolve to Space Grotesk. Prefer tabular numerals for aligned interface data in Geist Sans.
- Geist Mono remains the font for identifiers, execution data, timestamps in the example log, and code. Its use follows the meaning of the value.
- All three families load through the existing root-level `next/font/google` mechanism with swap and metric-adjusted fallbacks. The landing animation keeps its existing observation and refresh lifecycle. Its tests set an explicit scroll behavior to sample the requested positions.
- The landing hero imports the same logo asset as login and dashboard. Next.js gives the optimizer a content-hashed URL, so an earlier image cached at `/logo.png` cannot override the current file. Both animation anchors use the asset's intrinsic aspect ratio.

The font setup lives in [the root layout](../../apps/web/src/app/layout.tsx), the roles in [the global stylesheet](../../apps/web/src/app/globals.css), and the marketing scale in [the landing stylesheet](../../apps/web/src/features/landing/landing.css). See the [font and responsive tests](../../apps/web/e2e/typography.spec.ts) and [logo transition tests](../../apps/web/e2e/landing.spec.ts).
