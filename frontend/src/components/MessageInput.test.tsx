import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import MessageInput from './MessageInput'

describe('MessageInput', () => {
  it('sends trimmed text on Enter and clears the field', async () => {
    const user = userEvent.setup()
    const onSend = vi.fn()
    render(<MessageInput onSend={onSend} disabled={false} />)

    const box = screen.getByLabelText('Mensagem')
    await user.type(box, '  a terra é redonda?  ')
    await user.keyboard('{Enter}')

    expect(onSend).toHaveBeenCalledTimes(1)
    expect(onSend).toHaveBeenCalledWith('a terra é redonda?')
    expect(box).toHaveValue('')
  })

  it('Shift+Enter does NOT send (inserts newline instead)', async () => {
    const user = userEvent.setup()
    const onSend = vi.fn()
    render(<MessageInput onSend={onSend} disabled={false} />)

    const box = screen.getByLabelText('Mensagem')
    await user.type(box, 'linha1')
    await user.keyboard('{Shift>}{Enter}{/Shift}')

    expect(onSend).not.toHaveBeenCalled()
  })

  it('does not send empty/whitespace content', async () => {
    const user = userEvent.setup()
    const onSend = vi.fn()
    render(<MessageInput onSend={onSend} disabled={false} />)

    await user.type(screen.getByLabelText('Mensagem'), '   ')
    await user.keyboard('{Enter}')

    expect(onSend).not.toHaveBeenCalled()
  })

  it('disables the send button while loading', () => {
    render(<MessageInput onSend={vi.fn()} disabled={true} />)
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeDisabled()
  })
})
