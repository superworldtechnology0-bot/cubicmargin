# CubicMargin

CubicMargin is a shipping profit calculator for online sellers built with Next.js App Router, TypeScript, Tailwind CSS 4 and shadcn/ui. The default guest workspace runs without accounts or credentials. Firebase adds account sync and Cloudinary adds authenticated product photos.

## Run locally

Use Node.js 24 and npm.

```sh
npm ci
npm run dev
```

Open http://localhost:3000. Run `npm run build && npm start` for the production server. Public Firebase configuration is read at build time. Restart the dev server or rebuild after changes.

| Route | Capabilities |
| --- | --- |
| / | Interactive package demo, workflow and FAQ |
| /calculator | USD order economics, imperial or metric weights, DIM pricing, target margin, packaging estimates and printable report |
| /saved | Create, edit, duplicate, search, sort, attach a photo, export CSV and delete |
| /compare | Compare two saved orders, or view an example until two are saved |
| /account | Guest storage information or Firebase registration, sign-in, verification, password reset and sign-out |
| /privacy | Storage and provider disclosures |
| /api/photos | Server-only authenticated photo upload, read and delete |

The calculator rounds actual and dimensional weight up separately, then applies the larger. Shipping equals a base charge plus a rate per billable weight unit. For a known quote set the variable rate to zero. Margin includes percentage fees on the full sale price. Suggested prices round up to cents using the percentage fee before rounding. Switching units converts the measurements and rate and selects the new system’s example divisor. Check the divisor and rate against the shipping contract. The app does not purchase labels or fetch live carrier quotes.

## Configure cloud services

1. Create or select a Firebase project, register a web app and enable Email/Password in Authentication. Add the production hostname to authorized domains. Create the default Firestore database in Native mode. Use a dedicated project or review existing rules before publishing this project's rules.
2. For a shared project, merge the `cubicmarginUsers` block from `firestore.rules` into its existing rules, check for broader grants, and run the project’s normal rules release. Uploading this file alone replaces the entire active ruleset. For a dedicated empty project, use `firebase deploy --only firestore:rules --project YOUR_PROJECT_ID`. CubicMargin writes to `cubicmarginUsers/{uid}/scenarios/{id}`. Firebase Auth accounts are shared across web apps within a project. Documents store a size-limited JSON payload that the application validates. The app does not need a Firebase service account key.
3. Copy `.env.example` to `.env.local` for local use. Set `NEXT_PUBLIC_FIREBASE_API_KEY` from the registered web app and `FIREBASE_PROJECT_ID` or `NEXT_PUBLIC_FIREBASE_PROJECT_ID`. The default auth domain is derived from the project ID. Set `NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN` for a custom domain. The API key must allow Firebase Authentication and Firestore. The photo handler uses Identity Toolkit accounts:lookup on the server.
4. Set CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET only on the server. Keep the secret out of client variables, logs and Git. The photo route checks Firebase identity and verified email, re-encodes JPEGs with Sharp and uses authenticated Cloudinary delivery. Use a dedicated Cloudinary product environment and provider usage limits before public registration. Cloud photo uploads require both integrations.
5. In Vercel, connect this GitHub repository on main and select the Next.js preset at the repository root. Set the same variables in the intended environment, then deploy. Never configure the emulator flag in Vercel. Claiming a temporary deployment keeps the app under your account but does not connect Firebase or Cloudinary.

### Optional web config lookup

If you already have the Firebase web API key, skip this step. Otherwise run `npm run configure` locally with `FIREBASE_PROJECT_ID`, `FIREBASE_CLIENT_EMAIL` and a fresh `FIREBASE_PRIVATE_KEY` from a private environment. The setup identity needs read access to the Firebase app configuration. The script requests a read-only scope. Set `FIREBASE_WEB_APP_ID` when the project lacks a uniquely named CubicMargin web app. The script writes only the three public Firebase settings to the ignored `.env.local` file. Copy just those public settings to Vercel, along with the three server-side Cloudinary settings. Keep privileged provisioning credentials out of builds and deployments.

Guest records are scoped to one browser origin. Export them before changing domains or clearing site data. Signing in switches libraries and never uploads guest data automatically. Guest photos are compressed thumbnails. CSV export includes the filtered scenarios and excludes images.

## Verification

```sh
npm run check
npm test
npm run build
```

The Node tests exercise pricing, validation, export and the photo handler with simulated external responses. Use Python with Playwright and Chromium for the browser workflow. The script creates temporary scenarios in an isolated browser profile.

```sh
python tests/workflow.py http://localhost:3000
```

For emulator checks use Java 21 and the following commands in separate terminals. The demo project is isolated from production Firebase. Do not supply real credentials.

```sh
npx firebase-tools@14.27.0 emulators:start --project demo-cubicmargin --only auth,firestore
```

```sh
NEXT_PUBLIC_FIREBASE_PROJECT_ID=demo-cubicmargin NEXT_PUBLIC_FIREBASE_API_KEY=demo-key NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=demo-cubicmargin.firebaseapp.com NEXT_PUBLIC_USE_EMULATORS=true npm run dev -- --webpack -p 3010
```

```sh
node tests/firestore.mjs
python tests/workflow.py http://localhost:3010 --emulators
```

After configuring real services, verify email delivery, sign in on two devices and confirm a scenario and its photo persist and delete correctly. Firestore and Cloudinary changes are separate operations, so a provider interruption can require a retry.
