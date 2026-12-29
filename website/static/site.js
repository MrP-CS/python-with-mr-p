// The site works without this file. It adds the on-page player and the video filter.
(function () {
  // Player: nothing is requested from YouTube until someone asks for it, and playback
  // is started with YouTube's own play button.
  document.querySelectorAll('.player[data-id]').forEach(function (box) {
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'load';
    button.innerHTML = '<span>Load the video</span>';
    button.addEventListener('click', function () {
      var frame = document.createElement('iframe');
      frame.src = 'https://www.youtube-nocookie.com/embed/' + box.dataset.id + '?rel=0';
      frame.title = box.dataset.title;
      frame.allow = 'encrypted-media; picture-in-picture; fullscreen';
      frame.allowFullscreen = true;
      frame.referrerPolicy = 'strict-origin-when-cross-origin';
      box.replaceChildren(frame);
      frame.focus();
    });
    box.appendChild(button);
  });

  // Home page search: remember the words, in case the address can't carry them.
  var home = document.querySelector('.search');
  if (home) home.addEventListener('submit', function () {
    try { sessionStorage.setItem('q', home.q.value); } catch (e) { /* private browsing */ }
  });

  var filters = document.querySelector('.filters');
  if (!filters) return;
  var q = document.getElementById('q'), course = document.getElementById('course');
  var items = Array.prototype.slice.call(document.querySelectorAll('.results li'));
  var groups = Array.prototype.slice.call(document.querySelectorAll('[data-group]'));
  var count = document.getElementById('count');
  function apply() {
    var words = q.value.toLowerCase().split(/\s+/).filter(Boolean), shown = 0;
    items.forEach(function (li) {
      var ok = (!course.value || li.dataset.course === course.value) &&
        words.every(function (w) { return li.dataset.s.indexOf(w) > -1; });
      li.hidden = !ok;
      if (ok) shown++;
    });
    groups.forEach(function (g) { g.hidden = !g.querySelector('li:not([hidden])'); });
    count.textContent = shown ? shown + (shown === 1 ? ' video' : ' videos')
      : 'No videos match. Try fewer words, or choose all courses.';
  }
  var asked = new URLSearchParams(location.search).get('q');
  try { asked = asked || sessionStorage.getItem('q'); sessionStorage.removeItem('q'); } catch (e) { /* private browsing */ }
  if (asked) q.value = asked;
  filters.hidden = false;
  filters.addEventListener('input', apply);
  filters.addEventListener('submit', function (e) { e.preventDefault(); });
  apply();
})();
