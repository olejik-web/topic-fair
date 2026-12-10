(function () {
  'use strict';

  var params = new URLSearchParams(window.location.search);
  var defaults = document.body.dataset;
  var state = params.get('state') || defaults.defaultState || 'pub-topic';
  var role = params.get('role') || defaults.defaultRole || 'teacher';

  var EXAMPLE_TOPIC = 'Индексация полнотекстовых документов';
  var REASON = 'Квота занята теми, кого предпочел преподаватель.';
  var TOPICS = [
    { id: 't1', title: 'Классификация новостных текстов', quota: 3, received: true },
    { id: 't2', title: 'Нормализация реляционной схемы', quota: 2, received: false },
    { id: 't3', title: 'Поиск кратчайшего пути в графе', quota: 4, received: false }
  ];

  function esc(value) {
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  function goBack() {
    window.location.href = 'index.html';
  }

  document.querySelectorAll('input[name="role"]').forEach(function (radio) {
    radio.checked = radio.value === role;
    radio.addEventListener('change', function () {
      params.set('state', state);
      params.set('role', this.value);
      window.location.search = params.toString();
    });
  });

  function showSavedTopic() {
    document.getElementById('pt-form').classList.add('hidden');
    document.getElementById('pt-success').classList.remove('hidden');
    document.getElementById('pt-summary').innerHTML = '<strong>' + esc(EXAMPLE_TOPIC) + '</strong>, квота: 3<br>Предпочтения не указаны.';
  }

  function applyRole(currentRole, screenId) {
    var form = document.getElementById('pt-form');
    if (form && (screenId === 'pub-topic' || screenId === 'pub-saved')) {
      var success = document.getElementById('pt-success');
      if (currentRole === 'teacher' && screenId === 'pub-saved') {
        showSavedTopic();
      } else if (currentRole === 'teacher') {
        form.classList.remove('hidden');
        success.classList.add('hidden');
      } else {
        form.classList.add('hidden');
        success.classList.add('hidden');
      }
    }

    var my = document.getElementById('pl-my');
    if (my && (screenId === 'pref-list' || screenId === 'pref-tie')) {
      var avail = document.getElementById('pl-available');
      if (currentRole === 'student') {
        my.classList.remove('hidden');
        avail.classList.remove('hidden');
      } else {
        my.classList.add('hidden');
        avail.classList.add('hidden');
      }
    }

    var result = document.getElementById('mr-result');
    if (result && (screenId === 'my-result' || screenId === 'my-result-no-exp')) {
      var exp = document.getElementById('mr-explanations');
      var noExp = document.getElementById('mr-no-exp');
      var rule1 = document.getElementById('mr-rule1');
      var withReasons = screenId === 'my-result';
      if (currentRole === 'student') {
        result.classList.remove('hidden');
        rule1.classList.remove('hidden');
        exp.classList.toggle('hidden', !withReasons);
        noExp.classList.toggle('hidden', withReasons);
      } else {
        result.classList.add('hidden');
        exp.classList.add('hidden');
        noExp.classList.add('hidden');
        rule1.classList.add('hidden');
      }
    }
  }

  /* === UC-01: Публикация темы === */
  var ptSave = document.getElementById('pt-save');
  if (ptSave) {
    ptSave.addEventListener('click', function () {
      var name = document.getElementById('pt-name').value.trim() || 'Тема без названия';
      var quota = document.getElementById('pt-quota').value;
      var prefs = document.getElementById('pt-prefs').value.trim();
      document.getElementById('pt-form').classList.add('hidden');
      document.getElementById('pt-success').classList.remove('hidden');
      var summary = '<strong>' + esc(name) + '</strong>, квота: ' + esc(quota);
      if (prefs) summary += '<br>Предпочтения: ' + esc(prefs);
      else summary += '<br>Предпочтения не указаны.';
      document.getElementById('pt-summary').innerHTML = summary;
    });
  }

  var ptBack = document.getElementById('pt-back');
  if (ptBack) ptBack.addEventListener('click', goBack);

  /* === UC-02: Список предпочтений (ранг номером) === */
  var entryList = document.getElementById('pl-entry-list');
  if (entryList) {
    var plSave = document.getElementById('pl-save');
    var plDup = document.getElementById('pl-dup');
    var plJournal = document.getElementById('pl-journal');
    var plBack = document.getElementById('pl-back');

    var availableTopics = TOPICS.map(function (topic) {
      return { id: topic.id, title: topic.title, quota: topic.quota };
    });

    var entries = [];
    if (state === 'pref-tie') {
      entries = [
        { id: 't1', rank: '1' },
        { id: 't2', rank: '1' }
      ];
    }

    function renderAvailable() {
      var container = document.getElementById('pl-available');
      container.innerHTML = '<h3>Опубликованные темы</h3>';
      availableTopics.forEach(function (t) {
        var inEntries = entries.some(function (e) { return e.id === t.id; });
        if (!inEntries) {
          var div = document.createElement('div');
          div.className = 'topic-item';
          var name = document.createElement('span');
          name.textContent = t.title;
          var quota = document.createElement('span');
          quota.className = 'topic-quota';
          quota.textContent = 'квота: ' + t.quota;
          div.appendChild(name);
          div.appendChild(quota);
          div.style.cursor = 'pointer';
          div.addEventListener('click', function () {
            entries.push({ id: t.id, rank: '' });
            renderEntries();
            updateSave();
          });
          container.appendChild(div);
        }
      });
    }

    function renderEntries() {
      entryList.innerHTML = '';
      entries.forEach(function (e, idx) {
        var row = document.createElement('div');
        row.className = 'rank-entry';

        var numInput = document.createElement('input');
        numInput.className = 'rank-num';
        numInput.type = 'number';
        numInput.min = 1;
        numInput.value = e.rank;
        numInput.placeholder = '№';
        numInput.addEventListener('input', function () {
          entries[idx].rank = numInput.value;
          updateSave();
        });

        var topicSpan = document.createElement('span');
        topicSpan.className = 'rank-topic';
        var t = availableTopics.find(function (item) { return item.id === e.id; });
        if (t) {
          var name = document.createElement('span');
          name.textContent = t.title;
          var quota = document.createElement('span');
          quota.className = 'topic-quota';
          quota.textContent = 'квота: ' + t.quota;
          topicSpan.appendChild(name);
          topicSpan.appendChild(quota);
        }

        var removeDiv = document.createElement('span');
        removeDiv.className = 'rank-remove';
        var remBtn = document.createElement('button');
        remBtn.type = 'button';
        remBtn.textContent = 'Убрать';
        remBtn.addEventListener('click', function () {
          entries.splice(idx, 1);
          renderEntries();
          renderAvailable();
          updateSave();
        });
        removeDiv.appendChild(remBtn);

        row.appendChild(numInput);
        row.appendChild(topicSpan);
        row.appendChild(removeDiv);
        entryList.appendChild(row);
      });
    }

    function hasDupRanks() {
      var ranks = entries.map(function (e) { return e.rank; }).filter(function (r) { return r !== ''; });
      for (var i = 0; i < ranks.length; i++) {
        for (var j = i + 1; j < ranks.length; j++) {
          if (ranks[i] === ranks[j]) return true;
        }
      }
      return false;
    }

    function updateSave() {
      var empty = entries.some(function (e) { return e.rank === ''; });
      var dup = hasDupRanks();
      plSave.disabled = empty || dup;
      plDup.classList.toggle('hidden', !dup);
    }

    plSave.addEventListener('click', function () {
      plJournal.classList.remove('hidden');
    });
    plBack.addEventListener('click', goBack);

    renderAvailable();
    renderEntries();
    updateSave();
  }

  /* === UC-03: Мой результат === */
  var resultNode = document.getElementById('mr-result');
  if (resultNode) {
    var received = TOPICS.filter(function (topic) { return topic.received; })[0];
    var higher = TOPICS.filter(function (topic) { return !topic.received; });
    resultNode.textContent = 'Полученная тема: ' + received.title;
    var explanationList = document.getElementById('mr-explanation-list');
    higher.forEach(function (topic) {
      var item = document.createElement('div');
      item.className = 'explanation-item';
      var title = document.createElement('p');
      var strong = document.createElement('strong');
      strong.textContent = topic.title;
      title.appendChild(strong);
      var reason = document.createElement('p');
      reason.className = 'reason';
      reason.textContent = REASON;
      item.appendChild(title);
      item.appendChild(reason);
      explanationList.appendChild(item);
    });

    document.getElementById('mr-back').addEventListener('click', goBack);
  }

  applyRole(role, state);

})();
