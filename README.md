# Live TV for Nuvio

[Install manifest](https://midasmatterhorn.github.io/nuvio-iptv/manifest.json) · [Country selector](https://midasmatterhorn.github.io/nuvio-iptv/) · [Current counts](https://midasmatterhorn.github.io/nuvio-iptv/stats.json)

GitHub Actions reads the public IPTV-org API and publishes static JSON to Pages. Players contact broadcasters directly. No stream proxy, paid services, user database or private Nuvio configuration.

## Build and update

Python 3.11+ standard library, no packages to install. Use a clean checkout. The generator replaces its own site directory.

    python3 -m unittest
    python3 build.py
    python3 validate.py
    python3 validate.py --public
    gh workflow run pages.yml
    gh run list -w pages.yml

The public comparison expects the default international setup and identical upstream snapshot. To re-enable an inactive schedule use Actions → Live TV → Enable workflow or gh workflow enable pages.yml. Scheduled for minute 33 every six hours UTC. GitHub may delay runs or disable public schedules after 60 days of inactivity. Check stats.json for staleness. The previous deployment remains available until a new artifact passes validation and deploys. For a bad release revert the source change and deploy again.

Export config.json from the selector, review it, then run from the checkout

    cp ~/Downloads/config.json .
    python3 build.py && python3 validate.py
    git add config.json
    git commit -m "Update channel selection"
    git push

Empty countries includes all. Use IPTV-org codes including UK. exclude wins. categories and excludeCategories filter by ID. optional adds category folders. excludeChannels uses IPTV-org channel IDs. sort accepts name or reverse. pageSize controls supplemental skip files (0 disables). Adult exclusion, deduplication and passive health are enforced. For a deliberate reduction over 20%, add allowReduction set to true for one reviewed build, then remove it. Never put credentials in configuration.

## Nuvio

Install the manifest as a URL addon. The generic collection.json is one collection object with a folder for each catalog. It does not contain any account data. Use the separately retained private importer for the configured account. Do not replace the whole collection list with this file. The importer appends or replaces only the Live TV identifier. Re-import for country additions/removals or order changes. Channel changes within existing folders require only a client refresh. Restart or switch profiles to reload. Try alternate sources when a broadcaster is unavailable. No guarantees of regional availability.

See [findings](findings.md) for evidence and limitations. The [IPTV-org data](https://github.com/iptv-org/api) is distributed under the Unlicense. Channel artwork, brands and streams belong to their respective owners. Artwork is used for identification only. No video is hosted here.

## Language tabs
Countries with several feed languages use Nuvio's built-in All tab and static genre paths for each language. The main national languages come first, then remaining groups by size. Multilingual channels may appear in several tabs. Unknown means the matched feed lacks usable language data. Filtering concerns channel metadata, not an audio track selector. The build uses Node.js Intl.DisplayNames for English and Turkish names. languages.json contains both orders. New language tabs require another private sync. Catalog contents refresh automatically.
