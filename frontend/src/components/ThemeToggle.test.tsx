import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it } from 'vitest'
import ThemeToggle from './ThemeToggle'

describe('ThemeToggle', () => {
  beforeEach(() => {
    localStorage.clear()
    delete document.documentElement.dataset.theme
  })

  it('has a stable accessible name and starts unpressed (light)', () => {
    render(<ThemeToggle />)
    const btn = screen.getByRole('button', { name: 'Tema escuro' })
    expect(btn).toBeInTheDocument()
    expect(btn).toHaveAttribute('aria-pressed', 'false')
  })

  it('toggles <html data-theme> and persists the choice', async () => {
    const user = userEvent.setup()
    render(<ThemeToggle />)
    const btn = screen.getByRole('button', { name: 'Tema escuro' })

    await user.click(btn)
    expect(document.documentElement.dataset.theme).toBe('dark')
    expect(btn).toHaveAttribute('aria-pressed', 'true')
    expect(localStorage.getItem('theme')).toBe('dark')

    await user.click(btn)
    expect(document.documentElement.dataset.theme).toBe('light')
    expect(btn).toHaveAttribute('aria-pressed', 'false')
    expect(localStorage.getItem('theme')).toBe('light')
  })
})
