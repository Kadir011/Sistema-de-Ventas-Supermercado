# Diagrams

The README shows these diagrams as **SVG images** so they always display, without depending on GitHub's Mermaid viewer.
Each `.svg` has a `.mmd` file next to it with its Mermaid source.

## Editing a diagram

1. Edit the `.mmd` file.
2. Regenerate the SVG in either of these ways:
   - **Online:** paste the code into <https://mermaid.live>, then use *Actions → Download SVG* and replace the file.
   - **Command line** (needs Node.js):

     ```bash
     npx -p @mermaid-js/mermaid-cli mmdc -i docs/diagrams/architecture.mmd -o docs/diagrams/architecture.svg -b white
     ```
3. Commit the `.mmd` and the `.svg` together.

| File | Section in the README |
|---|---|
| `architecture` | Architecture |
| `design-patterns` | Design patterns |
| `checkout-sequence` | Idempotency and concurrency |
| `discount-states` | Discounts with expiry |
| `customer-analytics` | Customer analytics |
| `er-sales-inventory` · `er-customer-analytics` | Data model |
| `ci-pipeline` | Testing and CI |
