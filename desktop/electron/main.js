'use strict'

/**
 * TorqueBay - Electron main process.
 *
 * The user double-clicks one icon and gets a working application: this file
 * starts the bundled service, holds a splash screen until it answers, then
 * opens the window onto it. No terminal, no browser, no manual steps.
 */

const { app, BrowserWindow, dialog, ipcMain, Menu, shell } = require('electron')
const fs = require('fs')
const path = require('path')
const { BackendService } = require('./backend')

const IS_DEV = process.env.TB_DEV === '1' || !app.isPackaged
const APP_NAME = 'TorqueBay'

// Pin the name before anything reads app.getPath('userData'). Without this,
// an unpackaged run would use the package.json name and a packaged run the
// product name, so the two would read different databases - and the
// uninstaller, which hard-codes this folder, would miss the real one.
app.setName(APP_NAME)

let mainWindow = null
let splashWindow = null
let backend = null
let quitting = false

// ---------------------------------------------------------------- locations

/**
 * Business data lives in the Windows roaming profile, deliberately outside
 * the installation folder, so updating or uninstalling the application never
 * touches the workshop's records.
 *
 *   %APPDATA%\TorqueBay\data
 */
function dataDirectory() {
  return path.join(app.getPath('userData'), 'data')
}

function logFile() {
  return path.join(app.getPath('userData'), 'logs', 'torquebay.log')
}

function resourcePath(...parts) {
  // Packaged: resources sit beside app.asar. Development: in the project.
  const base = app.isPackaged
    ? process.resourcesPath
    : path.join(__dirname, '..')
  return path.join(base, ...parts)
}

function javaExecutable() {
  return resourcePath('runtime', 'bin', 'javaw.exe')
}

function backendJar() {
  return app.isPackaged
    ? resourcePath('backend', 'torquebay-backend.jar')
    : resourcePath('resources', 'torquebay-backend.jar')
}

// -------------------------------------------------------- single instance

/**
 * Two copies would fight over the H2 database file and the port. The second
 * launch hands focus to the window that is already open instead.
 */
const gotTheLock = app.requestSingleInstanceLock()
if (!gotTheLock) {
  app.quit()
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore()
      mainWindow.show()
      mainWindow.focus()
    }
  })
}

// ------------------------------------------------------------------ windows

