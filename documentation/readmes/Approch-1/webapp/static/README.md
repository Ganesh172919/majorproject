# Offline demo assets

The portal serves its styles, icons, charts and scripts directly from `/static`. It does not depend on a CDN during the demo. `project-mark.svg` and `approaches.svg` are original project artwork, not institutional marks. The same project mark is used by the React interface.

- `app.css`: compiled from `source.css` with Tailwind CSS 3.4.17 (MIT).
- `vendor/chart.umd.js`: Chart.js 4.4.8 (MIT, license header included).
- `vendor/fontawesome.css`, `vendor/webfonts`: Font Awesome Free 6.4.0 (CSS MIT; fonts SIL OFL 1.1, license notices in CSS).

After editing template utility classes, run from the repository root:

```powershell
npm exec --yes --package tailwindcss@3.4.17 -- tailwindcss --input Approch-1/webapp/static/source.css --content 'Approch-1/webapp/templates/index.html,Approch-1/webapp/static/research.js' --output Approch-1/webapp/static/app.css --minify
```
