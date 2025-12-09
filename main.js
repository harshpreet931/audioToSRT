const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

function createWindow() {
  const win = new BrowserWindow({
    width: 1200,
    height: 900,
    minWidth: 800,
    minHeight: 600,
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false
    },
    titleBarStyle: 'hidden', // Allows full custom layout with native traffic lights overlay
    trafficLightPosition: { x: 20, y: 22 }, // Position lights nicely
    backgroundColor: '#09090b',
    icon: path.join(__dirname, 'logo.png'),
    show: false
  });

  win.loadFile('index.html');

  win.once('ready-to-show', () => {
    win.show();
  });
}

app.whenReady().then(() => {
  createWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

// IPC Handlers

ipcMain.handle('select-file', async () => {
  const result = await dialog.showOpenDialog({
    properties: ['openFile'],
    filters: [{ name: 'Audio', extensions: ['mp3', 'wav', 'm4a', 'flac'] }]
  });
  return result.filePaths[0];
});

ipcMain.on('convert-audio', (event, { filePath, model, maxChars, maxDuration }) => {
  const pythonCmd = 'python3'; 
  const args = [
    path.join(__dirname, 'audio_to_srt.py'),
    filePath,
    '--model', model,
    '--max-chars', maxChars,
    '--max-duration', maxDuration
  ];

  const process = spawn(pythonCmd, args);

  process.stdout.on('data', (data) => {
    event.reply('conversion-log', data.toString());
  });

  process.stderr.on('data', (data) => {
    event.reply('conversion-log', data.toString());
  });

  process.on('close', (code) => {
    if (code === 0) {
      event.reply('conversion-complete', 'Conversion successful!');
    } else {
      event.reply('conversion-error', `Process exited with code ${code}`);
    }
  });
});
