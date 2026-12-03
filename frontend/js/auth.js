// Login and register forms: client-side validation, then a request to the API.
const errorBox = document.getElementById('error');
const loginForm = document.getElementById('login-form');
const registerForm = document.getElementById('register-form');

function isValidEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

async function send(url, body) {
  errorBox.textContent = '';
  try {
    await api('POST', url, body);
    window.location.href = 'dashboard.html';
  } catch (err) {
    errorBox.textContent = err.message;
  }
}

if (loginForm) {
  loginForm.addEventListener('submit', (e) => {
    e.preventDefault(); // stop the page from reloading
    const email = loginForm.email.value.trim();
    const password = loginForm.password.value;

    if (!isValidEmail(email)) { errorBox.textContent = 'Enter a valid email address.'; return; }
    if (password.length === 0) { errorBox.textContent = 'Enter your password.'; return; }

    send('/api/auth/login', { email, password });
  });
}

if (registerForm) {
  registerForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const username = registerForm.username.value.trim();
    const email = registerForm.email.value.trim();
    const password = registerForm.password.value;
    const confirm = registerForm.confirm.value;

    if (username.length < 3) { errorBox.textContent = 'Username must be at least 3 characters.'; return; }
    if (!isValidEmail(email)) { errorBox.textContent = 'Enter a valid email address.'; return; }
    if (password.length < 8) { errorBox.textContent = 'Password must be at least 8 characters.'; return; }
    if (password !== confirm) { errorBox.textContent = 'Passwords do not match.'; return; }

    send('/api/auth/register', { username, email, password });
  });
}