function createSplash() {
  splashWindow = new BrowserWindow({
    width: 520,
    height: 320,
    frame: false,
    resizable: false,
    movable: true,
    show: false,
    center: true,
    backgroundColor: '#0E1013',
    alwaysOnTop: true,
    skipTaskbar: false,
    title: APP_NAME,
    icon: path.join(__dirname, '..', 'build', 'icon.ico'),
    webPreferences: {
      preload: path.join(__dirname, 'splash-preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  })
  splashWindow.loadFile(path.join(__dirname, 'splash.html'))
  splashWindow.once('ready-to-show', () => splashWindow.show())
  splashWindow.on('closed', () => { splashWindow = null })
}

function splashStatus(message) {
  if (splashWindow && !splashWindow.isDestroyed()) {
    splashWindow.webContents.send('splash:status', message)
  }
}

function createMainWindow(url) {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1080,
    minHeight: 680,
    show: false,
    backgroundColor: '#0E1013',
    title: APP_NAME,
    icon: path.join(__dirname, '..', 'build', 'icon.ico'),
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
      spellcheck: false,
      // The UI is served from our own loopback origin, so this stays on.
      webSecurity: true,
    },
  })

  mainWindow.loadURL(url)

  mainWindow.once('ready-to-show', () => {
    mainWindow.show()
    mainWindow.maximize()
    if (splashWindow && !splashWindow.isDestroyed()) {
      splashWindow.close()
    }
    // Only when explicitly asked for. Running unpackaged is not on its own a
    // reason to throw a DevTools window in front of the application.
    if (process.env.TB_DEVTOOLS === '1') {
      mainWindow.webContents.openDevTools({ mode: 'detach' })
    }
  })

  // Links to anywhere other than our own service open in the real browser,
  // never inside the application window.
  mainWindow.webContents.setWindowOpenHandler(({ url: target }) => {
    if (target.startsWith(backend.baseUrl)) {
      return { action: 'allow' }
    }
    shell.openExternal(target)
    return { action: 'deny' }
  })

  mainWindow.webContents.on('will-navigate', (event, target) => {
    if (!target.startsWith(backend.baseUrl)) {
      event.preventDefault()
      shell.openExternal(target)
    }
  })

  // If the renderer dies, offer to reload rather than leaving a grey window.
  mainWindow.webContents.on('render-process-gone', (_event, details) => {
    if (quitting) return
    const choice = dialog.showMessageBoxSync(mainWindow, {
      type: 'warning',
      title: APP_NAME,
      message: 'The TorqueBay window stopped responding.',
      detail: `Reason: ${details.reason}\n\nYour data is safe. Reload the window?`,
      buttons: ['Reload', 'Close TorqueBay'],
      defaultId: 0,
      cancelId: 1,
    })
    if (choice === 0) {
      mainWindow.reload()
    } else {
      app.quit()
    }
  })

  mainWindow.on('close', (event) => {
    if (quitting) return
    event.preventDefault()
    app.quit()
  })

  mainWindow.on('closed', () => { mainWindow = null })

  buildMenu()
}

// --------------------------------------------------------------------- menu

function buildMenu() {
  const template = [
    {
      label: '&File',
      submenu: [
        {
          label: 'Open the data folder',
          click: () => shell.openPath(dataDirectory()),
        },
        {
          label: 'Open the log file',
          click: () => shell.openPath(logFile()),
        },
        { type: 'separator' },
        { role: 'quit', label: 'Exit TorqueBay' },
      ],
    },
    {
      label: '&Edit',
      submenu: [
        { role: 'undo' }, { role: 'redo' }, { type: 'separator' },
        { role: 'cut' }, { role: 'copy' }, { role: 'paste' },
        { role: 'selectAll' },
      ],
    },
    {
      label: '&View',
      submenu: [
        { role: 'reload', label: 'Reload' },
        { type: 'separator' },
        { role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' },
        { type: 'separator' },
        { role: 'togglefullscreen' },
        ...(IS_DEV ? [{ role: 'toggleDevTools' }] : []),
      ],
    },
    {
      label: '&Help',
      submenu: [
        {
          label: 'About TorqueBay',
          click: () => {
            dialog.showMessageBox(mainWindow, {
              type: 'info',
              title: `About ${APP_NAME}`,
              message: `${APP_NAME}  1.0.0`,
              detail:
                'Job cards, invoicing, inventory and reporting for vehicle ' +
                'modification and service workshops.\n\n' +
                `Your business data is stored on this PC at:\n${dataDirectory()}\n\n` +
                'The application works entirely offline. Keep a copy of that ' +
                'folder somewhere safe.',
              buttons: ['Close', 'Open the data folder'],
              defaultId: 0,
            }).then(({ response }) => {
              if (response === 1) shell.openPath(dataDirectory())
            })
          },
        },
      ],
    },
  ]
  Menu.setApplicationMenu(Menu.buildFromTemplate(template))
}

// ---------------------------------------------------------- IPC for the UI

function registerIpc() {
  ipcMain.handle('app:info', () => ({
    version: app.getVersion(),
    dataDirectory: dataDirectory(),
    logFile: logFile(),
    isPackaged: app.isPackaged,
    platform: process.platform,
  }))

  ipcMain.handle('app:openDataFolder', () => shell.openPath(dataDirectory()))

  ipcMain.handle('app:openPath', (_event, target) => {
    // Only ever open something inside the application's own data folder.
    const resolved = path.resolve(target)
    if (!resolved.startsWith(path.resolve(app.getPath('userData')))) {
      return 'refused'
    }
    return shell.openPath(resolved)
  })
}

// ------------------------------------------------------------------ startup

async function startEverything() {
  createSplash()
  splashStatus('Preparing the workshop service')

  backend = new BackendService({
    javaPath: javaExecutable(),
    jarPath: backendJar(),
    dataDir: dataDirectory(),
    logPath: logFile(),
    onLog: (line) => {
      if (IS_DEV) process.stdout.write(`[backend] ${line}\n`)
      if (line.includes('Flyway')) splashStatus('Preparing your database')
      else if (line.includes('Tomcat started')) splashStatus('Almost ready')
      else if (line.includes('Started TorqueBayApplication')) splashStatus('Opening TorqueBay')
    },
  })

  // A crash after startup should tell the user, not vanish silently.
  backend.onExit = (code) => {
    if (quitting) return
    dialog.showMessageBoxSync({
      type: 'error',
      title: APP_NAME,
      message: 'The TorqueBay service stopped unexpectedly.',
      detail:
        `Exit code: ${code}\n\nYour data has not been lost. Close TorqueBay ` +
        `and open it again.\n\nThe log file is at:\n${logFile()}`,
      buttons: ['Close TorqueBay'],
    })
    quitting = true
    app.quit()
  }

  try {
    splashStatus('Starting the workshop service')
    const url = await backend.start()
    splashStatus('Opening TorqueBay')
    createMainWindow(url)
  } catch (err) {
    if (splashWindow && !splashWindow.isDestroyed()) splashWindow.close()
    const choice = dialog.showMessageBoxSync({
      type: 'error',
      title: APP_NAME,
      message: 'TorqueBay could not start.',
      detail: `${err.message}\n\nThe full log is at:\n${logFile()}`,
      buttons: ['Open the log file', 'Close'],
      defaultId: 1,
      cancelId: 1,
    })
    if (choice === 0) await shell.openPath(logFile())
    quitting = true
    app.quit()
  }
}

// ------------------------------------------------------------- app lifecycle

app.setAppUserModelId('com.torquebay.workshop')

app.whenReady().then(() => {
  registerIpc()
  startEverything()

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) startEverything()
  })
})

app.on('window-all-closed', () => {
  // Windows: closing the window means closing the application.
  app.quit()
})

/**
 * The single place the service is stopped. Quitting is held back until the
 * database has been closed cleanly, because an interrupted H2 shutdown can
 * leave a lock file that blocks the next launch.
 */
app.on('before-quit', async (event) => {
  if (quitting) return
  event.preventDefault()
  quitting = true

  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.hide()
  }

  try {
    if (backend) await backend.stop()
  } catch (e) {
    // Nothing useful to show the user at this point.
  }
  app.exit(0)
})

process.on('uncaughtException', (err) => {
  try {
    fs.appendFileSync(logFile(),
      `${new Date().toISOString()}  UNCAUGHT  ${err.stack || err}\n`)
  } catch (e) {
    // The log is best effort during a crash.
  }
  if (!quitting) {
    dialog.showErrorBox(APP_NAME,
      `Something went wrong inside TorqueBay.\n\n${err.message}\n\n` +
      `The log file is at:\n${logFile()}`)
  }
})
