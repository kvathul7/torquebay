'use strict'

/**
 * Minimal preload for the splash window: it only forwards progress messages
 * from the main process into the page. Nothing else is exposed.
 */

const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('splash', {
  onStatus: (handler) => {
    ipcRenderer.on('splash:status', (_event, message) => handler(message))
  },
})
