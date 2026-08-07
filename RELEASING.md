# Releasing Kept

How to cut a new public release. `.github/workflows/release-mobile.yml`
automates the build/sign/publish/verify steps — you only need to bump the
version (step 1) and push a tag (step 3). Everything builds on the GitHub
runner with Gradle (`expo prebuild` + `gradlew`); no EAS, no build quota.

Every release publishes two **versioned** assets:

- `kept-vX.Y.Z.apk` — signed APK for direct sideload/testing
- `kept-vX.Y.Z.aab` — bundle for Play Console upload

The version is in the filename on purpose, so a downloaded file always says
which build it is. There is therefore no fixed download URL — the promo site
(`docs/index.html`) resolves the latest asset's URL through the GitHub
releases API at view time, falling back to the release page. No site change is
needed for a normal release.

Prerequisites and the sideload walkthrough live in
[`doc/android-install.md`](doc/android-install.md).

---

## 1. Bump the version

Set the same version in all three places, on `main` (via a PR):

- `apps/mobile/app.json` → `expo.version`
- `apps/mobile/app.json` → `android.versionCode` (**increment** — Play
  rejects a reused versionCode)
- `apps/mobile/package.json` → `version`

The workflow aborts early if the tag doesn't match `expo.version`.

## 2. (Only if the icon/branding changed) regenerate the icon set

> The icon set (`apps/mobile/assets/images/`, `docs/assets/`, and
> `store-assets/play-icon-512.png`) is generated from the master logo PNG
> (`apps/mobile/assets/logo/kept-logo-3.png`) by:
>
> ```bash
> python3 apps/mobile/assets/logo/render-icons.py
> ```
>
> To change the logo, swap `kept-logo-3.png` and re-run that script.
>
> ⚠️ The legacy vector sources + `render.cjs` in `apps/mobile/assets/logo/`
> render the **old blue logo** and are out of date — don't run `render.cjs`,
> it would regress the icons.

Skip this step for a normal release.

## 3. Tag and push

Once the version bump is merged to `main`:

```bash
git tag v1.2.0
git push origin v1.2.0
```

Pushing the tag triggers `.github/workflows/release-mobile.yml`, which:

1. Runs the same format/lint/typecheck/test checks as Mobile CI (`verify`
   job) — the release is aborted if these fail.
2. Confirms the tag matches `apps/mobile/app.json`'s `expo.version`.
3. Generates the native project (`expo prebuild`) and builds
   `assembleRelease` + `bundleRelease`, signed with the upload keystore from
   repo secrets (`ANDROID_KEYSTORE_BASE64` / `ANDROID_KEYSTORE_PASSWORD` /
   `ANDROID_KEY_ALIAS` / `ANDROID_KEY_PASSWORD`).
4. **Verifies both artifacts are signed by the pinned upload certificate**
   and fails the release on any mismatch — a wrongly-signed AAB uploaded to
   Play is not recoverable.
5. Publishes `kept-vX.Y.Z.apk` + `kept-vX.Y.Z.aab` as a GitHub Release
   (`--generate-notes`) and checks the public download URL resolves.

Watch it at `https://github.com/srjn45/kept/actions`. A manual
`workflow_dispatch` run of the same workflow builds and uploads the artifacts
as a run artifact **without** publishing a release — useful for smoke-testing
the pipeline.

## 4. Verify

```bash
gh release view vX.Y.Z --json assets --jq '.assets[].name'
# expect: kept-vX.Y.Z.aab and kept-vX.Y.Z.apk

curl -sL -o /dev/null -w '%{http_code} %{content_type}\n' \
  https://github.com/srjn45/kept/releases/latest/download/kept-vX.Y.Z.apk
# expect: 200 application/vnd.android.package-archive
```

The website needs no deploy for a release — its download buttons and the hero
"vX.Y.Z is live" banner version resolve the newest release dynamically. The
banner *tagline* is baked into `docs/index.html`; when the newest tag is ahead
of the page copy the script shows a generic "see what's new" instead, so
update the tagline only when a release is worth announcing.

## 5. Play Console

Upload the release's `kept-vX.Y.Z.aab` to the Play Console. The APK is only
for sideloading/testing; Play requires the AAB.

---

## iOS

Out of scope for now (no Apple Developer account). See
`doc/android-install.md` → *Out of scope (future)*.
