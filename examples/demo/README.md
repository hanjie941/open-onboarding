# Bundled demo packets

Fictional merchants exported from `open_onboarding.demo_data`. Regenerate them, and the web fixture, with:

```bash
open-onboarding export-fixture
```

`lumen-kayak` is a tour. `pepperlane-noodles` is food and beverage. The proposal files include two bad fields on purpose: one quote that is not in the source, and one quote taken from an instruction-like line. The engine drops both.

These files are text. This version does not open PDF or image bytes. A `pdf_text` document is the text a parser would have handed over.
