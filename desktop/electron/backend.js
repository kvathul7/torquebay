'use strict'

/**
 * Supervises the bundled Spring Boot service.
 *
 * Responsibilities, in the order they matter:
 *   - find a free loopback port so two copies (or another app) cannot collide
 *   - launch the JAR with the bundled Java runtime, with no console window
 *   - poll the health endpoint until the service is genuinely ready
 *   - surface a readable reason when it is not, instead of a blank window
 *   - shut it down gracefully when the app quits, and kill it if it refuses
 */

const { spawn } = require('child_process')
const fs = require('fs')
const http = require('http')
const net = require('net')
const path = require('path')

const HEALTH_PATH = '/api/health'
const START_TIMEOUT_MS = 90000
const POLL_INTERVAL_MS = 400
const SHUTDOWN_GRACE_MS = 8000

class BackendService {
  constructor({ javaPath, jarPath, dataDir, logPath, onLog }) {
    this.javaPath = javaPath
    this.jarPath = jarPath
    this.dataDir = dataDir
    this.logPath = logPath
    this.onLog = onLog || (() => {})
    this.process = null
    this.port = null
    this.stopping = false
    this.logStream = null
    this.recentOutput = []
  }

  get baseUrl() {
    return this.port ? `http://127.0.0.1:${this.port}` : null
  }

  /**
   * Asks the OS for a free port by binding to 0 and reading back what it gave
   * us. There is a theoretical race between releasing it and the JVM binding
   * it; on a single-user desktop that window is not worth more machinery.
   */
  static findFreePort() {
    return new Promise((resolve, reject) => {
      const server = net.createServer()
      server.unref()
      server.on('error', reject)
      server.listen(0, '127.0.0.1', () => {
        const { port } = server.address()
        server.close(() => resolve(port))
      })
    })
  }

  log(line) {
    const text = String(line).trimEnd()
    if (!text) return
    this.recentOutput.push(text)
    if (this.recentOutput.length > 200) this.recentOutput.shift()
    this.onLog(text)
    if (this.logStream) {
      this.logStream.write(`${new Date().toISOString()}  ${text}\n`)
    }
  }

  /** The last few lines, for the error dialog when startup fails. */
  tail(lines = 14) {
    return this.recentOutput.slice(-lines).join('\n')
  }

  async start() {
    if (!fs.existsSync(this.javaPath)) {
      throw new Error(
        `The bundled Java runtime is missing.\n\nExpected it at:\n${this.javaPath}\n\n` +
        'Reinstall TorqueBay to restore it.')
    }
    if (!fs.existsSync(this.jarPath)) {
      throw new Error(
        `The TorqueBay service is missing.\n\nExpected it at:\n${this.jarPath}\n\n` +
        'Reinstall TorqueBay to restore it.')
    }

    fs.mkdirSync(this.dataDir, { recursive: true })
    fs.mkdirSync(path.dirname(this.logPath), { recursive: true })
    this.logStream = fs.createWriteStream(this.logPath, { flags: 'a' })

    this.port = await BackendService.findFreePort()
    this.log(`Starting the workshop service on port ${this.port}`)
    this.log(`Business data directory: ${this.dataDir}`)

    const args = [
      // A desktop machine does not need a large heap, and capping it keeps
      // the application light on the 4 GB laptops this typically runs on.
      '-Xms96m',
      '-Xmx512m',
      '-XX:+UseSerialGC',
      '-Dfile.encoding=UTF-8',
      '-Djava.awt.headless=true',
      '-jar', this.jarPath,
      `--server.port=${this.port}`,
      '--server.address=127.0.0.1',
      `--app.data-dir=${this.dataDir.replace(/\\/g, '/')}`,
    ]

    this.process = spawn(this.javaPath, args, {
      cwd: path.dirname(this.jarPath),
      windowsHide: true,
      stdio: ['ignore', 'pipe', 'pipe'],
      detached: false,
    })

    this.process.stdout.on('data', (d) => this.log(d.toString()))
    this.process.stderr.on('data', (d) => this.log(d.toString()))

    this.process.on('exit', (code, signal) => {
      this.log(`Service exited with code ${code}${signal ? ` (${signal})` : ''}`)
      this.process = null
      if (!this.stopping && this.onExit) {
        this.onExit(code)
      }
    })

    this.process.on('error', (err) => {
      this.log(`Could not launch the service: ${err.message}`)
    })

    await this.waitUntilHealthy()
    this.log('The workshop service is ready')
    return this.baseUrl
  }

  waitUntilHealthy() {
    const deadline = Date.now() + START_TIMEOUT_MS
    return new Promise((resolve, reject) => {
      const attempt = () => {
        if (!this.process) {
          reject(new Error(
            'The TorqueBay service stopped while starting up.\n\n' +
            `Last output:\n${this.tail(10)}`))
          return
        }
        if (Date.now() > deadline) {
          reject(new Error(
            'The TorqueBay service did not finish starting within 90 seconds.\n\n' +
            `Last output:\n${this.tail(10)}`))
          return
        }
        this.probeHealth()
          .then((body) => {
            if (body && body.status === 'UP') {
              resolve(body)
            } else {
              setTimeout(attempt, POLL_INTERVAL_MS)
            }
          })
          .catch(() => setTimeout(attempt, POLL_INTERVAL_MS))
      }
      attempt()
    })
  }

  probeHealth() {
    return new Promise((resolve, reject) => {
      const req = http.get(
        { host: '127.0.0.1', port: this.port, path: HEALTH_PATH, timeout: 2500 },
        (res) => {
          let data = ''
          res.on('data', (chunk) => { data += chunk })
          res.on('end', () => {
            try {
              resolve(JSON.parse(data))
            } catch (e) {
              reject(e)
            }
          })
        })
      req.on('timeout', () => { req.destroy(new Error('health probe timed out')) })
      req.on('error', reject)
    })
  }

  /**
   * Graceful first: Spring Boot is configured with graceful shutdown, so
   * ending the process lets it finish in-flight requests and close the H2
   * database cleanly - which matters, because an unclean close can leave a
   * lock file behind that blocks the next launch.
   */
  async stop() {
    if (!this.process) {
      if (this.logStream) this.logStream.end()
      return
    }
    this.stopping = true
    const child = this.process
    this.log('Shutting the workshop service down')

    return new Promise((resolve) => {
      let settled = false
      const finish = () => {
        if (settled) return
        settled = true
        if (this.logStream) this.logStream.end()
        resolve()
      }

      child.once('exit', () => {
        this.log('Service stopped cleanly')
        finish()
      })

      try {
        child.kill()
      } catch (e) {
        this.log(`Could not signal the service: ${e.message}`)
      }

      // If it has not gone in time, take it down hard rather than leaving a
      // stray JVM holding the database open.
      setTimeout(() => {
        if (!settled && child.pid) {
          this.log('Service did not stop in time, forcing it')
          try {
            if (process.platform === 'win32') {
              spawn('taskkill', ['/pid', String(child.pid), '/f', '/t'],
                { windowsHide: true })
            } else {
              child.kill('SIGKILL')
            }
          } catch (e) {
            this.log(`Force stop failed: ${e.message}`)
          }
        }
        setTimeout(finish, 1200)
      }, SHUTDOWN_GRACE_MS)
    })
  }
}

module.exports = { BackendService }
