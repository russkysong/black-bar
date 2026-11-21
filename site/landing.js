document.querySelectorAll('[data-copy]').forEach((button) => {
  const label = button.textContent
  button.addEventListener('click', async () => {
    const pre = document.getElementById(button.dataset.copy)
    const status = document.querySelector('[role="status"]')
    if (!pre || !status) return
    clearTimeout(button._copyTimer)
    try {
      await navigator.clipboard.writeText(pre.textContent)
      button.textContent = 'Copied ✓'
      status.textContent = 'Command copied. Paste it into your terminal when you’re ready.'
    } catch {
      const range = document.createRange()
      range.selectNodeContents(pre)
      const selection = window.getSelection()
      selection.removeAllRanges()
      selection.addRange(range)
      pre.focus()
      status.textContent = 'Command selected. Press Ctrl+C or ⌘C to copy.'
    }
    button._copyTimer = setTimeout(() => { button.textContent = label }, 2400)
  })
})
