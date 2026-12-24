# Changelog

## [0.5.2](https://github.com/AtaCanYmc/forex-pytory/compare/v0.5.1...v0.5.2) (2026-12-24)


### Bug Fixes

* **brew:** correct the formula checksum for 0.5.1 ([ac78342](https://github.com/AtaCanYmc/forex-pytory/commit/ac783424c5bf15b66bb627c42fcd3b34bff1c13c))
* **brew:** correct the formula checksum for 0.5.1 ([96ca869](https://github.com/AtaCanYmc/forex-pytory/commit/96ca8699cc05faabf0fadaa416a9b80d3015d2ea))

## [0.5.1](https://github.com/AtaCanYmc/forex-pytory/compare/v0.5.0...v0.5.1) (2026-12-23)


### Bug Fixes

* **ci:** dispatch release.yml via workflow_dispatch for PyPI OIDC ([9a41896](https://github.com/AtaCanYmc/forex-pytory/commit/9a4189672d27bcb1b26a293bf85338e702e035c2))
* **scraper:** convert release times from the timezone stated by the portal ([f0387cc](https://github.com/AtaCanYmc/forex-pytory/commit/f0387ccc8f1ddc615a34004f1d944d011156508a))
* **scraper:** convert release times from the timezone stated by the portal ([c1c3af7](https://github.com/AtaCanYmc/forex-pytory/commit/c1c3af7c6130931eb358ffffcf1ce6249346b058))


### Documentation

* rewrite README and guides, and correct inaccurate instructions ([01afe51](https://github.com/AtaCanYmc/forex-pytory/commit/01afe51db1a1e497dd799c9425a7bffb6e6b28b7))
* rewrite the guides and publish them on a redesigned website ([33c8e1d](https://github.com/AtaCanYmc/forex-pytory/commit/33c8e1d542236493077627966bcf723f1ce6c14a))
* **site:** redesign the website and publish docs/ as HTML ([e224b16](https://github.com/AtaCanYmc/forex-pytory/commit/e224b16269c1d43055f2f2a781e2ca3e813d9986))

## [0.5.0](https://github.com/AtaCanYmc/forex-pytory/compare/v0.4.0...v0.5.0) (2026-12-08)


### Features

* add demonstration dataset generation with checksum validation and enhanced manifest handling ([c431250](https://github.com/AtaCanYmc/forex-pytory/commit/c43125049be9cfd4b3510496eb1190f7fc699712))
* add license information and project URLs to pyproject.toml ([a6eb0a7](https://github.com/AtaCanYmc/forex-pytory/commit/a6eb0a7b8783194f91a4fba801e09106e78b761c))
* add terminal demonstrations for CLI and economic intelligence, including scripts and output media ([ff669ed](https://github.com/AtaCanYmc/forex-pytory/commit/ff669ed5010efeda48d8c31d12cd0e99133d30b9))
* enhance demonstration scripts and tapes for CLI and economic intelligence, adding structured outputs and improved visuals ([318a98a](https://github.com/AtaCanYmc/forex-pytory/commit/318a98ab70e6187fdf185aae49d57d30ba775651))
* enhance event key computation and add tests for late observation handling ([84c340f](https://github.com/AtaCanYmc/forex-pytory/commit/84c340f4393043625fc4591f436df2abfcbd25d7))
* enhance release workflow with artifact validation, checksum generation, and improved permissions ([8d9b7a6](https://github.com/AtaCanYmc/forex-pytory/commit/8d9b7a6da83fa490480c9c0d33ac1ea5ad3c05cf))
* enhance release workflow with optional tag name input and conditional publishing ([aa99bad](https://github.com/AtaCanYmc/forex-pytory/commit/aa99badd18fa7243c50fe5500be4ec4c4bd65c6f))
* enhance release workflow with tag validation, version checks, and PyPI existence verification ([d2b3b34](https://github.com/AtaCanYmc/forex-pytory/commit/d2b3b3474790f0eac7a77ca6653bdc1ffab209cb))
* update dataset collection workflow with validation, improved artifact handling, and enhanced locking mechanism ([33495ac](https://github.com/AtaCanYmc/forex-pytory/commit/33495acc15175a6bf2fdfee038b53e44f4355270))
* update README badges for documentation and Python version compatibility ([464f0c4](https://github.com/AtaCanYmc/forex-pytory/commit/464f0c4b6a2695b7349d6ebc6925c955c4dcaff8))
* update release workflow to require tag name input and add validation for release tags ([dd4d848](https://github.com/AtaCanYmc/forex-pytory/commit/dd4d848b58651274087e2ce1dc95a200005fc9a0))


### Bug Fixes

* refactor AsyncCalendarClient usage in check_async_client and update release-please permissions ([ecd8a28](https://github.com/AtaCanYmc/forex-pytory/commit/ecd8a2893565ca4f92f200b770a1b0048adfef72))
* update import path for AsyncCalendarClient to reflect new module structure ([b66482d](https://github.com/AtaCanYmc/forex-pytory/commit/b66482d65f8d2b3e2912cd24702d26f7172ac96e))
* update README.md with absolute URLs for images and documentation links ([9505df4](https://github.com/AtaCanYmc/forex-pytory/commit/9505df466691f5a045c46a512457fac7888dd187))

## [0.4.0](https://github.com/AtaCanYmc/forex-pytory/compare/v0.3.0...v0.4.0) (2026-12-08)


### Features

* add economic data collection workflow and dataset generation script with demo support ([9fcc2f0](https://github.com/AtaCanYmc/forex-pytory/commit/9fcc2f0d978e890737c5e9b63281d3ec8c126df2))
* enhance backfill and export functionality with improved handling of timestamps, add new columns to event snapshots, and update tests for chronological ordering ([e39591f](https://github.com/AtaCanYmc/forex-pytory/commit/e39591fab445464a09447d041462bff064d1c9c1))
* enhance dataset generation workflow with SQLite caching, improved artifact handling, and deployment to GitHub Pages ([d0fc870](https://github.com/AtaCanYmc/forex-pytory/commit/d0fc87071e2f341751e78b466cc0adf94a8e1da0))
* enhance SQLite export functionality with improved timeout and journal mode, update observation timestamp handling, and add end-to-end tests for event processing ([5571a05](https://github.com/AtaCanYmc/forex-pytory/commit/5571a057da4e42df9cad834bc39d599c0a7bf191))
* refactor event explorer and add lifecycle stages with improved UI for filtering and displaying economic events ([645aaa2](https://github.com/AtaCanYmc/forex-pytory/commit/645aaa2fc54434186674a31e9c937bc8bfa91436))
* update CI configuration to include pytest and additional dev dependencies, add tests for historical surprise calculations ([5953414](https://github.com/AtaCanYmc/forex-pytory/commit/5953414b1ef6a5bf4892bc2bd7f02eb18cec7386))

## [0.3.0](https://github.com/AtaCanYmc/forex-pytory/compare/v0.2.0...v0.3.0) (2026-12-08)


### Features

* add event filtering by currency, impact, and keywords; update CLI and webhook support ([c571f44](https://github.com/AtaCanYmc/forex-pytory/commit/c571f44a7ed9867eed71790145c944c24b35b1e4))
* add test coverage for scraper functionality and enhance Makefile with new targets ([fcbdb44](https://github.com/AtaCanYmc/forex-pytory/commit/fcbdb44caccc6ce06348f810fa0f0c221ea58b51))
* add timezone normalization and historical range scraping support ([4af10f6](https://github.com/AtaCanYmc/forex-pytory/commit/4af10f6a5163d2dc3d41774f48bcc8ffeabff098))
* add timezone, date range, async SDK, filters, webhooks, and security fix ([7192f0e](https://github.com/AtaCanYmc/forex-pytory/commit/7192f0e0010ff20323d1fce4b23ed48d0b84b167))
* enhance event key computation with source prefix and add tests for calendar parsing ([50ef455](https://github.com/AtaCanYmc/forex-pytory/commit/50ef455450eec105e663284787fd5cbdb067acdc))
* enhance HTTP retry logic with improved date handling, add legacy event key migration, and implement secure redirect validation for webhooks ([b3528e8](https://github.com/AtaCanYmc/forex-pytory/commit/b3528e855f08e717449aa7afc81f8bdf6622cf4a))
* enhance MCP server with async support, resource templates, and improved tool parameters ([a851583](https://github.com/AtaCanYmc/forex-pytory/commit/a851583e193cc064f7639c4dc8aed5d0d7779650))
* enhance scraper with centralized timezone registry, improve HTTP request handling with retries, and add webhook SSRF protection ([e5408d4](https://github.com/AtaCanYmc/forex-pytory/commit/e5408d4773c7e63aaaa2b05acdf6ded621165981))
* enhance SQLite export functionality with improved timeout and journal mode, update observation timestamp handling, and add end-to-end tests for event processing ([0fd121f](https://github.com/AtaCanYmc/forex-pytory/commit/0fd121f07b6e2d5f5eea2b80825230b006648f26))
* enhance webhook validation with disallowed IP checks, improve HTTP retry delay bounds, and add SQLite schema migration for legacy support ([ba13de2](https://github.com/AtaCanYmc/forex-pytory/commit/ba13de2e4393232963027e7ce07768daf5a9ff2e))
* implement resumable backfill engine with SQLite support, add event key enhancements, and include tests for backfill functionality ([cb7e26c](https://github.com/AtaCanYmc/forex-pytory/commit/cb7e26c0759e1e04b10f8b5d68601fccfac8fc63))
* implement TTL caching for economic events, add export functionality for CSV, Parquet, and SQLite, and introduce polling mode with webhook alerts ([df6bb68](https://github.com/AtaCanYmc/forex-pytory/commit/df6bb68bf22f852ecbe93eb01fdd87c195ed1696))
* update roadmap with completed tasks and outline future milestones ([e1b3197](https://github.com/AtaCanYmc/forex-pytory/commit/e1b319776bd334d6e3e3b55e63e694158c659fbe))


### Bug Fixes

* validate sqlite table name and satisfy bandit B608 ([097429b](https://github.com/AtaCanYmc/forex-pytory/commit/097429b1054f46ef5d00ee5e1aeea603d72f31d0))


### Documentation

* document v0.5.0 SDK caching, export adapters, and daemon polling ([577f509](https://github.com/AtaCanYmc/forex-pytory/commit/577f5093e4cc4c94642db61fefd63793127d1369))
* redraw diagrams with diagram-design ([8717e98](https://github.com/AtaCanYmc/forex-pytory/commit/8717e98bac887be5cb037e1690d234ac8e816c99))

## [0.2.0](https://github.com/AtaCanYmc/forex-pytory/compare/v0.1.2...v0.2.0) (2026-11-18)


### Features

* **brew:** add Homebrew formula and tap installation docs ([935d9a4](https://github.com/AtaCanYmc/forex-pytory/commit/935d9a4378ae531197d79f73ed2dc03a6f0dd3ed))
* **docs:** replace mkdocs with bespoke premium documentation and interactive explorer ([010bb59](https://github.com/AtaCanYmc/forex-pytory/commit/010bb59434a7e87ab9461688f2176a1160f78e25))


### Bug Fixes

* **ci:** upgrade setuptools alongside pip to eliminate runner-level CVEs in security check ([728c1ee](https://github.com/AtaCanYmc/forex-pytory/commit/728c1ee55d60683d55fe8fea408ab63e3b5e3870))
* **security:** resolve all 20 dependabot alerts by upgrading python baseline to 3.11.5+ and updating lockfile ([6dff499](https://github.com/AtaCanYmc/forex-pytory/commit/6dff49993f7ed631c17c9d22f45176483456f443))

## [0.1.2](https://github.com/AtaCanYmc/forex-pytory/compare/v0.1.1...v0.1.2) (2026-11-15)


### Bug Fixes

* **security:** resolve dependency vulnerabilities and enforce URL scheme validation ([b882323](https://github.com/AtaCanYmc/forex-pytory/commit/b882323331de609ecb98db704fba2051ccfcddbc))


### Documentation

* apply well-document governance, audit fixes, and test suite ([f60394a](https://github.com/AtaCanYmc/forex-pytory/commit/f60394a463695b5e93732d9f5f26395b75a2873f))

## [0.1.1](https://github.com/AtaCanYmc/forex-pytory/compare/v0.1.0...v0.1.1) (2026-09-18)


### Bug Fixes

* update import path and constrain mcp version in pyproject.toml ([6da1bca](https://github.com/AtaCanYmc/forex-pytory/commit/6da1bcafea94c17eca31f93573704cf1234525fc))


### Documentation

* add contributing, getting started, and CLI documentation ([c482d51](https://github.com/AtaCanYmc/forex-pytory/commit/c482d518863ef8c3736ea39d8125601d4ce323ba))
* update installation instructions for pip and source ([66206e4](https://github.com/AtaCanYmc/forex-pytory/commit/66206e40b59829a5f31eca4ac0f9ad48e63a9b50))
