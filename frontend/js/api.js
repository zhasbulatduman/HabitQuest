// Shared helper for talking to the REST API.
// FastAPI returns { detail: "..." } or { detail: [ { msg: "..." } ] } for errors
function getErrorMessage(data) {
  if (data && Array.isArray(data.detail)) return data.detail[0].msg.replace('Value error, ', '');
  return (data && data.detail) || 'Server error.';
}

async function api(method, url, body) {
  let res;
  try {
    res = await fetch(url, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : {},
      body: body ? JSON.stringify(body) : undefined
    });
  } catch (err) {
    throw new Error('Cannot reach the server. Is the backend running (fastapi dev main.py)?');
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    // A protected request without a valid session: go to the login page.
    if (res.status === 401 && !url.startsWith('/api/auth/')) window.location.href = 'login.html';
    throw new Error(getErrorMessage(data));
  }
  return data;
}

const logoutLink = document.getElementById('logout');
if (logoutLink) {
  logoutLink.addEventListener('click', async (e) => {
    e.preventDefault();
    try {
      await api('POST', '/api/auth/logout');
      window.location.href = 'login.html';
    } catch (err) {
      alert(err.message);
    }
  });
}
