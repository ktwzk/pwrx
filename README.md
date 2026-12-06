# PrescribedWarfare — GitHub Pages build

The repository stores only source files. MP3s are downloaded from the public Yandex Disk folder during each GitHub Actions run and included only in the GitHub Pages deployment artifact.

## Required repository variable

In **Settings → Secrets and variables → Actions → Variables**, add:

- Name: `YANDEX_PUBLIC_KEY`
- Value: the original, non-URL-encoded public key or public URL for the shared Yandex Disk folder.

It is a public folder key, not an access token, so it does not need to be a secret.

## Deploy

1. Create a GitHub repository and upload these source files to its `main` branch.
2. Add the `YANDEX_PUBLIC_KEY` repository variable.
3. In **Settings → Pages**, set the publishing source to **GitHub Actions**.
4. Open **Actions → Build and deploy Pages** and run it manually once, or wait for the next scheduled run.

The workflow also runs on pushes to `main` and hourly at minute 17 (UTC).

## Size limits

The build script stops if the MP3 collection exceeds 900 MiB, leaving headroom below GitHub Pages' documented 1 GB published-site limit. GitHub also documents a soft bandwidth limit of 100 GB/month. These are service limits, not a per-file MP3 limit.

## Visual assets

The original HTML refers to `black.gif` and `white.gif`. Put those two files in the repository root; the build copies them into the published site when present.
