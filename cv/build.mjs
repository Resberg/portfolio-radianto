// Run: npm run cv. Prints cv/cv.html to the PDF behind the CV button (needs Edge or Chrome on Windows).
import { execFileSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const browser = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find(existsSync)
if (!browser) throw new Error('Edge or Chrome not found')
execFileSync(browser, ['--headless', '--no-pdf-header-footer', `--print-to-pdf=${resolve('public/CV-Radianto-Al-Halim.pdf')}`, pathToFileURL(resolve('cv/cv.html')).href], { stdio: 'inherit' })
