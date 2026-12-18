const { app, BrowserWindow, dialog } = require('electron');
const { spawn } = require('node:child_process');
const path = require('node:path');
const fs = require('node:fs');

const isDev = !app.isPackaged;
const root = isDev ? path.resolve(__dirname, '..') : process.resourcesPath;
const backendRoot = isDev ? root : process.resourcesPath;
const backendPython = isDev
  ? path.join(root, '.venv', 'Scripts', 'python.exe')
  : path.join(root, 'runtime', '.venv', 'Scripts', 'python.exe');
let backend;
let windowRef;

function startBackend() {
  if (!fs.existsSync(backendPython)) throw new Error('لم يتم العثور على بيئة Python الخاصة بالمشروع (.venv).');
  backend = spawn(backendPython, ['-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', '8000'], {
    cwd: backendRoot,
    env: { ...process.env, PYTHONPATH: [backendRoot, process.env.PYTHONPATH].filter(Boolean).join(path.delimiter) },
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
      const response = await fetch('http://127.0.0.1:8000/api/status');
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
    startBackend();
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
