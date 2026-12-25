const { app, BrowserWindow, dialog } = require('electron');
const { spawn } = require('node:child_process');
const path = require('node:path');
const fs = require('node:fs');
const net = require('node:net');

const isDev = !app.isPackaged;
const root = isDev ? path.resolve(__dirname, '..') : process.resourcesPath;
const backendRoot = isDev ? root : process.resourcesPath;
const backendPython = isDev
  ? path.join(root, '.venv', 'Scripts', 'python.exe')
  : path.join(root, 'runtime', 'python', 'python.exe');
let backend;
let windowRef;
let backendExit;
let backendOutput = '';
let backendUrl;

const hasInstanceLock = app.requestSingleInstanceLock();
if (!hasInstanceLock) app.quit();
app.on('second-instance', () => {
  if (windowRef) {
    if (windowRef.isMinimized()) windowRef.restore();
    windowRef.show();
    windowRef.focus();
  }
});

function selectBackendPort() {
  return new Promise((resolve, reject) => {
    const listener = net.createServer();
    listener.once('error', reject);
    listener.listen(0, '127.0.0.1', () => {
      const port = listener.address().port;
      listener.close((error) => error ? reject(error) : resolve(port));
    });
  });
}

function startBackend(port) {
  if (!fs.existsSync(backendPython)) throw new Error('لم يتم العثور على مفسر Python المضمّن مع التطبيق.');
  backendUrl = `http://127.0.0.1:${port}`;
  backend = spawn(backendPython, ['-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', String(port)], {
    cwd: backendRoot,
    env: { ...process.env, PYTHONPATH: [backendRoot, process.env.PYTHONPATH].filter(Boolean).join(path.delimiter) },
    windowsHide: true,
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  const captureOutput = (chunk) => { backendOutput = (backendOutput + chunk.toString()).slice(-4000); };
  backend.stdout.on('data', captureOutput);
  backend.stderr.on('data', captureOutput);
  backend.on('error', (error) => { backendExit = error.message; });
  backend.on('exit', (code) => {
    backendExit = `انتهى الخادم بالرمز ${code}.`;
  });
}

async function waitForBackend() {
  for (let attempt = 0; attempt < 40; attempt++) {
    if (backendExit) throw new Error(`${backendExit}\n${backendOutput}`);
    try {
      const response = await fetch(`${backendUrl}/api/status`, { signal: AbortSignal.timeout(2500) });
      if (backendExit) throw new Error(backendExit);
      if (response.ok) return;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new Error('الخادم لم يستجب على المنفذ 8000. تحقق مما إذا كانت هناك نسخة أخرى قيد التشغيل.');
}

async function createWindow() {
  windowRef = new BrowserWindow({
    width: 1440,
    height: 940,
    minWidth: 980,
    minHeight: 700,
    backgroundColor: '#06101a',
    autoHideMenuBar: true,
    webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true },
  });
  if (isDev) {
    const url = new URL('http://127.0.0.1:5173');
    url.searchParams.set('api', backendUrl);
    await windowRef.loadURL(url.toString());
  } else {
    await windowRef.loadFile(path.join(app.getAppPath(), 'dist', 'index.html'), { query: { api: backendUrl } });
  }
}

app.whenReady().then(async () => {
  if (!hasInstanceLock) return;
  const loginPreference = path.join(app.getPath('userData'), 'login-preference.json');
  const configureLogin = (enabled) => {
    app.setLoginItemSettings({ openAtLogin: enabled, path: process.execPath });
    fs.mkdirSync(path.dirname(loginPreference), { recursive: true });
    fs.writeFileSync(loginPreference, JSON.stringify({ enabled }));
  };
  if (process.argv.includes('--disable-autostart')) {
    if (process.platform === 'win32') configureLogin(false);
    app.quit();
    return;
  }
  if (process.argv.includes('--enable-autostart')) {
    if (process.platform === 'win32') configureLogin(true);
  } else if (app.isPackaged && process.platform === 'win32' && !fs.existsSync(loginPreference)) {
    try { configureLogin(true); } catch (error) { console.warn('تعذر تفعيل التشغيل عند تسجيل الدخول:', error); }
  }
  try {
    startBackend(await selectBackendPort());
    await waitForBackend();
    await createWindow();
    if (process.argv.includes('--hidden')) windowRef.hide();
  } catch (error) {
    dialog.showErrorBox('J.A.R.V.I.S Blue Edition', error.message);
    app.quit();
  }
});

app.on('before-quit', () => {
  app.isQuitting = true;
  if (backend && !backend.killed) backend.kill();
});

app.on('window-all-closed', () => app.quit());
