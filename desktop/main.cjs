const { app, BrowserWindow, dialog } = require('electron');
const { spawn } = require('node:child_process');
const path = require('node:path');
const fs = require('node:fs');
const crypto = require('node:crypto');

const isDev = !app.isPackaged;
const root = isDev ? path.resolve(__dirname, '..') : process.resourcesPath;
const backendRoot = isDev ? root : process.resourcesPath;
const backendPython = isDev
  ? path.join(root, '.venv', 'Scripts', 'python.exe')
  : path.join(process.resourcesPath, 'runtime', 'python', 'python.exe');
let backend;
let rustCore;
let windowRef;

function getDeviceToken() {
  const tokenPath = path.join(app.getPath('userData'), 'device.token');
  fs.mkdirSync(path.dirname(tokenPath), { recursive: true });
  try {
    const existing = fs.readFileSync(tokenPath, 'utf8').trim();
    if (existing.length >= 32) return existing;
  } catch {}
  const token = crypto.randomBytes(48).toString('base64url');
  fs.writeFileSync(tokenPath, token, { encoding: 'utf8', mode: 0o600 });
  return token;
}

function startRustCore(deviceToken) {
  const executable = isDev
    ? path.join(root, 'runtime', 'bin', 'jarvis-core.exe')
    : path.join(process.resourcesPath, 'runtime', 'bin', 'jarvis-core.exe');
  if (!fs.existsSync(executable)) {
    if (isDev) return false;
    throw new Error('لم يتم العثور على محرك Rust المضمّن مع التطبيق.');
  }
  rustCore = spawn(executable, [], {
    cwd: path.dirname(executable),
    env: { ...process.env, JARVIS_DEVICE_TOKEN: deviceToken, JARVIS_BIND: '127.0.0.1:8765' },
    windowsHide: true,
    stdio: 'ignore',
  });
  rustCore.on('error', (error) => dialog.showErrorBox('تعذر تشغيل Rust Core', error.message));
  return true;
}

async function waitForRustCore(deviceToken) {
  if (!rustCore) return;
  for (let attempt = 0; attempt < 40; attempt++) {
    try {
      const response = await fetch('http://127.0.0.1:8765/api/status', {
        headers: { Authorization: `Bearer ${deviceToken}` },
      });
      if (response.ok) return;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  throw new Error('محرك Rust لم يستجب على المنفذ 8765.');
}

function startBackend(deviceToken) {
  if (!fs.existsSync(backendPython)) throw new Error('لم يتم العثور على مفسر Python المضمّن مع التطبيق.');
  backend = spawn(backendPython, ['-m', 'uvicorn', 'backend.main:app', '--host', '0.0.0.0', '--port', '8000'], {
    cwd: backendRoot,
    env: {
      ...process.env,
      PYTHONPATH: [backendRoot, process.env.PYTHONPATH].filter(Boolean).join(path.delimiter),
      JARVIS_DEVICE_TOKEN: deviceToken,
    },
    windowsHide: true,
    stdio: 'ignore',
  });
  backend.on('error', (error) => dialog.showErrorBox('تعذر تشغيل خادم JARVIS', error.message));
  backend.on('exit', (code) => {
    if (!app.isQuitting && code && code !== 1) dialog.showErrorBox('توقف خادم JARVIS', `انتهى الخادم بالرمز ${code}.`);
  });
}

async function waitForBackend() {
  for (let attempt = 0; attempt < 40; attempt++) {
    try {
      const response = await fetch('http://127.0.0.1:8000/health');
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
  if (isDev) await windowRef.loadURL('http://127.0.0.1:5173');
  else await windowRef.loadFile(path.join(app.getAppPath(), 'dist', 'index.html'));
}

app.whenReady().then(async () => {
  if (process.argv.includes('--disable-autostart')) {
    app.setLoginItemSettings({ openAtLogin: false });
    app.quit();
    return;
  }
  if (process.argv.includes('--enable-autostart')) {
    app.setLoginItemSettings({ openAtLogin: true, path: process.execPath, args: ['--hidden'] });
  }
  try {
    const deviceToken = getDeviceToken();
    startRustCore(deviceToken);
    await waitForRustCore(deviceToken);
    startBackend(deviceToken);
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
  if (rustCore && !rustCore.killed) rustCore.kill();
});

app.on('window-all-closed', () => app.quit());
