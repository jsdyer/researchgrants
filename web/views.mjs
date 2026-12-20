const get = id => document.getElementById(id);
const intro = document.querySelector('.cover .intro');
const canadianIntro = intro.textContent;
const links = ['canada','europe'];
// Only link the cover illustration when the current edition contains the study.
const study = document.querySelector('.finds a[href*="573640-2022"]');
if (study) {
  get('plate').href = study.href;
  get('plate').querySelector('span').hidden = false;
}
function show(name) {
  for (const source of links) {
    get(source).hidden = source !== name;
    const link = get(source + '-tab');
    if (source === name) link.setAttribute('aria-current','page');
    else link.removeAttribute('aria-current');
  }
  get('sources').hidden = name === 'europe';
  intro.textContent = name === 'europe'
    ? 'Find EU research projects by topic, team or country. Compare two projects and see which institutions work together.'
    : canadianIntro;
  const path = name === 'europe' ? './europe.mjs' : './app.mjs?v=whale';
  import(path).catch(() => {
    get(name === 'europe' ? 'eu-status' : 'status').textContent = 'Could not load this search. Reload the page to try again.';
  });
}
for (const name of links) {
  get(name+'-tab').addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const url = new URL(location.href);
    if (name === 'europe') url.searchParams.set('view','europe');
    else url.searchParams.delete('view');
    url.hash = '';
    history.replaceState(null,'',url);
    show(name);
  });
}
show(new URL(location.href).searchParams.get('view') === 'europe' ? 'europe' : 'canada');
