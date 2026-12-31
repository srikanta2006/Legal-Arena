# LegalArena web client

From this directory, use Node 22.14 and npm. Install with `npm ci` and start with `npm run dev`. Open [the workspace](http://localhost:3000/#workspace) in a fresh tab and choose **Explore sample**. The sample works without inference.

For live use, follow [backend setup](../docs/installation.md). The public API origin defaults to `http://localhost:8000`. Set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` before building if the backend is elsewhere. Omit the trailing slash. Only the origin belongs here. Never put provider keys or an operator token in the client build.

The App Router entry in [page.tsx](src/app/page.tsx) selects views by URL fragment. [secureTrial.ts](src/components/secureTrial.ts) reads authenticated event streams. [moot.ts](src/components/moot.ts) manages turn revisions and checkpoint restoration. [Monitor.tsx](src/components/Monitor.tsx) separates case and operator access.

Use `npm run build` then `npm start` for a local production preview. See [browser tests](../docs/testing.md), [the walkthrough](../docs/user_guide.md) and [privacy](../docs/security.md).
