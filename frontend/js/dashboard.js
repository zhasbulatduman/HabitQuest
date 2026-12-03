// Dashboard logic: habits and statistics come from the REST API.
const errorBox = document.getElementById('error');
const list = document.getElementById('habit-list');
const titleInput = document.getElementById('habit-title');
const difficultyInput = document.getElementById('habit-difficulty');
const submitButton = document.getElementById('submit-button');
const cancelButton = document.getElementById('cancel-button');
const formHeading = document.getElementById('form-heading');

let habits = [];
let editingId = null; // id of the habit being edited, or null when adding

function showError(message) {
  errorBox.textContent = message;
}

function makeButton(text, className, onClick) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = className;
  button.textContent = text;
  button.addEventListener('click', onClick);
  return button;
}

function renderStats(stats) {
  document.getElementById('level').textContent = stats.level;
  document.getElementById('streak').textContent = stats.streak;
  document.getElementById('xp-fill').style.width = (stats.xpInLevel / stats.xpPerLevel) * 100 + '%';
  document.getElementById('xp-text').textContent = stats.xpInLevel + ' / ' + stats.xpPerLevel + ' XP to next level';
}

function renderHabits() {
  list.innerHTML = '';
  if (habits.length === 0) {
    list.textContent = 'No habits yet. Add your first one above.';
    return;
  }
  habits.forEach((habit) => {
    const row = document.createElement('div');
    row.className = 'habit' + (habit.done ? ' done' : '');

    const checkbox = document.createElement('input');
    checkbox.type = 'checkbox';
    checkbox.checked = habit.done;
    checkbox.setAttribute('aria-label', 'Done today: ' + habit.title);
    checkbox.addEventListener('change', () => toggleHabit(habit.id));

    const title = document.createElement('span');
    title.className = 'title';
    title.textContent = habit.title; // textContent protects against XSS

    const diff = document.createElement('span');
    diff.className = 'diff';
    diff.textContent = habit.difficulty;

    row.append(
      checkbox, title, diff,
      makeButton('Edit', 'small', () => startEdit(habit)),
      makeButton('Delete', 'small danger', () => deleteHabit(habit.id))
    );
    list.appendChild(row);
  });
}

// GET: load habits and statistics from the server
async function load() {
  try {
    const [habitData, profile] = await Promise.all([api('GET', '/api/habits'), api('GET', '/api/profile')]);
    habits = habitData;
    renderHabits();
    renderStats(profile.stats);
  } catch (err) {
    showError(err.message);
  }
}

// Runs a change on the server, then reloads so the screen matches the database.
async function change(method, url, body) {
  showError('');
  try {
    await api(method, url, body);
    await load();
    return true;
  } catch (err) {
    await load(); // for example, put a checkbox back after a failed request
    showError(err.message);
    return false;
  }
}

// PATCH: send only the field that changes
function toggleHabit(id) {
  const habit = habits.find((h) => h.id === id);
  change('PATCH', '/api/habits/' + id, { done: !habit.done });
}

async function deleteHabit(id) {
  if (await change('DELETE', '/api/habits/' + id)) {
    if (editingId === id) resetForm();
  }
}

function startEdit(habit) {
  editingId = habit.id;
  titleInput.value = habit.title;
  difficultyInput.value = habit.difficulty;
  formHeading.textContent = 'Edit habit';
  submitButton.textContent = 'Save';
  cancelButton.hidden = false;
  showError('');
  titleInput.focus();
}

function resetForm() {
  editingId = null;
  titleInput.value = '';
  difficultyInput.value = 'easy';
  formHeading.textContent = 'Add habit';
  submitButton.textContent = 'Add';
  cancelButton.hidden = true;
}

cancelButton.addEventListener('click', () => { resetForm(); showError(''); });

// POST creates a new habit, PATCH updates an existing one
document.getElementById('add-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const title = titleInput.value.trim();
  if (title.length < 2) { showError('Habit title must be at least 2 characters.'); return; }
  if (title.length > 60) { showError('Habit title must be 60 characters or less.'); return; }

  const body = { title, difficulty: difficultyInput.value };
  submitButton.disabled = true; // prevents double submit
  const saved = editingId === null
    ? await change('POST', '/api/habits', body)
    : await change('PATCH', '/api/habits/' + editingId, body);
  submitButton.disabled = false;
  if (saved) resetForm(); // keep the text if the server rejected it
});

load();
