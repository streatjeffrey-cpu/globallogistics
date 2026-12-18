# PrimeWay Global Express website

Plain static site: index.html, tracking.html, portal.html, admin.html, runtime.js, assets/.
No build step.

## Deploy on Render
1. Create a new GitHub repository and upload all files in this folder to its root.
2. In Render: New > Static Site > choose the repository.
3. Build command: leave empty. Publish directory: `.`
   (render.yaml is included if you prefer a Blueprint.)

## Notes
- Tracking, portal and admin data are demonstration data kept in the page.
- Admin sign-in is checked in the browser, so it is not real security. Add server-side authentication before relying on it.
- Replace the three photos in assets/ with licensed images before launch.
