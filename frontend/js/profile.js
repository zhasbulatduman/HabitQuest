// Profile page: user information and statistics.
async function loadProfile() {
  try {
    const { user, stats } = await api('GET', '/api/profile');
    const values = { ...user, ...stats };
    document.querySelectorAll('[data-field]').forEach((el) => {
      el.textContent = values[el.dataset.field];
    });
    document.getElementById('avatar').textContent = user.username[0].toUpperCase();
  } catch (err) {
    document.getElementById('error').textContent = err.message;
  }
}

loadProfile();
