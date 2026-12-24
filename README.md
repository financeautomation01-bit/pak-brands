# Pak Brands

A very simple page of unstitched suits from Pakistani brands: big photos and big prices.

- `index.html` is the website.
- `update.py` collects suits and prices from the brand websites into `data.js` and `details.js`.
- `.github/workflows/update.yml` runs it every morning (about 6:17 am in Pakistan) and publishes the site.

To refresh prices now: **Actions > Update and publish > Run workflow**.
To add a brand: add a line to `SHOPS` in `update.py`.

Hosting: **Settings > Pages > Source: GitHub Actions**.
Photos and brand names belong to the brands; every suit links to its own brand's website.
