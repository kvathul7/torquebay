'use strict'

/**
 * The only bridge between the web interface and the desktop shell.
 *
 * Context isolation is on and Node is off in the renderer, so the UI can only
 * reach the handful of operations exposed here - nothing else from Electron
 * or Node is reachable from page code.
 */

const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('torqueBay', {
  /** Version, where data is kept, where the log is. */
  info: () => ipcRenderer.invoke('app:info'),

  /** Opens the business data folder in File Explorer. */
  openDataFolder: () => ipcRenderer.invoke('app:openDataFolder'),

  /** Opens a file, but only inside the application's own data folder. */
  openPath: (target) => ipcRenderer.invoke('app:openPath', target),

  /** True whenever the UI is running inside the desktop shell. */
  isDesktop: true,
})
